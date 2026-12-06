"""Nanking Road, the Louza Police Station stretch, 30 May 1925: section A of design v2 (60 m, x -32..28).

Built from the research in docs/research/architecture-1925.md and the two photographs taken outside the
station that day (refs/nanking-rd-1925-05-30.jpg, refs/bnf-nanking-rd-troubles-1925.jpg), plus the
Shanghai of Today plates and the LoC c.1915-20 shophouse photo.

Run:
  python3 blender/street_textures.py
  /opt/homebrew/bin/blender --background --factory-startup --python blender/street_louza.py -- public/models docs/screens/v2/street
  sh scripts/compress-models.sh

Coordinates: Blender X = game x (east), Blender Y = north (= -game z), Z up. North façades stand on
y = +8.6 facing -Y; south façades on y = -8.6 facing +Y. Pavement top z = 0.12, road z = 0.
Each building is authored in a local frontage frame (x along the street, y into the building, z up)
and placed with a 180° turn on the south side, so lettering always reads correctly.
"""
import bpy
import bmesh
import json
import math
import os
import random
import sys
from mathutils import Matrix, Vector
from mathutils import noise as mnoise

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[0] if argv else "public/models")
PREV = os.path.abspath(argv[1] if len(argv) > 1 else "docs/screens/v2/street")
HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(os.path.dirname(HERE), "assets-src", "street")
os.makedirs(OUT, exist_ok=True)
os.makedirs(PREV, exist_ok=True)
META = json.load(open(os.path.join(TEX, "signs.json")))
TILE = META["tile_m"]
SIGNS = META["signs"]
random.seed(1925)

X0, X1 = -32.0, 28.0
FACADE_Y, PAVE_Z = 8.6, 0.12
SERIF = "/System/Library/Fonts/Supplemental/Georgia Bold.ttf"

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
COLL = bpy.context.scene.collection


