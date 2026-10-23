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
        "leaf": lambda: mat("Leaf", color="#3d4a2c", rough=0.9),
        "lantern": lambda: mat("Lantern", color="#9e2a1f", rough=0.7, emit="#c8452a", emit_strength=0.6),
        "bulb": lambda: mat("Bulb", color="#f3e3b6", rough=0.4, emit="#f6dc9a", emit_strength=2.0),
        "porcelain": lambda: mat("Porcelain", color="#e8e4da", rough=0.3),
        "pole": lambda: mat("PoleWood", "timber_c.png", rough=0.85),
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
def shop_ground(f, x0, x1, kind="open", shutters=0.4, goods=True, lantern=True):
    """Ground-floor shopfront: timber posts, fascia beam, fret valance, shutter boards, a deep interior."""
    h = 3.6
    box(f, (x0, -0.02, 0), (x0 + 0.22, 0.25, h), "timber")
    box(f, (x1 - 0.22, -0.02, 0), (x1, 0.25, h), "timber")
    box(f, (x0, -0.08, h - 0.55), (x1, 0.25, h), "timber")                    # fascia beam
    quad(f, [(x0 + 0.22, -0.09, h - 0.95), (x1 - 0.22, -0.09, h - 0.95), (x1 - 0.22, -0.09, h - 0.55), (x0 + 0.22, -0.09, h - 0.55)], "fret")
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


def window(f, cx, z, w=0.9, h=1.6, shutters=False, awning=False, wall_y=0.0):
    t = 0.08  # frame: four bars around the opening (not a solid board)
    box(f, (cx - w / 2 - t, wall_y - 0.04, z - t), (cx + w / 2 + t, wall_y + 0.02, z), "plaster")
    box(f, (cx - w / 2 - t, wall_y - 0.04, z + h), (cx + w / 2 + t, wall_y + 0.02, z + h + t), "plaster")
    box(f, (cx - w / 2 - t, wall_y - 0.04, z), (cx - w / 2, wall_y + 0.02, z + h), "plaster")
    box(f, (cx + w / 2, wall_y - 0.04, z), (cx + w / 2 + t, wall_y + 0.02, z + h), "plaster")
    box(f, (cx - w / 2, wall_y + 0.0, z), (cx + w / 2, wall_y + 0.08, z + h), "glass")  # set back into the reveal
    box(f, (cx - 0.02, wall_y - 0.06, z), (cx + 0.02, wall_y - 0.02, z + h), "plaster")                                # mullion
    box(f, (cx - w / 2, wall_y - 0.06, z + h * 0.55), (cx + w / 2, wall_y - 0.02, z + h * 0.55 + 0.04), "plaster")     # sash rail
    box(f, (cx - w / 2 - 0.12, wall_y - 0.12, z - 0.14), (cx + w / 2 + 0.12, wall_y, z - 0.06), "plaster")             # sill
    if shutters:
        for sx in (-1, 1):
            x_in = cx + sx * (w / 2 + 0.08)
            box(f, (min(x_in, x_in + sx * w / 2), wall_y - 0.08, z), (max(x_in, x_in + sx * w / 2), wall_y - 0.04, z + h), "shutter")
    if awning:  # scalloped canvas awning on iron arms
        quad(f, [(cx - w / 2 - 0.15, wall_y - 0.05, z + h + 0.15), (cx + w / 2 + 0.15, wall_y - 0.05, z + h + 0.15),
                 (cx + w / 2 + 0.15, wall_y - 0.75, z + h - 0.35), (cx - w / 2 - 0.15, wall_y - 0.75, z + h - 0.35)], "canvas")
        for k in range(6):
            xx = cx - w / 2 - 0.15 + (w + 0.3) * (k + 0.5) / 6
            quad(f, [(xx - (w + 0.3) / 12, wall_y - 0.75, z + h - 0.35), (xx + (w + 0.3) / 12, wall_y - 0.75, z + h - 0.35), (xx, wall_y - 0.75, z + h - 0.55)], "canvas")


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


def stucco_house(x0, w, side=1):
    """The two-storey stucco building west of the gate, with dark shutters (left edge of the 1925 photo)."""
    f = Frame(x0, w, side)
    H = 8.4
    box(f, (0, 0, 0), (w, 10, H), "stucco")
    box(f, (-0.05, -0.15, H - 0.35), (w + 0.05, 0.05, H), "stucco")                     # cornice
    box(f, (-0.05, -0.12, 3.9), (w + 0.05, 0.05, 4.15), "stucco")                       # string course
    box(f, (0, -0.25, H), (w, 0.0, H + 0.7), "stucco")                                   # parapet
    for k in range(3):
        window(f, w * (0.18 + 0.32 * k), 5.0, w=1.0, h=1.9, shutters=True)
    box(f, (w * 0.2, -0.03, 0), (w * 0.2 + 1.3, 0.12, 2.6), "shutter")                  # door
    window(f, w * 0.65, 1.0, w=1.4, h=1.7)
    return f


