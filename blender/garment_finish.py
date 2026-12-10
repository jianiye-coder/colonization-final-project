"""Finish the fitted garment pieces before joining and generating distant LODs."""
import math

import numpy as np


def sleeve_ease(t):
    """Two shallow compression folds at the elbow, fading before the cuff."""
    return 0.005 * math.exp(-((t - 0.12) / 0.16) ** 2) + 0.003 * math.exp(-((t - 0.42) / 0.12) ** 2)


def project_missing_uv(mesh):
    """Box-project unwrapped procedural parts, preserving any authored UVs."""
    if mesh.uv_layers.active or not mesh.vertices:
        return
    uv = mesh.uv_layers.new(name="UVMap").data
    bounds = [(min(v.co[i] for v in mesh.vertices), max(v.co[i] for v in mesh.vertices)) for i in range(3)]
    scale = max(b - a for a, b in bounds) or 1
    for poly in mesh.polygons:
        axis = max(range(3), key=lambda i: abs(poly.normal[i]))
        u, v = ((1, 2), (0, 2), (0, 1))[axis]
        for li in poly.loop_indices:
            point = mesh.vertices[mesh.loops[li].vertex_index].co
            uv[li].uv = ((point[u] - bounds[u][0]) / scale, (point[v] - bounds[v][0]) / scale)


FABRIC = {"coat", "khaki", "khakit", "serge", "serget", "puttee", "putteed",
          "gown", "trousers", "vest", "top", "bottom", "suit", "lapel", "towel",
          "turban", "sock", "stocking", "shirt", "binding"}


def woven_tile(key, albedo, roughness, height):
    if key not in FABRIC:
        return
    y, x = np.indices(roughness.shape, dtype=np.float32)
    if key in {"serge", "serget", "khaki", "khakit", "suit", "lapel"}:
        yarn = np.cos((x + y) * (2 * np.pi / 8)) * 0.72 + 0.28 * np.cos(y * np.pi / 2)
    else:
        yarn = np.cos(x * np.pi / 3) * np.cos(y * np.pi / 4)
    albedo[..., :3] *= 1 + 0.045 * yarn[..., None]
    roughness[:] = np.clip(roughness - 0.035 + 0.045 * yarn, 0, 1)
    height += 0.018 * yarn


def extend_jacket(jacket, trousers, waist_z, bottom_z, follow=0.58):
    """Continue the jacket's actual waist boundary down over the trouser seat."""
    import bmesh
    from mathutils import Vector

    mesh = jacket.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    world = jacket.matrix_world
    inv = world.inverted()
    edges = [e for e in bm.edges if e.is_boundary and
             all(abs((world @ v.co).z - waist_z) < 0.001 for v in e.verts)]
    rim = {v for e in edges for v in e.verts}
    edge_set = set(edges)
    if not rim or any(sum(e in edge_set for e in v.link_edges) != 2 for v in rim):
        bm.free()
        raise ValueError("Expected a closed jacket waist before extending the hem")
    origin = {v: world @ v.co for v in rim}
    cx = (min(p.x for p in origin.values()) + max(p.x for p in origin.values())) / 2
    cy = (min(p.y for p in origin.values()) + max(p.y for p in origin.values())) / 2
    pants = [trousers.matrix_world @ v.co for v in trousers.data.vertices]
    pelvis, left, right = [jacket.vertex_groups[name].index for name in ("pelvis", "thigh_l", "thigh_r")]
    weights = bm.verts.layers.deform.verify()
    uv = bm.loops.layers.uv.verify()
    # Start each quad opposite the existing face's edge winding.
    pairs = [(e.link_loops[0].link_loop_next.vert, e.link_loops[0].vert) for e in edges]
    previous = {v: v for v in rim}
    for t in (0.18, 0.42, 0.7, 1.0):
        z = waist_z + (bottom_z - waist_z) * t
        band = [p for p in pants if abs(p.z - z) < 0.035]
        # room for a striding leg: at 1.8 cm all round the forward thigh punched out through the front of the hem
        # (Jenny, on jacket_b walking); the ease grows towards the hem, most in front, where the leg swings out
        # quickly near the top, where the lifted thigh pushes forward at the hip; full ease for walkers (follow > 0.6),
        # a third of it elsewhere so a suit or a tunic does not stand off the trousers like a skirt
        e = t ** 0.6 * (1.0 if follow > 0.6 else 0.35)
        rx = max((abs(q.x - cx) for q in band), default=0) + 0.018 + 0.02 * e
        front = max((cy - q.y for q in band), default=0) + 0.018 + 0.062 * e
        back = max((q.y - cy for q in band), default=0) + 0.018 + 0.035 * e
        row = {}
        for v, p in origin.items():
            dx, dy = p.x - cx, p.y - cy
            radius = math.hypot(dx, dy)
            dx, dy = dx / radius, dy / radius
            ry = back if dy >= 0 else front
            target = 1 / math.hypot(dx / rx, dy / ry)
            r = radius + max(0, target - radius) * min(1, 2 * t) + 0.005 * t
            nv = bm.verts.new(inv @ Vector((cx + dx * r, cy + dy * r, z)))
            # Blend inherited waist weights into the moving leg weights towards the hem.
            for group, weight in v[weights].items():
                nv[weights][group] = weight * (1 - t)
            # follow: how much of the hem rides on its own thigh (0.58 as built; walkers 0.75, with a narrower split
            # at the centre, so the cloth in front of a striding leg goes with it)
            width = 0.14 if follow <= 0.6 else 0.07
            side = max(0, min(1, 0.5 + (p.x - cx) / width))
            for group, weight in ((pelvis, 1 - follow), (left, follow * side), (right, follow * (1 - side))):
                nv[weights][group] = nv[weights].get(group, 0.0) + t * weight
            row[v] = nv
        for a, b in pairs:
            face = bm.faces.new((previous[a], previous[b], row[b], row[a]))
            face.smooth = True
            angles = [math.atan2(origin[v].y - cy, origin[v].x - cx) / math.tau + 0.5 for v in (a, b)]
            if abs(angles[0] - angles[1]) > 0.5:
                angles[angles.index(min(angles))] += 1
            for loop, u in zip(face.loops, (angles[0], angles[1], angles[1], angles[0])):
                loop[uv].uv = (min(1, u), (world @ loop.vert.co).z - bottom_z)
        previous = row
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    # The trousers' top, inside the extension, can never be seen, but its edge (puffed off the hips and riding
    # the thighs) came out through the jacket at the hip line as the legs moved: cut it off along a level plane,
    # at least 6 cm above the hem so the trousers always run up under it (a face-by-face trim left bare gaps
    # at the outer hips, 11 cm on the Sikh tunic, whose waist and hem differ from the short jacket's)
    cut = max(waist_z - 0.12, bottom_z + 0.06)
    tb = bmesh.new()
    tb.from_mesh(trousers.data)
    tinv = trousers.matrix_world.inverted()
    co = tinv @ Vector((0, 0, cut))
    no = (tinv.to_3x3() @ Vector((0, 0, 1))).normalized()
    geom = tb.verts[:] + tb.edges[:] + tb.faces[:]
    bmesh.ops.bisect_plane(tb, geom=geom, plane_co=co, plane_no=no, clear_outer=True)
    tb.to_mesh(trousers.data)
    tb.free()
    low = min(((trousers.matrix_world @ v.co).z for v in trousers.data.vertices if (trousers.matrix_world @ v.co).z > cut - 0.3), default=cut)
    top = max((trousers.matrix_world @ v.co).z for v in trousers.data.vertices)
    print(f"TRIM trousers top {top:.3f} (cut {cut:.3f}, hem {bottom_z:.3f}, overlap {top - bottom_z:.3f})")
    mesh.update()