# ---------------------------------------------------------------------------------------------- materials
def lin(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (1.0,)


MATS = {}


def mat(name, tex=None, color="#888888", rough=0.85, metal=0.0, alpha=False, normal=True, emit=None, emit_strength=1.0):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if tex:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(os.path.join(TEX, tex), check_existing=True)
        if alpha:
            nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
        else:
            ca = nt.nodes.new("ShaderNodeVertexColor")
            ca.layer_name = "Grime"
            mx = nt.nodes.new("ShaderNodeMix")
            mx.data_type = "RGBA"
            mx.blend_type = "MULTIPLY"
            mx.inputs["Factor"].default_value = 1.0
            nt.links.new(t.outputs["Color"], mx.inputs["A"])
            nt.links.new(ca.outputs["Color"], mx.inputs["B"])
            nt.links.new(mx.outputs["Result"], b.inputs["Base Color"])
        if alpha:
            gt = nt.nodes.new("ShaderNodeMath")
            gt.operation = "GREATER_THAN"
            gt.inputs[1].default_value = 0.5
            nt.links.new(t.outputs["Alpha"], gt.inputs[0])
            nt.links.new(gt.outputs[0], b.inputs["Alpha"])
            m.surface_render_method = "DITHERED"
        npath = os.path.join(TEX, tex.replace("_c.png", "_n.png"))
        if normal and os.path.exists(npath):
            n = nt.nodes.new("ShaderNodeTexImage")
            n.image = bpy.data.images.load(npath, check_existing=True)
            n.image.colorspace_settings.name = "Non-Color"
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nm.inputs["Strength"].default_value = 0.8
            nt.links.new(n.outputs["Color"], nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    else:
        b.inputs["Base Color"].default_value = lin(color)
    if emit:
        b.inputs["Emission Color"].default_value = lin(emit)
        b.inputs["Emission Strength"].default_value = emit_strength
    m["tile"] = TILE.get(tex.split("_c.png")[0], 1.0) if tex else 1.0
    MATS[name] = m
    return m


def M(key):
    """The street's material set (kept small: every material is one draw call for the whole section)."""
    table = {
        "stucco": lambda: mat("Stucco", "stucco_c.png", rough=0.92),
        "brick_red": lambda: mat("BrickRed", "brick_red_c.png", rough=0.9),
        "brick_gr": lambda: mat("BrickGrey", "brick_gr_c.png", rough=0.9),
        "timber": lambda: mat("Timber", "timber_c.png", rough=0.7),
        "shutter": lambda: mat("Shutter", "shutter_c.png", rough=0.75),
        "tile": lambda: mat("Tile", "tile_c.png", rough=0.8),
        "road": lambda: mat("Road", "road_c.png", rough=0.95),
        "pave": lambda: mat("Pave", "pave_c.png", rough=0.95),
        "granite": lambda: mat("Granite", "granite_c.png", rough=0.85),
        "canvas": lambda: mat("Canvas", "canvas_c.png", rough=0.95),
        "lattice": lambda: mat("Lattice", "lattice_c.png", rough=0.7, alpha=True, normal=False),
        "fret": lambda: mat("Fret", "fret_c.png", rough=0.7, alpha=True, normal=False),
        "signs": lambda: mat("Signs", "signs_zh.png", rough=0.6, alpha=True, normal=False),
        "iron": lambda: mat("Iron", color="#1f1d1b", rough=0.55, metal=0.6),
        "glass": lambda: mat("Glass", color="#1c2226", rough=0.08, metal=0.1),
        "interior": lambda: mat("Interior", color="#2a211a", rough=0.95),
        "plaster": lambda: mat("Plaster", color="#d9d2c2", rough=0.85),
        "goods": lambda: mat("Goods", color="#8a6a4a", rough=0.9),
        "leaf": lambda: mat("Leaf", "leaf_c.png", rough=0.85, alpha=True, normal=False),
        "lantern": lambda: mat("Lantern", color="#9e2a1f", rough=0.7, emit="#c8452a", emit_strength=0.2),
        "bulb": lambda: mat("Bulb", color="#f3e3b6", rough=0.4, emit="#f6dc9a", emit_strength=0.25),  # daytime: unlit
        "porcelain": lambda: mat("Porcelain", color="#e8e4da", rough=0.3),
        "pole": lambda: mat("PoleWood", "polewood_c.png", rough=0.9),   # weathered pale timber (the photo's poles read light)
        "bark": lambda: mat("Bark", "timber_c.png", rough=0.9),
    }
    return table[key]()


# --------------------------------------------------------------------------------------------- geometry
class Frame:
    """Local frontage frame: x along the frontage, y into the building, z up."""

    def __init__(self, x0, width, side):
        self.side = side
        if side > 0:   # north side
            self.m = Matrix.Translation((x0, FACADE_Y, 0))
        else:          # south side: turned 180°, so local x runs west → east as seen from the street
            self.m = Matrix.Translation((x0 + width, -FACADE_Y, 0)) @ Matrix.Rotation(math.pi, 4, "Z")


def frame_at(ox, oy, ang):
    """A frontage frame at any origin and heading (local x along the wall, local y into the building)."""
    f = Frame(0, 0, 1)
    f.m = Matrix.Translation((ox, oy, 0)) @ Matrix.Rotation(ang, 4, "Z")
    return f


WORLD = Frame(0, 0, 1)
WORLD.m = Matrix.Identity(4)

PARTS = []  # (object, material key)


def world_uv(obj, tile):
    """Box-projected UVs in metres (after the object's transform is applied)."""
    me = obj.data
    if not me.uv_layers:
        me.uv_layers.new(name="UV")
    uv = me.uv_layers.active.data
    for poly in me.polygons:
        n = poly.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            if ax == 2:
                u, v = co.x, co.y
            elif ax == 0:
                u, v = co.y, co.z
            else:
                u, v = co.x, co.z
            uv[li].uv = (u / tile, v / tile)


def finish(bm, frame, key, name="part", uv=True):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    COLL.objects.link(o)
    me.transform(frame.m)
    m = M(key)
    me.materials.append(m)
    if uv:
        world_uv(o, m["tile"])
    PARTS.append((o, key))
    return o


def box(frame, a, b, key, name="box"):
    """Axis-aligned box from local corner a to corner b."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = (b[0] - a[0]), (b[1] - a[1]), (b[2] - a[2])
    for v in bm.verts:
        v.co = Vector((a[0] + (v.co.x + 0.5) * sx, a[1] + (v.co.y + 0.5) * sy, a[2] + (v.co.z + 0.5) * sz))
    return finish(bm, frame, key, name)


def cyl(frame, c, r, h, key, segs=12, r2=None, name="cyl", axis="Z"):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r if r2 is None else r2, depth=h)
    rot = {"Z": Matrix.Identity(3), "X": Matrix.Rotation(math.pi / 2, 3, "Y"), "Y": Matrix.Rotation(math.pi / 2, 3, "X")}[axis]
    for v in bm.verts:
        v.co = rot @ v.co + Vector(c)
    return finish(bm, frame, key, name)


def quad(frame, corners, key, uvs=None, name="quad"):
    """Single face (local corners in order); explicit UVs for signs."""
    bm = bmesh.new()
    vs = [bm.verts.new(Vector(c)) for c in corners]
    f = bm.faces.new(vs)
    if uvs:
        lay = bm.loops.layers.uv.new("UV")
        for loop, (u, v) in zip(f.loops, uvs):
            loop[lay].uv = (u, v)
    return finish(bm, frame, key, name, uv=uvs is None)


def sign(frame, sid, x, z, height, y=-0.06, along=False):
    """A sign from the atlas, facing the street (local -y). along=True: perpendicular to the façade (bracket sign)."""
    s = SIGNS[sid]
    u0, v0, u1, v1 = s["uv"]
    w = height * s["aspect"]
    if along:
        c = [(x, y, z), (x, y - w, z), (x, y - w, z + height), (x, y, z + height)]
        quad(frame, c, "signs", [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], name=f"sign_{sid}")
        c2 = [(x + 0.01, y - w, z), (x + 0.01, y, z), (x + 0.01, y, z + height), (x + 0.01, y - w, z + height)]
        quad(frame, c2, "signs", [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], name=f"sign_{sid}_b")
        box(frame, (x - 0.02, y + 0.0, z + height - 0.05), (x + 0.03, y - w - 0.15, z + height - 0.01), "iron")  # bracket
    else:
        c = [(x - w / 2, y, z), (x + w / 2, y, z), (x + w / 2, y, z + height), (x - w / 2, y, z + height)]
        quad(frame, c, "signs", [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], name=f"sign_{sid}")


def arch_band(frame, x0, x1, y0, y1, z0, rise, key, segs=10, thickness=0.18):
    """Semicircular arch head (a solid spandrel block with the arch cut as faces), between x0..x1."""
    bm = bmesh.new()
    cx, r = (x0 + x1) / 2, (x1 - x0) / 2
    top = z0 + rise + thickness
    for yy in (y0, y1):
        pass
    # build as a ring of quads: outer rectangle top edge to the arch curve
    pts = [(cx + r * math.cos(math.pi * (1 - k / segs)), z0 + r * math.sin(math.pi * (1 - k / segs))) for k in range(segs + 1)]
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        for (y, flip) in ((y0, False), (y1, True)):
            a, b = Vector((ax, y, az)), Vector((bx, y, bz))
            at, bt = Vector((ax, y, top)), Vector((bx, y, top))
            vs = [bm.verts.new(p) for p in ((a, b, bt, at) if not flip else (b, a, at, bt))]
            bm.faces.new(vs)
        # soffit
        vs = [bm.verts.new(p) for p in (Vector((ax, y0, az)), Vector((ax, y1, az)), Vector((bx, y1, bz)), Vector((bx, y0, bz)))]
        bm.faces.new(vs)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    return finish(bm, frame, key, "arch")


def roof_pitched(frame, x0, x1, y_eave, y_ridge, z_eave, z_ridge, overhang=0.35, key="tile"):
    """Pitched roof sloping back from the street eave to a ridge (two slopes, gable ends hidden by neighbours)."""
    bm = bmesh.new()
    a = [Vector((x0 - 0.05, y_eave - overhang, z_eave - 0.12)), Vector((x1 + 0.05, y_eave - overhang, z_eave - 0.12)),
         Vector((x1 + 0.05, y_ridge, z_ridge)), Vector((x0 - 0.05, y_ridge, z_ridge))]
    bm.faces.new([bm.verts.new(p) for p in a])
    back = [Vector((x0 - 0.05, y_ridge, z_ridge)), Vector((x1 + 0.05, y_ridge, z_ridge)),
            Vector((x1 + 0.05, y_ridge + (y_ridge - y_eave), z_eave - 0.12)), Vector((x0 - 0.05, y_ridge + (y_ridge - y_eave), z_eave - 0.12))]
    bm.faces.new([bm.verts.new(p) for p in back])
    sol = bmesh.ops.solidify if hasattr(bmesh.ops, "solidify") else None
    if sol:
        sol(bm, geom=bm.faces[:], thickness=0.06)
    o = finish(bm, frame, key, "roof")
    box(frame, (x0 - 0.05, y_ridge - 0.12, z_ridge - 0.05), (x1 + 0.05, y_ridge + 0.12, z_ridge + 0.14), "tile", "ridge")
    return o


def roof_hipped(frame, x0, x1, y0, y1, z_eave, z_ridge, overhang=0.5, key="tile"):
    """Hipped roof of small tiles: eaves all round, no gable ends (Dong Chong in the 1925 photos)."""
    bm = bmesh.new()
    ax0, ax1, ay0, ay1 = x0 - overhang, x1 + overhang, y0 - overhang, y1 + overhang
    run = (ay1 - ay0) / 2
    e = [bm.verts.new(Vector(p)) for p in ((ax0, ay0, z_eave), (ax1, ay0, z_eave), (ax1, ay1, z_eave), (ax0, ay1, z_eave))]
    r0 = bm.verts.new(Vector((ax0 + run, (ay0 + ay1) / 2, z_ridge)))
    r1 = bm.verts.new(Vector((ax1 - run, (ay0 + ay1) / 2, z_ridge)))
    bm.faces.new((e[0], e[1], r1, r0))
    bm.faces.new((e[2], e[3], r0, r1))
    bm.faces.new((e[1], e[2], r1))
    bm.faces.new((e[3], e[0], r0))
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.06)
    finish(bm, frame, key, "hiproof")
    box(frame, (ax0 + run, (ay0 + ay1) / 2 - 0.12, z_ridge - 0.05), (ax1 - run, (ay0 + ay1) / 2 + 0.12, z_ridge + 0.16), "tile", "ridge")


def hood(frame, cx, w, z, depth=0.6, wall_y=0.0):
    """Small Chinese tiled window hood: a sloped tile canopy springing from the wall, corners lifted,
    on two timber brackets (the hoods over Dong Chong's upper windows in the 1925 photos)."""
    bm = bmesh.new()
    x0, x1 = cx - w / 2 - 0.3, cx + w / 2 + 0.3
    yb, yf = wall_y, wall_y - depth
    v = [bm.verts.new(Vector(p)) for p in ((x0 - 0.1, yf, z + 0.16), (cx, yf, z), (x1 + 0.1, yf, z + 0.16), (x1, yb, z + 0.42), (cx, yb, z + 0.36), (x0, yb, z + 0.42))]
    bm.faces.new((v[0], v[1], v[4], v[5]))
    bm.faces.new((v[1], v[2], v[3], v[4]))
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.05)
    finish(bm, frame, "tile", "hood")
    for xx in (cx - w / 2 - 0.1, cx + w / 2 + 0.1):  # timber brackets, fixed to the wall
        box(frame, (xx - 0.04, yf + 0.12, z - 0.22), (xx + 0.04, yb, z + 0.04), "timber")


# ------------------------------------------------------------------------------------------- building kit
def shop_ground(f, x0, x1, kind="open", shutters=0.4, goods=True, lantern=True, h=3.6):
    """Ground-floor shopfront: timber posts, fascia beam, fret valance, shutter boards, a deep interior."""
    box(f, (x0, -0.02, 0), (x0 + 0.22, 0.25, h), "timber")
    box(f, (x1 - 0.22, -0.02, 0), (x1, 0.25, h), "timber")
    box(f, (x0, -0.08, h - 0.55), (x1, 0.25, h), "timber")                    # fascia beam
    quad(f, [(x0 + 0.22, -0.09, h - 1.08), (x1 - 0.22, -0.09, h - 1.08), (x1 - 0.22, -0.09, h - 0.55), (x0 + 0.22, -0.09, h - 0.55)], "fret")
    box(f, (x0, 0.25, 0), (x1, 4.2, 0.08), "timber")                           # floor
    box(f, (x0, 4.2, 0), (x1, 4.35, h), "interior")                            # back wall
    box(f, (x0 + 0.2, 0.25, h - 0.05), (x1 - 0.2, 4.2, h), "interior")         # ceiling
    w = x1 - x0
    if kind == "open":
        n_sh = int((w - 0.44) / 0.42 * shutters)
        for i in range(n_sh):  # shutter boards stacked at one side (partly opened shop)
            xs = x0 + 0.24 + i * 0.42
            box(f, (xs, 0.0, 0.12), (xs + 0.4, 0.06, h - 0.6), "shutter")
        box(f, (x0 + 0.5, 1.2, 0), (x1 - 0.5, 1.8, 0.95), "timber")            # counter
        if goods:
            for i in range(int((w - 1) / 0.5)):                                # shelves of cloth bolts / tins
                xx = x0 + 0.5 + i * 0.5
                for j in range(4):
                    zz = 0.4 + j * 0.62
                    box(f, (xx, 3.6, zz), (xx + 0.42, 4.15, zz + 0.4 + random.uniform(-0.08, 0.1)), "goods")
        if lantern:
            cyl(f, (x0 + w / 2, 0.6, h - 1.25), 0.22, 0.48, "lantern", segs=10)
    elif kind == "glass":  # Western shopfront: display glass on a timber stall riser
        box(f, (x0 + 0.22, 0.05, 0), (x1 - 0.22, 0.2, 0.6), "timber")
        box(f, (x0 + 0.22, 0.1, 0.6), (x1 - 0.22, 0.14, h - 0.95), "glass")
        for xx in [x0 + 0.22 + k * (w - 0.44) / 3 for k in range(1, 3)]:
            box(f, (xx - 0.04, 0.08, 0.6), (xx + 0.04, 0.16, h - 0.95), "timber")


def shop_blind(f, x0, x1, z, depth=1.2, drop=0.65):
    """Canvas shop blind pulled out over the pavement from under the fascia, scalloped valance: the pale
    blinds over Dong Chong's wide bays in both 1925 photographs (their exact cut is reconstruction)."""
    yf = -0.15 - depth
    quad(f, [(x0, -0.15, z), (x1, -0.15, z), (x1, yf, z - drop), (x0, yf, z - drop)], "canvas")
    n = max(4, int((x1 - x0) / 0.32))
    for k in range(n):
        xa, xb = x0 + (x1 - x0) * k / n, x0 + (x1 - x0) * (k + 1) / n
        quad(f, [(xa, yf, z - drop), (xb, yf, z - drop), ((xa + xb) / 2, yf, z - drop - 0.2)], "canvas")
    quad(f, [(x0, yf, z - drop), (x1, yf, z - drop), (x1, yf, z - drop - 0.12), (x0, yf, z - drop - 0.12)], "canvas")
    for xx in (x0 + 0.1, x1 - 0.1):  # iron arms
        limb(f.m @ Vector((xx, -0.09, z - drop - 0.3)), f.m @ Vector((xx, yf, z - drop)), 0.012, 0.012, "iron", segs=4)


def window(f, cx, z, w=0.9, h=1.6, shutters=False, awning=False, wall_y=0.0, fk="plaster", bars=True):
    t = 0.08  # frame: four bars around the opening (not a solid board)
    box(f, (cx - w / 2 - t, wall_y - 0.04, z - t), (cx + w / 2 + t, wall_y + 0.02, z), fk)
    box(f, (cx - w / 2 - t, wall_y - 0.04, z + h), (cx + w / 2 + t, wall_y + 0.02, z + h + t), fk)
    box(f, (cx - w / 2 - t, wall_y - 0.04, z), (cx - w / 2, wall_y + 0.02, z + h), fk)
    box(f, (cx + w / 2, wall_y - 0.04, z), (cx + w / 2 + t, wall_y + 0.02, z + h), fk)
    box(f, (cx - w / 2, wall_y - 0.015, z), (cx + w / 2, wall_y + 0.08, z + h), "glass")  # proud of the wall face (no z-fight), behind the frame
    if bars:
        box(f, (cx - 0.02, wall_y - 0.06, z), (cx + 0.02, wall_y - 0.02, z + h), fk)                                # mullion
        box(f, (cx - w / 2, wall_y - 0.06, z + h * 0.55), (cx + w / 2, wall_y - 0.02, z + h * 0.55 + 0.04), fk)     # sash rail
    box(f, (cx - w / 2 - 0.12, wall_y - 0.12, z - 0.14), (cx + w / 2 + 0.12, wall_y, z - 0.06), fk)             # sill
    if shutters:
        for sx in (-1, 1):
            x_in = cx + sx * (w / 2 + 0.08)
            box(f, (min(x_in, x_in + sx * w / 2), wall_y - 0.08, z), (max(x_in, x_in + sx * w / 2), wall_y - 0.04, z + h), "shutter")
    if awning:  # scalloped canvas awning on iron arms
        quad(f, [(cx - w / 2 - 0.2, wall_y - 0.05, z + h + 0.15), (cx + w / 2 + 0.2, wall_y - 0.05, z + h + 0.15),
                 (cx + w / 2 + 0.2, wall_y - 0.85, z + h - 0.5), (cx - w / 2 - 0.2, wall_y - 0.85, z + h - 0.5)], "canvas")
        for sx in (-1, 1):  # side cheeks, as on the photo's awnings
            xs = cx + sx * (w / 2 + 0.2)
            quad(f, [(xs, wall_y - 0.05, z + h + 0.15), (xs, wall_y - 0.85, z + h - 0.5), (xs, wall_y - 0.05, z + h - 0.5)], "canvas")
        for k in range(6):
            xx = cx - w / 2 - 0.2 + (w + 0.4) * (k + 0.5) / 6
            quad(f, [(xx - (w + 0.4) / 12, wall_y - 0.85, z + h - 0.5), (xx + (w + 0.4) / 12, wall_y - 0.85, z + h - 0.5), (xx, wall_y - 0.85, z + h - 0.72)], "canvas")


def shophouse(x0, w, side, variant, signs=(), banner=None):
    """Two-storey Chinese shophouse (市房) of the 1910s-20s: open timber shopfront below; above either a
    timber balcony with lattice (A), stucco with sash windows and canvas awnings (B), or banded grey
    brick with a stucco parapet-gable (C). Pitched small-tile roof behind."""
    f = Frame(x0, w, side)
    H0, H1 = 3.6, 7.0
    shop_ground(f, 0, w, "open", shutters=random.uniform(0.15, 0.6))
    depth = 9.0
    # party walls
    box(f, (-0.12, 0, 0), (0.0, depth, H1 + 0.3), "brick_gr")
    box(f, (w, 0, 0), (w + 0.12, depth, H1 + 0.3), "brick_gr")
    if variant == "A":
        box(f, (0, 0.6, H0), (w, 0.75, H1), "timber")                                   # upper wall set back
        box(f, (0, -0.85, H0 - 0.05), (w, 0.6, H0 + 0.12), "timber")                    # balcony floor
        quad(f, [(0.1, -0.84, H0 + 0.12), (w - 0.1, -0.84, H0 + 0.12), (w - 0.1, -0.84, H0 + 1.05), (0.1, -0.84, H0 + 1.05)], "lattice")
        box(f, (0, -0.9, H0 + 1.0), (w, -0.78, H0 + 1.1), "timber")                    # rail
        for xx in (0.05, w / 2, w - 0.15):
            box(f, (xx, -0.86, H0), (xx + 0.12, -0.74, H1 - 0.1), "timber")            # posts
        quad(f, [(0.3, 0.58, H0 + 0.5), (w - 0.3, 0.58, H0 + 0.5), (w - 0.3, 0.58, H1 - 0.5), (0.3, 0.58, H1 - 0.5)], "lattice")
        box(f, (0.3, 0.62, H0 + 0.5), (w - 0.3, 0.66, H1 - 0.5), "interior")
        quad(f, [(0.0, -0.86, H1 - 0.75), (w, -0.86, H1 - 0.75), (w, -0.86, H1 - 0.25), (0.0, -0.86, H1 - 0.25)], "fret")
        roof_pitched(f, 0, w, -0.9, 4.0, H1, H1 + 2.2, overhang=0.3)
    elif variant == "B":
        box(f, (0, 0, H0), (w, 0.3, H1 + 0.6), "stucco")
        box(f, (-0.05, -0.12, H0 - 0.05), (w + 0.05, 0.05, H0 + 0.2), "stucco")         # string course
        box(f, (-0.05, -0.15, H1 + 0.45), (w + 0.05, 0.05, H1 + 0.7), "stucco")         # cornice
        for k in range(2):
            window(f, w * (0.27 + 0.46 * k), H0 + 0.75, w=0.85, h=1.7, awning=(k == 0 or random.random() < 0.5))
        roof_pitched(f, 0, w, 0.3, 4.3, H1 + 0.55, H1 + 2.5, overhang=0.0)
    else:  # C: banded grey brick + stucco parapet-gable with scrolls
        box(f, (0, 0, H0), (w, 0.3, H1 + 0.2), "brick_gr")
        box(f, (-0.05, -0.12, H0 - 0.05), (w + 0.05, 0.05, H0 + 0.2), "stucco")
        window(f, w / 2, H0 + 0.7, w=1.1, h=1.8, shutters=True)
        # parapet-gable: stepped stucco profile with a crest and two scroll ends
        bm = bmesh.new()
        prof = [(0, H1 + 0.2), (w, H1 + 0.2), (w, H1 + 0.8), (w * 0.78, H1 + 0.95), (w * 0.62, H1 + 1.55), (w * 0.5, H1 + 1.75),
                (w * 0.38, H1 + 1.55), (w * 0.22, H1 + 0.95), (0, H1 + 0.8)]
        front = [bm.verts.new(Vector((x, -0.02, z))) for x, z in prof]
        back = [bm.verts.new(Vector((x, 0.28, z))) for x, z in prof]
        bm.faces.new(front[::-1])
        bm.faces.new(back)
        for k in range(len(prof)):
            a, b = k, (k + 1) % len(prof)
            bm.faces.new((front[a], front[b], back[b], back[a]))
        finish(bm, f, "stucco", "gable")
        for xx in (0.12, w - 0.12):
            cyl(f, (xx, -0.05, H1 + 0.95), 0.16, 0.24, "stucco", segs=12, axis="Y")
        cyl(f, (w / 2, 0.1, H1 + 1.95), 0.12, 0.4, "stucco", segs=10, r2=0.02)           # finial
        roof_pitched(f, 0, w, 0.3, 4.3, H1 + 0.1, H1 + 2.3, overhang=0.0)
    box(f, (0, 4.3, H0), (w, depth, H1 + 0.3), "brick_gr")                               # rear range
    # signs: vertical boards on brackets at the posts, a long cloth banner from the upper floor
    for k, sid in enumerate(signs):
        sign(f, sid, 0.12 if k == 0 else w - 0.12, 1.2, 2.3, y=-0.1, along=True)
    if banner:
        sign(f, banner, w * 0.62, H0 + 0.15, 3.0, y=-0.95 if variant == "A" else -0.2)
    return f


def limb(p0, p1, r0, r1, key="pole", segs=7):
    """A tapered tube between two world points (tree limbs)."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    L = d.length
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=False, segments=segs, radius1=r0, radius2=r1, depth=L)
    q = d.to_track_quat("Z", "Y").to_matrix()
    for v in bm.verts:
        v.co = q @ (v.co + Vector((0, 0, L / 2))) + p0
    return finish(bm, WORLD, key, "limb")


def tree(x, y):
    """The compound tree just inside the gate (upper left of both 1925 photographs): a London plane, the
    Settlement's usual planting. A short trunk forking into long limbs that reach east over the gate and
    the corner wing (photo-fitted), a few hundred alpha leaf cards on the outer twigs, so it reads as a
    real tree and casts dappled shadow. Species and exact spot are reconstruction."""
    rnd = random.Random(11)
    tips = []
    # it reaches out over the gate toward the street (toward the photographer): in the photos the canopy hangs
    # in front of the wing, which stays sunlit (louza-v3; v2's eastward lean put it over the wing, in its shade)
    lean = Vector((0.3, -0.9, 0.0))

    def grow(p, d, L, r, depth):
        e = p + d * L
        limb(p, e, r, r * 0.7, "bark", segs=9 if depth < 2 else 5)
        if depth >= 2:
            tips.append((e, d, depth))
        if depth == 4:
            return
        for k in range(3 if depth == 0 else 2):
            nd = d + Vector((rnd.uniform(-0.8, 0.8), rnd.uniform(-0.8, 0.8), rnd.uniform(-0.45, 0.1))) + lean * (0.9 if depth < 2 else 0.3)
            nd.z = max(nd.z, 0.08 if depth else 0.3)   # limbs spread more than they climb: crown ~5.5-10 m, over the wing
            grow(e, nd.normalized(), L * rnd.uniform(0.68, 0.85), r * 0.66, depth + 1)

    grow(Vector((x, y, PAVE_Z - 0.05)), Vector((0.1, -0.22, 1.0)).normalized(), 5.0, 0.32, 0)    # forks near the wing's window heads
    for e, d, depth in tips:
        for k in range(16 if depth == 4 else 6):
            c = e + Vector((rnd.uniform(-1.1, 1.1), rnd.uniform(-1.1, 1.1), rnd.uniform(-0.6, 0.8))) - d * rnd.uniform(0, 0.9)
            s = rnd.uniform(0.7, 1.1)
            a = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.4, 0.4))).normalized() * s / 2
            b = a.cross(Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)))).normalized() * s / 2
            quad(WORLD, [c - a - b, c + a - b, c + a + b, c - a + b], "leaf", [(0, 0), (1, 0), (1, 1), (0, 1)], name="leafcard")


def tiled_cap(frame, x0, x1, y0, y1, z, rise=0.55, over=0.3, lift=0.28):
    """A small hipped cap of grey tiles with upturned corners (翘角): eave corners lifted, mid-eaves not,
    so the edges sag like a real Chinese hood. Used on the corner pier and the dormers in the 1925 photo."""
    ax0, ax1, ay0, ay1 = x0 - over, x1 + over, y0 - over, y1 + over
    mx, my = (ax0 + ax1) / 2, (ay0 + ay1) / 2
    run = min(ax1 - ax0, ay1 - ay0) / 2
    bm = bmesh.new()
    V = lambda *p: bm.verts.new(Vector(p))
    c0, c1, c2, c3 = V(ax0, ay0, z + lift), V(ax1, ay0, z + lift), V(ax1, ay1, z + lift), V(ax0, ay1, z + lift)
    m0, m1, m2, m3 = V(mx, ay0, z), V(ax1, my, z), V(mx, ay1, z), V(ax0, my, z)
    r0 = V(ax0 + run, my, z + rise + lift * 0.4)
    r1 = V(max(ax0 + run, ax1 - run), my, z + rise + lift * 0.4)
    for tri in ((c0, m0, r0), (m0, r1, r0), (m0, c1, r1), (c1, m1, r1), (m1, c2, r1), (c2, m2, r1), (m2, r0, r1), (m2, c3, r0), (c3, m3, r0), (m3, c0, r0)):
        if len({id(v) for v in tri}) == 3 and (tri[0].co - tri[1].co).cross(tri[2].co - tri[1].co).length > 1e-6:
            bm.faces.new(tri)
    rx0, rx1 = r0.co.x, r1.co.x
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.05)
    finish(bm, frame, "tile", "cap")
    box(frame, (rx0 - 0.06, my - 0.07, z + rise + lift * 0.4 - 0.04), (rx1 + 0.06, my + 0.07, z + rise + lift * 0.4 + 0.1), "tile", "capridge")


def dormer(frame, cx, y, z, w=2.2, h=2.0):
    """Roof pavilion (阁楼) standing on the roof behind the eave, with a dark window, under a tiled cap with
    upturned corners: the row of small Chinese hoods stepping along above Dong Chong and its neighbours
    in the 1925 photographs (tops about 11.5 m up, ~4.4 m apart; x placed by eye from the Commons photo)."""
    box(frame, (cx - w / 2, y, z - 0.6), (cx + w / 2, y + 1.2, z + h), "stucco")
    box(frame, (cx - 0.55, y - 0.03, z + 0.5), (cx + 0.55, y + 0.05, z + h - 0.55), "glass")
    box(frame, (cx - 0.65, y - 0.07, z + 0.42), (cx + 0.65, y, z + 0.5), "plaster")
    box(frame, (cx - w / 2 - 0.05, y - 0.12, z + h - 0.25), (cx + w / 2 + 0.05, y + 1.25, z + h), "timber")
    tiled_cap(frame, cx - w / 2, cx + w / 2, y - 0.05, y + 1.2, z + h, rise=0.5, over=0.8, lift=0.55)  # sharp 翘角, as in the photos


def deep_eave(f, x0, x1, z, depth=1.15, ridge_y=4.6, ridge_z=None, brackets=True):
    """The deep overhanging eave of small tiles over the upper storey (dark soffit, rafter brackets); the
    same height on Dong Chong and the shops east of it, so one long eave runs down the block as in the photo."""
    ridge_z = ridge_z if ridge_z is not None else z + 2.3
    roof_pitched(f, x0, x1, 0.0, ridge_y, z + 0.12, ridge_z, overhang=depth)
    box(f, (x0 - 0.05, -depth - 0.02, z - 0.16), (x1 + 0.05, -depth + 0.06, z + 0.05), "timber")        # fascia board
    box(f, (x0 - 0.05, -depth, z - 0.06), (x1 + 0.05, 0.0, z - 0.02), "timber")                          # soffit
    if brackets:
        n = max(2, int((x1 - x0) / 1.3))
        for k in range(n + 1):
            xx = x0 + 0.1 + k * (x1 - x0 - 0.2) / n
            box(f, (xx - 0.05, -depth + 0.1, z - 0.42), (xx + 0.05, 0.0, z - 0.06), "timber")


def stucco_house(x0, w, side=1):
    """The two-storey stucco building west of the gate, with dark shutters (left edge of the 1925 photo)."""
    f = Frame(x0, w, side)
    H = 8.6
    box(f, (0, 0, 0), (w, 10, H), "stucco")
    box(f, (-0.05, -0.2, H - 0.45), (w + 0.05, 0.05, H - 0.1), "stucco")                 # cornice
    box(f, (-0.05, -0.12, 4.3), (w + 0.05, 0.05, 4.55), "stucco")                       # string course
    box(f, (0, -0.25, H - 0.1), (w, 0.0, H + 0.7), "stucco")                             # parapet
    for xx in (0.0, w - 0.45):
        box(f, (xx, -0.1, 0), (xx + 0.45, 0.02, H - 0.45), "stucco")                     # end pilasters
    for k in range(3):
        window(f, w * (0.18 + 0.32 * k), 5.4, w=1.0, h=1.9, shutters=True, fk="timber")
    box(f, (w * 0.2, -0.03, 0), (w * 0.2 + 1.3, 0.12, 2.6), "shutter")                  # door
    window(f, w * 0.65, 1.0, w=1.4, h=1.7, fk="timber")
    return f


# Gate geometry, world x (photo-matched in louza-v2: the east pier stands ~1.6 m west of Dong Chong's
# corner; the west pier is where v1 had it, so the sentries keep their places).
GATE_W_PIER = (-20.6, -19.7)
GATE_E_PIER = (-14.1, -13.2)
DC_CORNER = Vector((-12.0, FACADE_Y))
SPLAY = math.radians(38.0)   # Dong Chong's splayed corner wing, turned 38° from the street (photo-fitted)
SPLAY_LEN = 5.8


def louza_gate(x0, x1):
    """Louza Police Station on Nanking Road: brick gate piers with granite caps and lamps, iron railing on a
    brick plinth to the west, iron gates standing open; forecourt; the arcaded three-storey block set back
    with its tower. East of the gate the forecourt is flanked by Dong Chong's splayed corner wing."""
    f = Frame(x0, x1 - x0, 1)
    w = x1 - x0
    pw = (GATE_W_PIER[0] - x0, GATE_E_PIER[0] - x0)
    gx0, gx1 = pw[0] + 0.9, pw[1]                                                       # the opening
    for px in pw:
        box(f, (px, -0.1, 0), (px + 0.9, 0.8, 3.4), "stucco")                            # rendered brick (grey in the photo)
        for zz in (1.2, 2.3):                                                            # banded brick, stone bands
            box(f, (px - 0.02, -0.12, zz), (px + 0.92, 0.82, zz + 0.12), "granite")
        box(f, (px - 0.08, -0.18, 3.4), (px + 0.98, 0.88, 3.62), "granite")
        box(f, (px + 0.2, 0.1, 3.62), (px + 0.7, 0.6, 3.8), "granite")
        box(f, (px + 0.3, 0.2, 3.8), (px + 0.6, 0.5, 4.3), "glass")                     # lamp
        box(f, (px + 0.26, 0.16, 4.3), (px + 0.64, 0.54, 4.38), "iron")
        cyl(f, (px + 0.45, 0.35, 4.05), 0.08, 0.2, "bulb", segs=8)
    sign(f, "louza", pw[0] + 0.45, 2.55, 0.3, y=-0.13)
    a, b = 0.0, pw[0]                                                                    # railing, west of the gate
    box(f, (a, 0.0, 0), (b, 0.45, 0.55), "brick_red")
    box(f, (a, 0.05, 0.55), (b, 0.4, 0.62), "granite")
    n = int((b - a) / 0.14)
    for k in range(n):
        xx = a + 0.07 + k * (b - a) / n
        cyl(f, (xx, 0.22, 1.5), 0.018, 1.8, "iron", segs=5)
        cyl(f, (xx, 0.22, 2.44), 0.03, 0.09, "iron", segs=5, r2=0.002)                 # spear heads
    box(f, (a, 0.19, 2.25), (b, 0.25, 2.3), "iron")
    box(f, (a, 0.19, 0.75), (b, 0.25, 0.8), "iron")
    L = (gx1 - gx0) / 2
    for hx, ang in ((gx0, 1.25), (gx1, math.pi - 0.6)):                                 # gate leaves: west wide open, east ajar
        dx, dy = math.cos(ang) * L, math.sin(ang) * L
        for t in range(18):
            px, py = hx + dx * (t + 0.5) / 18, 0.3 + dy * (t + 0.5) / 18
            cyl(f, (px, py, 1.3), 0.018, 2.3, "iron", segs=5)
            cyl(f, (px, py, 2.52), 0.03, 0.12, "iron", segs=5, r2=0.002)
        for zz in (0.3, 1.2, 2.35):                                                      # rails along the leaf
            limb((x0 + hx, FACADE_Y + 0.3, zz), (x0 + hx + dx, FACADE_Y + 0.3 + dy, zz), 0.025, 0.025, "iron", segs=5)
    box(f, (0.0, 0.0, -0.02), (w, 12.0, 0.1), "pave")                                   # forecourt / compound yard
    box(WORLD, (GATE_E_PIER[0], FACADE_Y - 0.01, -0.02), (DC_CORNER.x + 0.1, FACADE_Y + 1.2, PAVE_Z), "pave")  # in front of the splay
    # the station block, set back ~12 m: three storeys of round-arched verandah loggias, 11 bays (3+5+3)
    by0, bw, bays = 12.0, 30.0, 11
    sx = w / 2 - bw / 2
    bay = bw / bays
    for lvl in range(3):
        z0 = lvl * 4.0
        box(f, (sx, by0 + 2.4, z0), (sx + bw, by0 + 2.6, z0 + 4.0), "brick_red")       # back wall of the loggia
        for k in range(bays):
            xx = sx + k * bay
            box(f, (xx, by0, z0), (xx + 0.55, by0 + 0.6, z0 + 2.7), "brick_red")       # pier
            arch_band(f, xx + 0.55, xx + bay, by0, by0 + 0.6, z0 + 2.7, (bay - 0.55) / 2, "stucco", thickness=0.4)
            window(f, xx + bay / 2 + 0.27, z0 + 0.9, w=1.0, h=1.9, wall_y=by0 + 2.38)
        box(f, (sx + bw - 0.55, by0, z0), (sx + bw, by0 + 0.6, z0 + 2.7), "brick_red")
        box(f, (sx, by0 - 0.05, z0 + 3.6), (sx + bw, by0 + 2.6, z0 + 4.0), "stucco")   # floor band
        if lvl > 0:
            box(f, (sx, by0 - 0.05, z0), (sx + bw, by0 + 0.1, z0 + 0.95), "stucco")    # balustrade
    roof_pitched(f, sx, sx + bw, by0 - 0.3, by0 + 5.5, 12.0, 15.0, overhang=0.4)
    tw = bay * 1.6                                                                       # central tower
    tx = w / 2 - tw / 2
    box(f, (tx, by0 - 0.3, 12.0), (tx + tw, by0 + 4.5, 18.5), "brick_red")
    for zz in (13.4, 16.2):
        arch_band(f, tx + 0.8, tx + tw - 0.8, by0 - 0.32, by0 - 0.28, zz, (tw - 1.6) / 2, "stucco", thickness=0.3)
    bm = bmesh.new()                                                                     # pyramidal roof
    base = [Vector((tx - 0.3, by0 - 0.6, 18.5)), Vector((tx + tw + 0.3, by0 - 0.6, 18.5)), Vector((tx + tw + 0.3, by0 + 4.8, 18.5)), Vector((tx - 0.3, by0 + 4.8, 18.5))]
    apex = bm.verts.new(Vector((tx + tw / 2, by0 + 2.1, 22.5)))
    bv = [bm.verts.new(p) for p in base]
    for k in range(4):
        bm.faces.new((bv[k], bv[(k + 1) % 4], apex))
    finish(bm, f, "tile", "tower_roof")
    cyl(f, (tx + tw / 2, by0 + 2.1, 23.3), 0.04, 1.6, "iron", segs=6)                   # flagstaff
    return f


DC_H0, DC_EAVE = 4.6, 8.1   # Dong Chong: cornice top over the shopfront; eave line (photo-fitted, louza-v2)
DC_W = 16.6                  # frontage: the letter run ends ~16.5 m from the corner (photo fit)
DC_PIERS = (0.0, 2.3, 5.2, 10.4, DC_W - 0.42)   # shop-bay pilasters, photo-fitted (the bays are not equal)
DC_WINS = (0.9, 4.2, 6.95, 10.05, 12.9, 15.6)    # upper windows; the first four photo-fitted
# louza-v3, tuned on the residuals of BOTH photographs (Commons and BnF, including their sill and lamp points, so
# those are no longer held out; see docs/louza-v3-notes.md): Dong Chong's windows sat ~0.25 m
# too high at the head and ~0.12 m at the sill; the wing's ~0.2 m too low; the corner cap ~0.5 m too far west;
# the letter run ~0.15 m too long; the lamp ~0.25 m too far over the road
DC_WIN_Z, DC_WIN_H = DC_H0 + 0.98, 1.81
SPLAY_WIN_Z = 5.75
LAMP_ARM = 1.3
EAVE_DEPTH = 1.5             # the photos' eave throws the whole top of the upper storey into shadow


def raised_letters(frame, text, x0, x1, z, y, height, spacing=1.12):
    """Raised serif letters standing proud of the wall, fitted to x0..x1 (as 'DONG CHONG CYCLE & MOTOR Co.')."""
    bpy.ops.object.text_add(location=(0, 0, 0))
    t = bpy.context.object
    t.data.body = text
    try:
        t.data.font = bpy.data.fonts.load(SERIF)
    except RuntimeError:
        pass
    t.data.size = 1.0
    t.data.space_character = spacing
    t.data.extrude = 0.05
    t.data.resolution_u = 4
    t.data.align_x = "LEFT"
    bpy.context.view_layer.update()
    bpy.ops.object.convert(target="MESH")
    t = bpy.context.object
    me = t.data
    xs = [v.co.x for v in me.vertices]
    ys = [v.co.y for v in me.vertices]
    sx = (x1 - x0) / (max(xs) - min(xs))
    sz = height / (max(ys) - min(ys))
    me.transform(Matrix.Translation((-min(xs), -min(ys), 0)))
    me.transform(Matrix.Diagonal((sx, sz, 1.0, 1)))
    me.transform(Matrix.Rotation(math.pi / 2, 4, "X"))  # stand the text up, facing -Y
    me.transform(Matrix.Translation((x0, y, z)))
    me.transform(frame.m)
    me.materials.clear()
    me.materials.append(M("iron"))
    PARTS.append((t, "iron"))
    return sx, sz


def dong_chong(x0, w):
    """同昌車行 Dong Chong Cycle & Motor Co. (604 Nanking Road), next to the station gate in both 1925
    photographs. A corner building: a splayed wing turned 38° to the street flanks the station forecourt
    (sooty stucco, two dark shuttered windows, a notice board, a side door, a tall corner pier under a tiled
    cap); on the street face four tall pilastered shop bays with fret valances under a deep cornice, the
    raised letters starting at the corner, tall white sash windows, small scalloped awnings, hanging signs
    and a round emblem, raised characters between the windows, and a deep eave of small tiles with dormer
    hoods that runs on into the next shops."""
    f = Frame(x0, w, 1)
    H0, EAVE = DC_H0, DC_EAVE
    piers = DC_PIERS
    for a, b in zip(piers, piers[1:]):
        shop_ground(f, a, b + (0.42 if b == piers[-1] else 0.0), "glass", goods=False, lantern=False, h=H0 - 0.45)
    for xx in piers:                                                                     # stucco pilasters with caps
        box(f, (xx, -0.16, 0), (xx + 0.42, 0.1, H0 - 0.45), "stucco")
        box(f, (xx - 0.07, -0.24, H0 - 0.75), (xx + 0.49, 0.1, H0 - 0.6), "stucco")
    box(f, (-0.05, -0.32, H0 - 0.45), (w + 0.05, 0.3, H0 - 0.1), "stucco")              # deep cornice / fascia
    box(f, (-0.05, -0.4, H0 - 0.1), (w + 0.05, 0.3, H0), "stucco")                      # cornice lip
    box(f, (0, 0.0, H0), (w, 0.3, EAVE), "stucco")                                       # upper wall
    box(f, (0, 0.3, H0 - 0.45), (w, 10, EAVE), "brick_gr")                               # the body behind
    raised_letters(f, "DONG CHONG CYCLE & MOTOR Co.", 0.25, w - 0.25, H0 + 0.12, -0.06, 0.56)
    for a, b in ((DC_PIERS[2] + 0.45, DC_PIERS[3] - 0.03), (DC_PIERS[3] + 0.45, DC_PIERS[4] - 0.03)):
        shop_blind(f, a, b, H0 - 0.5)
    for k, cx in enumerate(DC_WINS):
        window(f, cx, DC_WIN_Z, w=0.78, h=DC_WIN_H, awning=(k in (1, 2, 3, 5)), wall_y=0.0)
        box(f, (cx - 0.5, -0.1, DC_WIN_Z + DC_WIN_H + 0.12), (cx + 0.5, 0.0, DC_WIN_Z + DC_WIN_H + 0.24), "stucco")  # head moulding
    sign(f, "dc_vert", 2.65, H0 + 0.95, 2.15, y=-0.04)                                   # raised characters (photo-fitted)
    sign(f, "dc_vert2", 14.3, H0 + 1.15, 2.2, y=-0.04)
    sign(f, "round", 1.6, H0 + 0.95, 0.8, y=-0.12, along=True)                          # round emblem on a bracket
    for cx in (6.15, 11.2):                                                              # hanging box signs (photo-fitted)
        box(f, (cx - 0.02, -0.75, H0 + 1.35), (cx + 0.02, 0.0, H0 + 1.4), "iron")
        for dx in (-0.25, 0.25):
            box(f, (cx + dx - 0.01, -0.72, H0 + 0.95), (cx + dx + 0.01, -0.7, H0 + 1.36), "iron")
        sign(f, "emblem", cx, H0 + 0.35, 0.6, y=-0.71)
    deep_eave(f, -0.05, w, EAVE, depth=EAVE_DEPTH)                                       # ends flush with the first eave_shop's
    dormer(f, 12.3, 1.5, EAVE + 0.95)                                                    # roof pavilions: photo-fitted at x ≈ 0.3, 4.7, 9.1, 13.5

    sign(f, "tongchang", w - 0.25, 0.9, 2.6, y=-0.18, along=True)
    for a, b in zip(piers, piers[1:]):                                                   # bicycles in the windows
        cx = (a + b) / 2 + 0.2
        for sx in (-0.42, 0.42):
            bm = bmesh.new()
            bmesh.ops.create_circle(bm, cap_ends=False, segments=20, radius=0.33)
            for v in bm.verts:
                v.co = Vector((cx + sx + v.co.x, 0.9, 0.95 + v.co.y))
            o = finish(bm, f, "iron", "wheel", uv=False)
            o.modifiers.new("w", "WIREFRAME").thickness = 0.03
        cyl(f, (cx, 0.9, 1.35), 0.02, 0.9, "iron", segs=5, axis="X")

    # the splayed corner wing (the "two-storey stucco building with dark shutters" left of the corner)
    d = Vector((math.cos(-SPLAY), math.sin(-SPLAY)))
    far = DC_CORNER - d * SPLAY_LEN
    fc = frame_at(far.x, far.y, -SPLAY)
    L, TOP = SPLAY_LEN, 8.4
    box(fc, (0, 0, 0), (L, 6.0, TOP), "stucco")
    box(fc, (-0.05, -0.32, H0 - 0.45), (L, 0.05, H0 - 0.1), "stucco")                   # cornice continues round
    box(fc, (-0.05, -0.4, H0 - 0.1), (L, 0.05, H0), "stucco")
    box(fc, (-0.05, -0.22, TOP - 0.5), (L, 0.05, TOP - 0.15), "stucco")                 # top cornice
    box(fc, (0, -0.12, TOP - 0.15), (L, 0.1, TOP + 0.45), "stucco")                     # parapet
    box(fc, (L - 0.5, -0.2, 0), (L + 0.02, 0.08, H0 - 0.45), "stucco")                  # corner pilaster
    box(fc, (-0.1, -0.15, 0), (0.35, 0.1, TOP - 0.15), "stucco")                        # end pilaster
    for cx in (1.4, 3.95):                                                               # two dark shuttered windows
        window(fc, cx, SPLAY_WIN_Z, w=1.15, h=1.95, fk="timber", bars=False)
        box(fc, (cx - 0.72, -0.16, SPLAY_WIN_Z + 2.04), (cx + 0.72, 0.0, SPLAY_WIN_Z + 2.12), "stucco")  # hood moulding
    # ground floor: a framed notice board under a little hood, a side door with a plate over it
    box(fc, (0.75, -0.12, 1.05), (2.75, 0.0, 2.75), "timber")
    sign(fc, "notice", 1.75, 1.6, 0.55, y=-0.13)
    box(fc, (0.6, -0.35, 2.75), (2.9, 0.0, 2.95), "stucco")
    box(fc, (L - 1.45, -0.02, 0), (L - 0.6, 0.15, 2.75), "interior")                    # side door
    box(fc, (L - 1.55, -0.1, 2.75), (L - 0.5, 0.0, 2.9), "timber")
    box(fc, (L - 1.3, -0.12, 3.05), (L - 0.75, -0.08, 3.4), "porcelain")                # enamel plate
    # the tall corner pier under a tiled cap with upturned corners (top left of the photo)
    # (v3: over the corner, just east of it, flush with the street face and not hanging over the wing; both
    # photos put the cap east of v2's, which stood inside the wing)
    box(f, (-0.05, 0.0, TOP - 0.15), (1.05, 1.0, TOP + 1.3), "stucco")
    tiled_cap(f, -0.05, 1.05, 0.0, 1.0, TOP + 1.3, rise=0.5, over=0.4, lift=0.3)
    roof_pitched(fc, 0.2, L - 1.0, 0.1, 3.0, TOP - 0.2, TOP + 1.2, overhang=0.0)
    return f


def eave_shop(x0, w, signs=(), banner=None, dormers=(0.5,), awnings=(0,), east_wall=True, upper=None):
    """A shop east of Dong Chong under the same long eave (the photo's continuous eave and dormer hoods):
    open timber shopfront, stucco upper storey with small white sash windows and scalloped awnings."""
    f = Frame(x0, w, 1)
    H0, EAVE = DC_H0 - 0.2, DC_EAVE
    shop_ground(f, 0, w, "open", shutters=random.uniform(0.2, 0.6), h=H0 - 0.25)
    if east_wall:  # party wall on the east side only (the next shophouse brings its own west wall)
        box(f, (w, 0, 0), (w + 0.12, 9.0, EAVE), "brick_gr")
    box(f, (-0.05, -0.2, H0 - 0.25), (w + 0.05, 0.3, H0 + 0.1), "stucco")
    box(f, (0, 0.0, H0), (w, 0.3, EAVE), "stucco")
    box(f, (0, 4.3, H0), (w, 9.0, EAVE), "brick_gr")
    for k, fx in enumerate((0.28, 0.72)):
        window(f, w * fx, H0 + 1.0, w=0.75, h=1.8, awning=(k in awnings), wall_y=0.0)
    deep_eave(f, 0.0, w, EAVE, depth=EAVE_DEPTH)                                         # abuts its neighbours' eaves, no overlap
    for fx in dormers:
        dormer(f, w * fx, 1.5, EAVE + 0.95)
    if upper:  # a long board hung on an iron bracket from the upper wall, perpendicular to the street (the photos'
        # right half shows several; which shops and wording are reconstruction)
        sign(f, upper, w - 0.3, H0 + 0.55, 2.6, y=-0.02, along=True)
    for xx in (w * 0.28, w * 0.72):  # lanterns under the eave (period-typical; reconstruction)
        cyl(f, (xx, -0.9, EAVE - 0.75), 0.2, 0.42, "lantern", segs=10)
        box(f, (xx - 0.01, -0.91, EAVE - 0.54), (xx + 0.01, -0.89, EAVE - 0.05), "iron")
    for k, sid in enumerate(signs):
        sign(f, sid, 0.12 if k == 0 else w - 0.12, 1.2, 2.3, y=-0.1, along=True)
    if banner:
        sign(f, banner, w * 0.62, H0 + 0.2, 3.0, y=-0.2)
    return f


def bg_block(x0, x1, y0, h, storeys, balconies=(), name="bg"):
    """A Western commercial block behind the shops (the large building filling the 1925 photo's background):
    rendered base, a string course at every floor, pilaster strips, framed window pairs, iron balconies,
    a heavy cornice and a parapet with piers. Darkened in the grime pass. Design is reconstruction."""
    f = Frame(x0, x1 - x0, 1)
    f.m = Matrix.Translation((x0, y0, 0))
    W = x1 - x0
    box(f, (0, 0, 0), (W, 12, h), "stucco")
    base = 4.6
    fh = (h - base - 1.6) / storeys
    nb = int(W / 3.2)
    bay = W / nb
    box(f, (-0.1, -0.25, base - 0.35), (W + 0.1, 0.0, base), "stucco")
    for lvl in range(storeys):
        z = base + lvl * fh
        box(f, (-0.05, -0.16, z), (W + 0.05, 0.0, z + 0.22), "stucco")                   # string course
        for k in range(nb):
            cx = (k + 0.5) * bay
            for dx in (-0.55, 0.55):
                window(f, cx + dx, z + 0.75, w=0.75, h=min(1.9, fh - 1.2), fk="stucco", wall_y=0.0)
            if (k, lvl) in balconies:
                box(f, (cx - 1.25, -0.9, z + 0.6), (cx + 1.25, 0.0, z + 0.72), "stucco")
                box(f, (cx - 1.25, -0.9, z + 1.62), (cx + 1.25, -0.84, z + 1.67), "iron")
                for t in range(11):
                    xx = cx - 1.2 + t * 0.24
                    box(f, (xx - 0.012, -0.88, z + 0.72), (xx + 0.012, -0.86, z + 1.62), "iron")
                for sx in (-1.25, 1.19):
                    box(f, (cx + sx, -0.9, z + 0.72), (cx + sx + 0.06, 0.0, z + 1.67), "iron")
    for k in range(0, nb + 1, 2):                                                        # pilaster strips
        xx = min(k * bay, W - 0.5)
        box(f, (xx, -0.12, base), (xx + 0.5, 0.0, h - 1.2), "stucco")
    box(f, (-0.2, -0.3, h - 1.6), (W + 0.2, 0.0, h - 1.25), "stucco")                    # frieze
    box(f, (-0.45, -0.75, h - 1.25), (W + 0.45, 0.0, h - 0.8), "stucco")                 # heavy cornice
    box(f, (0, -0.2, h - 0.8), (W, 0.0, h + 0.3), "stucco")                              # parapet
    for k in range(nb + 1):
        xx = min(k * bay, W - 0.4)
        box(f, (xx, -0.26, h - 0.8), (xx + 0.4, 0.05, h + 0.5), "stucco")               # parapet piers
        cyl(f, (xx + 0.2, -0.1, h + 0.62), 0.16, 0.24, "stucco", segs=8, r2=0.06)       # urn finials
    TINTS.append((x0, x1, y0 - 1.5, y0 + 13, 1.0))   # haze already pales them, as in the photos


# ---------------------------------------------------------------------------------------------- the street
def street():
    box(WORLD, (X0, -5.0, -0.1), (X1, 5.0, 0.0), "road")
    for s in (1, -1):
        y0, y1 = sorted((s * 5.0, s * FACADE_Y))
        box(WORLD, (X0, y0 + (0.18 if s > 0 else 0), -0.1), (X1, y1 - (0 if s > 0 else 0.18), PAVE_Z), "pave")
        ky = s * 5.0
        box(WORLD, (X0, min(ky, ky + s * 0.18) if s > 0 else ky - 0.18, -0.1), (X1, ky + 0.18 if s > 0 else ky, PAVE_Z + 0.01), "granite")
    # the tram tracks are drawn by src/walk/TramTracks.tsx over the whole street (louza-v3 removed the GLB's own
    # flush rail heads, which sat under it and would only z-fight)
    # (no manhole covers: in near-black iron they read as holes in the road, and the photographs show none)


POLE_H = 11.0
ARMS = ((10.5, 2.4, 5), (9.9, 2.0, 4), (9.3, 1.4, 3))   # crossarm height, length, insulators


def pole(x, y, lamp=True, lamp_z=8.4):
    cyl(WORLD, (x, y, POLE_H / 2), 0.14, POLE_H, "pole", segs=10, r2=0.09)
    tops = []
    for zz, L, n in ARMS:
        box(WORLD, (x - L / 2, y - 0.06, zz - 0.06), (x + L / 2, y + 0.06, zz + 0.06), "pole")
        row = []
        for k in range(n):
            xx = x - L / 2 + 0.15 + k * (L - 0.3) / (n - 1)
            cyl(WORLD, (xx, y, zz + 0.13), 0.04, 0.12, "porcelain", segs=6)
            row.append(Vector((xx, y, zz + 0.2)))
        tops.append(row)
    if lamp:  # gooseneck bracket lamp with a conical shade, reaching over the road (high on the pole, as in the photo)
        s = -1 if y > 0 else 1
        box(WORLD, (x - 0.03, y, lamp_z + 0.55), (x + 0.03, y + s * (LAMP_ARM - 0.05), lamp_z + 0.61), "iron")
        box(WORLD, (x - 0.025, y + s * 0.1, lamp_z), (x + 0.025, y + s * 0.16, lamp_z + 0.6), "iron")
        cyl(WORLD, (x, y + s * LAMP_ARM, lamp_z + 0.38), 0.04, 0.4, "iron", segs=6)
        cyl(WORLD, (x, y + s * LAMP_ARM, lamp_z + 0.1), 0.32, 0.26, "iron", segs=14, r2=0.06)
        cyl(WORLD, (x, y + s * LAMP_ARM, lamp_z), 0.09, 0.12, "bulb", segs=10)
    return tops


def wire(a, b, sag=0.35, r=0.012):
    """A sagging wire (catenary-ish) as a thin tube."""
    curve = bpy.data.curves.new("wire", "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = r
    curve.bevel_resolution = 0
    sp = curve.splines.new("POLY")
    n = 10
    sp.points.add(n)
    for i in range(n + 1):
        t = i / n
        p = a.lerp(b, t)
        p.z -= sag * 4 * t * (1 - t)
        sp.points[i].co = (p.x, p.y, p.z, 1)
    o = bpy.data.objects.new("wire", curve)
    COLL.objects.link(o)
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.convert(target="MESH")
    o = bpy.context.object
    o.data.materials.append(M("iron"))
    PARTS.append((o, "iron"))


# north poles photo-placed in louza-v2: one in front of Dong Chong between "G" and "C", one where the
# letter run ends; south poles as in v1
POLES_N = (-29.5, -20.5, -11.4, -2.0, 5.4, 14.0, 22.5)
LAMPS_N = (-20.5, -11.4, 14.0)
POLES_S = (-22.5, -9.5, 4.0, 17.5, 31.0)


def overhead():
    """Dense wiring as in the photos: three crossarms a pole (12 wires a side), tram span and contact
    wires, and service drops to the buildings."""
    tn = [pole(x, 5.45, lamp=(x in LAMPS_N), lamp_z=7.35) for x in POLES_N]
    ts = [pole(x, -5.45, lamp=(x > -20)) for x in POLES_S]
    for tops in (tn, ts):
        for a, b in zip(tops, tops[1:]):
            for ra, rb in zip(a, b):
                for k, (pa, pb) in enumerate(zip(ra, rb)):
                    wire(pa, pb, sag=0.35 + 0.08 * ((k * 7) % 5) + 0.02 * (pb - pa).length / 5)
    for xn in POLES_N:  # tram span wires across the street to the nearest south pole, and a contact wire over each track
        xs = min(POLES_S, key=lambda v: abs(v - xn))
        if abs(xs - xn) < 7:
            wire(Vector((xn, 5.45, 6.6)), Vector((xs, -5.45, 6.6)), sag=0.25)
            wire(Vector((xn, 5.45, 7.2)), Vector((xs, -5.45, 7.4)), sag=0.35, r=0.008)
    for ty in (-1.7, 1.7):
        wire(Vector((X0, ty, 5.8)), Vector((X1, ty, 5.8)), sag=0.05, r=0.01)
    rnd = random.Random(5)
    for tops, y_wall in ((tn, FACADE_Y + 0.2), (ts, -FACADE_Y - 0.2)):  # service drops to the buildings
        for arms in tops:
            for k in range(4):
                p = rnd.choice(arms[rnd.randrange(3)])
                wire(p, Vector((p.x + rnd.uniform(-4, 4), y_wall, rnd.uniform(6.3, 8.0))), sag=0.25, r=0.008)


TINTS = []   # (x0, x1, y0, y1, factor): darker zones for the grime pass


# ------------------------------------------------------------------------------------------------- compose
def build():
    street()
    overhead()
    # north side, west -> east, as in the 1925 photographs
    stucco_house(X0, 9.0)
    TINTS.append((X0 - 1, X0 + 9, FACADE_Y - 1, FACADE_Y + 11, 0.85))
    tree(-17.6, 12.6)
    louza_gate(X0 + 9.0, X0 + 20.0)
    dong_chong(DC_CORNER.x, DC_W)
    x = DC_CORNER.x + DC_W
    for k, (sg, bn, dm, aw, up) in enumerate(((("clock",), None, (0.3,), (0,), "hats"), ((), "sale1", (0.4,), (1,), None),
                                              (("silk",), None, (0.5,), (0, 1), "tea"))):
        eave_shop(x, 4.0, sg, bn, dm, aw, east_wall=(k < 2), upper=up)
        x += 4.0
    bg_block(-13.0, 15.0, 26.5, 30.0, 6, balconies={(1, 2), (2, 2), (5, 2), (6, 2), (3, 4), (4, 4), (0, 1), (7, 1)})
    bg_block(15.0, 36.0, 24.0, 27.0, 5, balconies={(0, 1), (0, 2), (0, 3), (5, 1), (5, 2), (5, 3)})
    bg_block(36.0, 58.0, 22.0, 25.0, 5, balconies={(1, 2), (2, 2), (4, 3)})   # the photo's background runs on to the frame edge
    # one white sale banner on the whole street (Jenny: the rest read as repeated clutter): the GREAT SALE above,
    # by the Dong Chong corner; none on these shops or on the south side
    for k, (v, sg, bn) in enumerate((("C", ("pharm",), None), ("A", ("hats", "tea"), None), ("B", (), None))):
        if x >= X1 - 0.5:
            break
        w = min(4.0, X1 - x)
        shophouse(x, w, 1, v, sg, bn)
        x += w
    # south side: the same kit, turned to face north
    x, kinds = X0, ["B", "A", "C", "A", "B", "C", "A", "B", "C", "A", "B", "A", "C", "B", "A"]
    boards = ["clock", "silk", "pharm", "tea", "hats", None, "silk", "tea", None, "pharm", "clock", None, "silk", "hats", "tea"]
    banners = [None] * 15
    k = 0
    while x < X1 - 0.5:
        w = min(4.0, X1 - x)
        shophouse(x, w, -1, kinds[k % len(kinds)], (boards[k % len(boards)],) if boards[k % len(boards)] else (), banners[k % len(banners)])
        x += w
        k += 1


def join_by_material():
    """One object per material: every material is a single draw call for the whole section."""
    groups = {}
    for o, key in PARTS:
        if o.name in bpy.data.objects:
            groups.setdefault(key, []).append(o)
    merged = []
    for key, objs in groups.items():
        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            o.select_set(True)
            for md in list(o.modifiers):
                bpy.context.view_layer.objects.active = o
                bpy.ops.object.modifier_apply(modifier=md.name)
        bpy.context.view_layer.objects.active = objs[0]
        if len(objs) > 1:
            bpy.ops.object.join()
        j = bpy.context.view_layer.objects.active
        j.name = j.data.name = f"Louza_{key}"
        for poly in j.data.polygons:
            poly.use_smooth = key in ("leaf", "lantern", "pole", "bark")
        merged.append(j)
    return merged


WALLS = ("stucco", "brick_gr", "brick_red")


def bisect_grid(o, step=0.65):
    """Cut the street-facing wall faces on a world-aligned grid so vertex grime can vary across a façade
    (big boxes otherwise have four corners and the soot could only be a gradient). Only large faces that
    look onto the street are cut (north side faces -Y, south side +Y, splayed wing included), so hidden
    backs, party walls and interiors cost nothing."""
    bm = bmesh.new()
    bm.from_mesh(o.data)

    def targets():
        fs = [f for f in bm.faces if f.calc_area() > 0.5 and f.normal.y * (1 if f.calc_center_median().y < 0 else -1) > 0.5]
        es = {e for f in fs for e in f.edges}
        vs = {v for f in fs for v in f.verts}
        return list(vs) + list(es) + fs

    for axis in (0, 2):
        cs = [v.co[axis] for v in bm.verts]
        k = math.floor(min(cs) / step) + 1
        while k * step < max(cs):
            co, no = Vector((0, 0, 0)), Vector((0, 0, 0))
            co[axis], no[axis] = k * step + 0.013, 1.0   # offset so cuts never sit on existing edges
            bmesh.ops.bisect_plane(bm, geom=targets(), plane_co=co, plane_no=no)
            k += 1
    bm.to_mesh(o.data)
    bm.free()


def clamp01(v):
    return max(0.0, min(1.0, v))


def grime(objs):
    """Weathering in vertex colour, multiplied over the base texture. Walls: world-space soot blotches at
    two scales, vertical rain streaks, a dirt band at the pavement and darker zones (TINTS) for the
    background blocks: the 1925 photographs show dark, smoke-stained, blotchy walls. Other materials keep
    a mild splash-and-jitter."""
    rnd = random.Random(30)
    for o in objs:
        me = o.data
        if "Grime" in me.color_attributes:
            continue
        key = o.name.replace("Louza_", "")
        if key in WALLS:
            bisect_grid(o)
        ca = me.color_attributes.new("Grime", "BYTE_COLOR", "CORNER")
        for poly in me.polygons:
            j = 0.9 + 0.12 * rnd.random()
            for li in poly.loop_indices:
                p = me.vertices[me.loops[li].vertex_index].co
                tint = 1.0
                for x0, x1, y0, y1, fac in TINTS:
                    if x0 <= p.x <= x1 and y0 <= p.y <= y1:
                        tint *= fac
                if key in WALLS:
                    big = mnoise.fractal(p * 0.5, 0.8, 2.0, 3)
                    mid = mnoise.noise(p * 1.4 + Vector((5.1, 2.2, 9.7)))
                    streak = mnoise.noise(Vector(((p.x + p.y) * 1.7, 3.7, p.z * 0.16)))
                    # louza-v3: gentle at the metre scale (soft vertex blotches read as tree shadow); the sharp
                    # mottling of the photographs lives in the stucco texture
                    v = 0.88 + 0.2 * max(-1.0, min(1.0, big)) + 0.05 * mid - 0.12 * max(0.0, streak)
                    v *= 0.68 + 0.32 * clamp01((p.z - PAVE_Z) / 1.5)
                elif key == "tile":
                    v = 0.82 + 0.18 * mnoise.noise(p * 0.8) * j
                else:
                    splash = 0.7 + 0.3 * clamp01((p.z - PAVE_Z) / 1.1)
                    soot = 1.0 - 0.18 * clamp01((p.z - 6.0) / 2.0) if poly.normal.z < 0.5 else 1.0
                    v = splash * soot * j
                v = clamp01(v * tint)
                ca.data[li].color = (v, v * 0.98, v * 0.95, 1.0)


def tris(objs):
    n = 0
    for o in objs:
        o.data.calc_loop_triangles()
        n += len(o.data.loop_triangles)
    return n


# ------------------------------------------------------------------------------------------------ previews
def stage():
    scn = bpy.context.scene
    scn.render.engine = "BLENDER_EEVEE"
    scn.render.resolution_x, scn.render.resolution_y = 1600, 1000
    scn.view_settings.view_transform = "AgX"
    w = bpy.data.worlds.new("W")
    scn.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.82, 0.78, 0.7, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.1
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.0
    sun.data.color = (1.0, 0.95, 0.86)
    sun.data.angle = math.radians(3)
    sun.rotation_euler = (math.radians(50), 0, math.radians(150))
    COLL.objects.link(sun)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    COLL.objects.link(cam)
    scn.camera = cam
    return cam


def shot(cam, eye, target, lens, name):
    cam.location = Vector(eye)
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    bpy.context.scene.render.filepath = os.path.join(PREV, name)
    bpy.ops.render.render(write_still=True)


def control_points():
    """World positions (Blender XYZ) of the features marked on the 1925 photograph for the photo match."""
    d = Vector((math.cos(-SPLAY), math.sin(-SPLAY), 0))
    n = Vector((math.sin(SPLAY), math.cos(SPLAY), 0))  # into the splay wing
    far = Vector((DC_CORNER.x, DC_CORNER.y, 0)) - d * SPLAY_LEN
    sp = lambda lx, ly, z: far + d * lx + n * ly + Vector((0, 0, z))
    c = Vector((DC_CORNER.x, DC_CORNER.y, 0))
    pts = {
        "corner_cornice": c + Vector((0, -0.4, DC_H0)),
        "corner_parapet": c + Vector((0, -0.12, 8.85)),
        "corner_cap": c + Vector((0.5, 0.5, 8.4 + 1.3 + 0.5 + 0.3 * 0.4 + 0.1)),
        "pier_e_cap": Vector((sum(GATE_E_PIER) / 2, FACADE_Y - 0.18, 3.62)),
        "letters_start": c + Vector((0.25, -0.11, DC_H0 + 0.12)),
        "letters_end": c + Vector((DC_W - 0.25, -0.11, DC_H0 + 0.12)),
        "lamp_n1": Vector((POLES_N[2], 5.45 - LAMP_ARM, 7.35)),
        "pole_n2_foot": Vector((POLES_N[3], 5.45, PAVE_Z)),
        "pole_n3_foot": Vector((POLES_N[4], 5.45, PAVE_Z)),
        "dc_win1_tl": c + Vector((DC_WINS[0] - 0.39 - 0.08, -0.04, DC_WIN_Z + DC_WIN_H + 0.08)),
        "splay_winR_tr": sp(3.95 + 0.575 + 0.08, -0.04, SPLAY_WIN_Z + 1.95 + 0.08),
        "splay_winL_tl": sp(1.4 - 0.575 - 0.08, -0.04, SPLAY_WIN_Z + 1.95 + 0.08),
        "eave_corner": c + Vector((0, -EAVE_DEPTH - 0.02, DC_EAVE - 0.16)),
        # checks: these photo positions were never used in the fit; they mainly test heights (the windows' x
        # came from other photo points)
        "dc_win1_sill_bl": c + Vector((DC_WINS[0] - 0.39 - 0.12, -0.12, DC_WIN_Z - 0.14)),
        "dc_win2_sill_bl": c + Vector((DC_WINS[1] - 0.39 - 0.12, -0.12, DC_WIN_Z - 0.14)),
        # fresh checks (louza-v3): marked on both photos after the geometry was frozen, never tuned on
        "splay_winR_bl": sp(3.95 - 0.575 - 0.08, -0.04, SPLAY_WIN_Z - 0.08),
        "splay_winL_bl": sp(1.4 - 0.575 - 0.08, -0.04, SPLAY_WIN_Z - 0.08),
    }
    return {k: [round(v.x, 3), round(v.y, 3), round(v.z, 3)] for k, v in pts.items()}


def photo_cam(cam):
    """Camera fitted to the 1925 photograph (blender/photo_fit.py writes photo_fit.json; fallback = first guess)."""
    fit = os.path.join(PREV, "photo_fit.json")
    g = json.load(open(fit)) if os.path.exists(fit) else {"pos": [-20.3, -6.0, 1.26], "bearing": 38.0, "pitch": 7.3, "hfov": 57.5}
    cam.location = Vector(g["pos"])
    cam.rotation_euler = (math.radians(90 + g["pitch"]), 0, math.radians(-g["bearing"]))
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.sensor_width = 36
    cam.data.lens = 18 / math.tan(math.radians(g["hfov"] / 2))
    return g


def main():
    build()
    objs = join_by_material()
    grime(objs)
    print(f"LOUZA objects={len(objs)} tris={tris(objs)}")
    json.dump(control_points(), open(os.path.join(PREV, "control_world.json"), "w"), indent=1)
    cam = stage()
    if os.environ.get("LOUZA_SHOTS", "all") != "none":
        scn = bpy.context.scene
        scn.render.resolution_x, scn.render.resolution_y = 1440, 1020   # the photograph's aspect
        photo_cam(cam)
        scn.render.filepath = os.path.join(PREV, "photo-match.png")
        bpy.ops.render.render(write_still=True)
        scn.render.resolution_x, scn.render.resolution_y = 1600, 1000
    if os.environ.get("LOUZA_SHOTS", "all") == "all":
        shot(cam, (X0 + 30.0, -6.5, 1.62), (X0 + 14.0, FACADE_Y, 3.0), 24, "eye-gate.png")
        shot(cam, (X0 + 50.0, 6.8, 1.62), (X0 + 20.0, 6.0, 3.0), 24, "eye-pavement-north.png")
        shot(cam, (X0 + 10.0, -6.8, 1.62), (X0 + 40.0, -7.0, 3.0), 24, "eye-pavement-south.png")
        shot(cam, (X0 + 30.0, -30.0, 22.0), (X0 + 30.0, 4.0, 2.0), 30, "overview.png")
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    path = os.path.join(OUT, "louza_section.glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True,
                              export_image_format="WEBP", export_yup=True, export_vertex_color="MATERIAL")
    print(f"EXPORTED {path} {os.path.getsize(path) // 1024} kB")


main()