def tree(x, y):
    """The compound tree behind the railing; low-poly canopy of jittered blobs."""
    cyl(WORLD, (x, y, 2.2), 0.28, 4.4, "timber", segs=10, r2=0.18)
    for k in range(7):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=random.uniform(1.3, 2.1))
        for v in bm.verts:
            v.co *= 1 + random.uniform(-0.18, 0.18)
        c = Vector((x + random.uniform(-2.6, 1.4), y + random.uniform(-2.4, 1.0), random.uniform(5.0, 7.2)))
        for v in bm.verts:
            v.co += c
        finish(bm, WORLD, "leaf", "canopy")


def louza_gate(x0, x1):
    """Louza Police Station on Nanking Road: brick gate piers with granite caps and lamps, iron railing on a
    brick plinth, gates standing open; forecourt; the arcaded three-storey block set back with its tower."""
    f = Frame(x0, x1 - x0, 1)
    w = x1 - x0
    gx0, gx1 = w * 0.3, w * 0.7
    for px in (gx0 - 0.9, gx1):
        box(f, (px, -0.1, 0), (px + 0.9, 0.8, 3.4), "brick_red")
        box(f, (px - 0.08, -0.18, 3.4), (px + 0.98, 0.88, 3.62), "granite")
        box(f, (px + 0.2, 0.1, 3.62), (px + 0.7, 0.6, 3.8), "granite")
        box(f, (px + 0.3, 0.2, 3.8), (px + 0.6, 0.5, 4.3), "glass")                     # lamp
        box(f, (px + 0.26, 0.16, 4.3), (px + 0.64, 0.54, 4.38), "iron")
        cyl(f, (px + 0.45, 0.35, 4.05), 0.08, 0.2, "bulb", segs=8)
    sign(f, "louza", gx0 - 0.45, 2.1, 0.32, y=-0.12)
    for a, b in ((0.0, gx0 - 0.9), (gx1 + 0.9, w)):                                    # railings
        box(f, (a, 0.0, 0), (b, 0.45, 0.55), "brick_red")
        box(f, (a, 0.05, 0.55), (b, 0.4, 0.62), "granite")
        n = int((b - a) / 0.14)
        for k in range(n):
            xx = a + 0.07 + k * (b - a) / n
            cyl(f, (xx, 0.22, 1.5), 0.018, 1.8, "iron", segs=5)
        box(f, (a, 0.19, 2.25), (b, 0.25, 2.3), "iron")
        box(f, (a, 0.19, 0.75), (b, 0.25, 0.8), "iron")
    for k, (hx, ang) in enumerate(((gx0, 1.25), (gx1, math.pi - 1.25))):               # open gate leaves
        L = (gx1 - gx0) / 2
        dx, dy = math.cos(ang) * L, math.sin(ang) * L
        for t in range(14):
            px, py = hx + dx * (t + 0.5) / 14, 0.3 + dy * (t + 0.5) / 14
            cyl(f, (px, py, 1.4), 0.018, 2.4, "iron", segs=5)
        cyl(f, (hx + dx / 2, 0.3 + dy / 2, 2.55), 0.03, L, "iron", segs=5, axis="X")
    box(f, (gx0, 0.0, -0.02), (gx1, 12.0, 0.1), "pave")                                 # forecourt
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


