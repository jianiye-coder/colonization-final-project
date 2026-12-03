"""Student cap (学生帽), worn: black wool band and soft crown, short black lacquered visor pitched
down, a small brass badge. Native geometry only, fitted to the head SDF (face.head), in the head's
rest-space coordinates. The band sits on a plane tipped back: the front a little above the brows,
the back lower, as a cap is worn.

make(coll, wool, brass) -> object (not yet parented); under(root) tells scalp_hair which hair the
cap covers (those strands are not grown).
"""
import bmesh
import bpy
import numpy as np

import face as F

SEG = 64
Z_FRONT, Y_FRONT = 1.662, -0.090        # band bottom at the forehead
Z_BACK, Y_BACK = 1.640, 0.100           # band bottom at the back of the head
CENTER = np.array([0.0, 0.006])
BAND_H = 0.036                          # band height
EASE = 0.003                            # band clearance over the skin (the hair under it is not grown)


def z_band(y):
    t = (np.asarray(y) - Y_FRONT) / (Y_BACK - Y_FRONT)
    return Z_FRONT + t * (Z_BACK - Z_FRONT)


def under(root):
    """True where the cap covers the scalp: no hair is grown there."""
    return root[2] > z_band(root[1]) + 0.003


def head_radius(a, lift=0.0):
    """Distance from the cap axis to the head surface along angle a, on the band plane (+lift)."""
    r = np.linspace(0.02, 0.14, 1201)
    d = np.array([np.cos(a), np.sin(a)])
    xy = CENTER + r[:, None] * d
    P = np.stack([xy[:, 0], xy[:, 1], z_band(xy[:, 1]) + lift], 1)
    inside = np.where(F.head(P) < 0)[0]
    return r[inside[-1]] if len(inside) else 0.08


def make(coll, wool, brass, visor_mat=None):
    angles = 2 * np.pi * np.arange(SEG) / SEG               # angle 0 = +x (his left), -pi/2 = the face (-y)
    # the band follows the head; it is fitted where it sits and a little above
    rb = np.array([max(head_radius(a, 0.0), head_radius(a, 0.012)) + EASE for a in angles])
    # smooth the fitted outline (a cap band is a smooth ring, not every bump of the skull)
    k = np.array([1, 4, 6, 4, 1], float); k /= k.sum()
    rb = np.convolve(np.r_[rb[-2:], rb, rb[:2]], k, 'valid')
    # the soft crown: wider than the band, a flat top that clears the skull, a little higher in front
    top_front, top_back = 1.729, 1.723
    def ring(r, zfun):
        return [(CENTER[0] + r[i] * np.cos(a), CENTER[1] + r[i] * np.sin(a), zfun(i, a)) for i, a in enumerate(angles)]
    def yfront(a):                                            # 0 at the back, 1 at the face
        return (1 - np.sin(a)) / 2
    rows = [
        ring(rb, lambda i, a: float(z_band(CENTER[1] + rb[i] * np.sin(a)))),
        ring(rb + 0.002, lambda i, a: float(z_band(CENTER[1] + rb[i] * np.sin(a))) + BAND_H),        # top of the band
        ring(rb + 0.008, lambda i, a: float(z_band(CENTER[1] + rb[i] * np.sin(a))) + BAND_H + 0.008),  # the crown overhangs a little
        ring(rb + 0.010, lambda i, a: top_back + (top_front - top_back) * yfront(a) - 0.004),        # crown edge, rounded
        ring(rb + 0.007, lambda i, a: top_back + (top_front - top_back) * yfront(a)),
    ]
    bm = bmesh.new()
    V = [[bm.verts.new(p) for p in row] for row in rows]
    for r0, r1 in zip(V, V[1:]):
        for i in range(SEG):
            j = (i + 1) % SEG
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    # flat, very slightly domed top
    last = V[-1]
    cz = np.mean([v.co.z for v in last])
    inner = [bm.verts.new((CENTER[0] + (v.co.x - CENTER[0]) * 0.55, CENTER[1] + (v.co.y - CENTER[1]) * 0.55, v.co.z + 0.003)) for v in last]
    for i in range(SEG):
        j = (i + 1) % SEG
        bm.faces.new((last[i], last[j], inner[j], inner[i]))
    c0 = bm.verts.new((CENTER[0], CENTER[1], cz + 0.004))
    for i in range(SEG):
        bm.faces.new((inner[i], inner[(i + 1) % SEG], c0))
    bm.normal_update()
    me = bpy.data.meshes.new('Cap')
    bm.to_mesh(me)
    bm.free()
    cap = bpy.data.objects.new('Cap', me)
    coll.objects.link(cap)
    me.materials.append(wool)
    for p in me.polygons:
        p.use_smooth = True
    so = cap.modifiers.new('Fabric thickness', 'SOLIDIFY'); so.thickness = 0.0025; so.offset = 1
    sub = cap.modifiers.new('Soft wool', 'SUBSURF'); sub.levels = 1; sub.render_levels = 2

    # visor: the front of the band (about +-62 degrees), 5 cm deep at the centre, pitched down ~22 degrees
    bm = bmesh.new()
    front = [i for i, a in enumerate(angles) if np.cos(a + np.pi / 2) > np.cos(np.radians(62))]
    front.sort(key=lambda i: np.cos(angles[i]))
    inner_v, outer_v = [], []
    for i in front:
        a = angles[i]
        x, y, z = rows[0][i]
        w = max(0.0, np.cos(a + np.pi / 2))                   # 1 at the centre front
        depth = 0.046 * ((w - np.cos(np.radians(62))) / (1 - np.cos(np.radians(62)))) ** 0.55
        inner_v.append(bm.verts.new((x, y, z + 0.001)))
        dx, dy = np.cos(a), np.sin(a)
        outer_v.append(bm.verts.new((x + dx * depth * 0.35, y + dy * depth, z + 0.001 - depth * np.tan(np.radians(22)))))
    for i in range(len(front) - 1):
        bm.faces.new((inner_v[i], inner_v[i + 1], outer_v[i + 1], outer_v[i]))
    bm.normal_update()
    me = bpy.data.meshes.new('Cap_visor')
    bm.to_mesh(me)
    bm.free()
    visor = bpy.data.objects.new('Cap_visor', me)
    coll.objects.link(visor)
    if visor_mat is None:
        visor_mat = bpy.data.materials.new('Lacquered_visor'); visor_mat.use_nodes = True
        b = visor_mat.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (0.012, 0.011, 0.012, 1); b.inputs['Roughness'].default_value = 0.40
    me.materials.append(visor_mat)
    for p in me.polygons:
        p.use_smooth = True
    so = visor.modifiers.new('Visor thickness', 'SOLIDIFY'); so.thickness = 0.0028; so.offset = 0
    sub = visor.modifiers.new('Visor smooth', 'SUBSURF'); sub.levels = 1; sub.render_levels = 2

    # badge: a small brass disc on the front of the band
    i0 = int(np.argmin([abs(np.sin(a) + 1) for a in angles]))
    x, y, z = rows[1][i0]
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.0085, depth=0.002, location=(x, y - 0.0045, z - BAND_H * 0.5),
                                        rotation=(np.pi / 2, 0, 0))
    badge = bpy.context.object
    badge.name = 'Cap_badge'
    for c in list(badge.users_collection):
        c.objects.unlink(badge)
    coll.objects.link(badge)
    badge.data.materials.append(brass)
    bev = badge.modifiers.new('Bevel', 'BEVEL'); bev.width = 0.0007; bev.segments = 3
    return [cap, visor, badge]