def fit_waistband(skirt, jacket, hem_z):
    """Tuck a separately rigged skirt under the bodice and inherit its waist motion."""
    import bmesh
    from mathutils import Vector

    bm = bmesh.new()
    bm.from_mesh(jacket.data)
    boundary = {v for e in bm.edges if e.is_boundary for v in e.verts
                if abs((jacket.matrix_world @ v.co).z - hem_z) < 0.004}
    points = [(jacket.matrix_world @ v.co, v.index) for v in boundary]
    bm.free()
    if len(points) < 6:
        raise ValueError("No jacket waist found")
    cx = (min(p.x for p, i in points) + max(p.x for p, i in points)) / 2
    cy = (min(p.y for p, i in points) + max(p.y for p, i in points)) / 2
    points.sort(key=lambda pair: math.atan2(pair[0].y - cy, pair[0].x - cx))
    top = max((skirt.matrix_world @ v.co).z for v in skirt.data.vertices)
    inv = skirt.matrix_world.inverted()
    for v in skirt.data.vertices:
        p = skirt.matrix_world @ v.co
        blend = max(0, min(1, (p.z - (hem_z - 0.12)) / (top - hem_z + 0.12)))
        if not blend:
            continue
        direction = Vector((p.x - cx, p.y - cy)).normalized()
        # Intersect the ray with the polygonal waist and interpolate the two endpoint weights.
        for (a, ia), (b, ib) in zip(points, points[1:] + points[:1]):
            start = Vector((a.x - cx, a.y - cy))
            edge = Vector((b.x - a.x, b.y - a.y))
            den = direction.cross(edge)
            if abs(den) < 1e-8:
                continue
            u = start.cross(direction) / den
            radius = start.cross(edge) / den
            if not (0 <= u <= 1 and radius > 0):
                continue
            r = radius - 0.012
            p.x += blend * (cx + r * direction.x - p.x)
            p.y += blend * (cy + r * direction.y - p.y)
            v.co = inv @ p
            for g in list(v.groups):
                skirt.vertex_groups[g.group].add([v.index], g.weight * (1 - blend), "REPLACE")
            for i, w in ((ia, 1 - u), (ib, u)):
                for g in jacket.data.vertices[i].groups:
                    name = jacket.vertex_groups[g.group].name
                    group = skirt.vertex_groups.get(name) or skirt.vertex_groups.new(name=name)
                    group.add([v.index], blend * w * g.weight, "ADD")
            break