def dong_chong(x0, w):
    """同昌車行 Dong Chong Cycle & Motor Co. (604 Nanking Road), next to the station gate in both 1925
    photographs: two storeys, upper wall stucco with tall sash windows under small tiled Chinese hoods,
    raised English letters along the fascia, timber shopfront with fret valance, a hip of small tiles."""
    f = Frame(x0, w, 1)
    H0, H1 = 4.0, 7.6
    bays = 5
    bw = w / bays
    for k in range(bays):
        shop_ground(f, k * bw, (k + 1) * bw, "glass", goods=False, lantern=False)
    box(f, (0, 0.3, H0), (w, 0.55, H1), "stucco")
    box(f, (-0.05, -0.28, H0 - 0.55), (w + 0.05, 0.3, H0 + 0.35), "stucco")             # deep fascia band
    for k in range(4):
        cx = w * (0.14 + 0.24 * k)
        window(f, cx, H0 + 0.9, w=0.95, h=1.9, awning=(k in (1, 3)), wall_y=0.28)
        hood(f, cx, 0.95, H0 + 2.95, wall_y=0.28)
    roof_hipped(f, 0, w, 0.0, 10.0, H1, H1 + 2.6, overhang=0.6)
    box(f, (0, 0.55, 0), (w, 10, H1), "brick_gr")
    # raised letters along the fascia, as in the photograph
    bpy.ops.object.text_add(location=(0, 0, 0))
    t = bpy.context.object
    t.data.body = "DONG CHONG CYCLE & MOTOR Co."
    try:
        t.data.font = bpy.data.fonts.load(SERIF)
    except RuntimeError:
        pass
    t.data.size = 0.62
    t.data.extrude = 0.03
    t.data.align_x = "CENTER"
    bpy.context.view_layer.update()
    bpy.ops.object.convert(target="MESH")
    t = bpy.context.object
    me = t.data
    width = max(v.co.x for v in me.vertices) - min(v.co.x for v in me.vertices)
    s = min(1.0, (w * 0.9) / width)
    me.transform(Matrix.Diagonal((s, s, s, 1)))
    me.transform(Matrix.Rotation(math.pi / 2, 4, "X"))  # stand the text up, facing -Y
    me.transform(Matrix.Translation((w / 2, -0.3, H0 - 0.25)))
    me.transform(f.m)
    me.materials.clear()
    me.materials.append(M("iron"))  # dark letters on the pale fascia, as in the photograph
    PARTS.append((t, "iron"))
    # bicycles in the windows (it is a cycle shop)
    for k in range(bays):
        cx = (k + 0.5) * bw
        for sx in (-0.45, 0.45):
            bm = bmesh.new()
            bmesh.ops.create_circle(bm, cap_ends=False, segments=20, radius=0.34)
            for v in bm.verts:
                v.co = Vector((cx + sx + v.co.x, 0.9, 0.95 + v.co.y))
            o = finish(bm, f, "iron", "wheel", uv=False)
            o.modifiers.new("w", "WIREFRAME").thickness = 0.03
        cyl(f, (cx, 0.9, 1.35), 0.02, 0.95, "iron", segs=5, axis="X")
    sign(f, "round", bw * 1.0, H0 + 1.0, 0.65, y=-0.6, along=True)
    sign(f, "tongchang", w - 0.2, 1.0, 2.6, y=-0.1, along=True)
    return f


def background_block(x0, x1, y0, h):
    """The large block that rises behind the shops in the 1925 photo (a mass with window bays)."""
    box(WORLD, (x0, y0, 0), (x1, y0 + 12, h), "stucco")
    for lvl in range(int(h / 3.4) - 1):
        z = 3.4 * (lvl + 1) + 0.6
        for k in range(int((x1 - x0) / 2.6)):
            xx = x0 + 0.9 + k * 2.6
            box(WORLD, (xx, y0 - 0.05, z), (xx + 1.2, y0 + 0.02, z + 1.9), "glass")
        box(WORLD, (x0, y0 - 0.15, z - 0.7), (x1, y0, z - 0.55), "stucco")


# ---------------------------------------------------------------------------------------------- the street
def street():
    box(WORLD, (X0, -5.0, -0.1), (X1, 5.0, 0.0), "road")
    for s in (1, -1):
        y0, y1 = sorted((s * 5.0, s * FACADE_Y))
        box(WORLD, (X0, y0 + (0.18 if s > 0 else 0), -0.1), (X1, y1 - (0 if s > 0 else 0.18), PAVE_Z), "pave")
        ky = s * 5.0
        box(WORLD, (X0, min(ky, ky + s * 0.18) if s > 0 else ky - 0.18, -0.1), (X1, ky + 0.18 if s > 0 else ky, PAVE_Z + 0.01), "granite")
    for ty in (-1.7, 1.7):                                                               # metre-gauge tram tracks
        for r in (-0.5, 0.5):
            box(WORLD, (X0, ty + r - 0.03, -0.01), (X1, ty + r + 0.03, 0.006), "iron")
    for mx, my in ((-20, 3.2), (6, -3.0), (18, 0.4)):                                    # manhole covers
        cyl(WORLD, (mx, my, 0.0), 0.32, 0.012, "iron", segs=16)


def pole(x, y, lamp=True):
    cyl(WORLD, (x, y, 4.75), 0.13, 9.5, "pole", segs=10, r2=0.09)
    for zz, L in ((8.9, 2.2), (8.3, 1.6)):
        box(WORLD, (x - L / 2, y - 0.06, zz - 0.06), (x + L / 2, y + 0.06, zz + 0.06), "pole")
        for k in range(4):
            cyl(WORLD, (x - L / 2 + 0.15 + k * (L - 0.3) / 3, y, zz + 0.13), 0.04, 0.12, "porcelain", segs=8)
    if lamp:  # gooseneck bracket lamp with a conical shade, reaching over the road
        s = -1 if y > 0 else 1
        box(WORLD, (x - 0.03, y, 6.2), (x + 0.03, y + s * 1.4, 6.26), "iron")
        cyl(WORLD, (x, y + s * 1.45, 6.0), 0.04, 0.4, "iron", segs=6)
        cyl(WORLD, (x, y + s * 1.45, 5.72), 0.32, 0.26, "iron", segs=14, r2=0.06)
        cyl(WORLD, (x, y + s * 1.45, 5.62), 0.09, 0.12, "bulb", segs=10)
    return Vector((x, y, 8.95))


def wire(a, b, sag=0.35, r=0.007):
    """A sagging wire (catenary-ish) as a thin tube."""
    curve = bpy.data.curves.new("wire", "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = r
    curve.bevel_resolution = 1
    sp = curve.splines.new("POLY")
    n = 12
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


def overhead():
    tops_n, tops_s = [], []
    for x in (-29.0, -16.0, -2.5, 11.0, 24.5):
        tops_n.append(pole(x, 5.45))
        tops_s.append(pole(x + 6.5, -5.45, lamp=(x > -20)))
    for tops in (tops_n, tops_s):
        for a, b in zip(tops, tops[1:]):
            for k in range(4):
                off = Vector((-0.9 + k * 0.6, 0, 0.13))
                wire(a + off, b + off, sag=0.45 + 0.05 * k)
    for a, b in zip(tops_n, tops_s):  # tram span wires across the street, and a contact wire over each track
        wire(Vector((a.x, a.y, 6.6)), Vector((b.x, b.y, 6.6)), sag=0.25, r=0.01)
    for ty in (-1.7, 1.7):
        wire(Vector((X0, ty, 5.8)), Vector((X1, ty, 5.8)), sag=0.05, r=0.008)
    for x in range(-28, 28, 5):  # criss-cross service wires to the buildings (the photos are full of them)
        wire(Vector((x, 5.45, 8.4)), Vector((x + random.uniform(1, 3), FACADE_Y + 0.2, random.uniform(5.5, 7.2))), sag=0.2, r=0.006)


# ------------------------------------------------------------------------------------------------- compose
def build():
    street()
    overhead()
    # north side, west -> east, as in the 1925 photographs
    stucco_house(X0, 9.0)
    tree(X0 + 11.5, FACADE_Y + 3.0)
    louza_gate(X0 + 9.0, X0 + 20.0)
    dong_chong(X0 + 20.0, 16.0)
    background_block(X0 + 20.0, X0 + 52.0, FACADE_Y + 14.0, 22.0)
    x = X0 + 36.0
    for k, (v, sg, bn) in enumerate((("A", ("silk",), "sale1"), ("B", ("tea",), None), ("C", ("pharm",), "sale2"), ("A", ("hats", "clock"), None),
                                     ("B", (), "sale3"), ("C", ("silk",), None))):
        if x >= X1 - 0.5:
            break
        w = min(4.0, X1 - x)
        shophouse(x, w, 1, v, sg, bn)
        x += w
    # south side: the same kit, turned to face north
    x, kinds = X0, ["B", "A", "C", "A", "B", "C", "A", "B", "C", "A", "B", "A", "C", "B", "A"]
    boards = ["clock", "silk", "pharm", "tea", "hats", None, "silk", "tea", None, "pharm", "clock", None, "silk", "hats", "tea"]
    banners = ["sale2", None, None, "sale1", None, "sale3", None, None, "sale2", None, "sale1", None, None, "sale3", None]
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
            poly.use_smooth = key in ("leaf", "lantern", "pole")
        merged.append(j)
    return merged


def grime(objs):
    """Weathering in vertex colour: splash and dirt near the pavement, soot under eaves and at roof
    edges, and a per-face jitter so no two wall panels read the same. Multiplies the base texture."""
    rnd = random.Random(30)
    for o in objs:
        me = o.data
        if "Grime" in me.color_attributes:
            continue
        ca = me.color_attributes.new("Grime", "BYTE_COLOR", "CORNER")
        for poly in me.polygons:
            j = 0.9 + 0.12 * rnd.random()
            for li in poly.loop_indices:
                z = me.vertices[me.loops[li].vertex_index].co.z
                splash = 0.7 + 0.3 * min(1.0, max(0.0, (z - PAVE_Z) / 1.1))
                soot = 1.0 - 0.18 * min(1.0, max(0.0, (z - 6.0) / 2.0)) if poly.normal.z < 0.5 else 1.0
                v = max(0.0, min(1.0, splash * soot * j))
                ca.data[li].color = (v, v * 0.985, v * 0.96, 1.0)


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


def main():
    build()
    objs = join_by_material()
    grime(objs)
    print(f"LOUZA objects={len(objs)} tris={tris(objs)}")
    cam = stage()
    # the 1925 photo-match angle: from the road, looking north-east at the gate and the Dong Chong corner
    shot(cam, (X0 + 4.0, -2.5, 1.65), (X0 + 22.0, FACADE_Y, 4.2), 28, "photo-match.png")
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
