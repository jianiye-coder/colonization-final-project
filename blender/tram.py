"""Shanghai Electric Construction Co. tram, c.1925: a Brush-built four-wheel single-deck motor car (design v2 §6).

Run:
  python3 blender/tram_textures.py
  /opt/homebrew/bin/blender --background --factory-startup --python blender/tram.py -- public/models docs/screens/v2/louza-v2/blender
  sh scripts/compress-models.sh

From docs/research/architecture-1925.md §6 and refs/tram-1920s-postcard.jpg: a closed saloon with six
windows a side, open end platforms behind curved dash panels with a headlamp, a clerestory roof with small
lights, a trolley pole trailing up to the contact wire (5.8 m), roof advertising boards, and a four-wheel
truck. About 8.3 m over the dashes, 2.1 m wide, 3.2 m to the roof (to match TRAM in src/lib/nav.ts).
Livery dark green and cream is [uncertain] (the research's best guess); the board wording is reconstruction.
Refined 4 Dec 2026: glazing you can see through (alpha 0.32) into a hollow saloon (teak benches with backs,
strap rails and straps, ceiling lamps); gold lining-out on three panels a side, the initials S.E.C.C. and
fleet number 137 (decals from the third quarter of tram_boards, which also carries route "1" for the
destination box); glowing headlamps in brass bezels, a slatted lifeguard gate under each dash; steel tyres,
leaf springs, brake shoes and axle-box covers on the truck; a lighter canvas roof and a sprung trolley base.

Coordinates: Blender X = along the car (+X = the front, the way it runs: east), Y = across, Z up; rail top
at z = 0. The glTF comes out with three.js x = along the car, so the game can place it on the track as is.
"""
import bpy
import bmesh
import math
import os
import sys
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[0] if argv else "public/models")
PREV = os.path.abspath(argv[1] if len(argv) > 1 else "docs/screens/v2/louza-v2/blender")
TEX = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets-src", "street")
os.makedirs(OUT, exist_ok=True)
os.makedirs(PREV, exist_ok=True)

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
COLL = bpy.context.scene.collection


def lin(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (1.0,)


MATS = {}


def mat(name, color, rough=0.6, metal=0.0, tex=None, emit=None, alpha=1.0):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(color)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if alpha < 1.0:  # glTF alphaMode BLEND: the saloon is seen through its windows
        b.inputs["Alpha"].default_value = alpha
        if hasattr(m, "surface_render_method"):
            m.surface_render_method = "BLENDED"
        else:
            m.blend_method = "BLEND"
    if tex:
        t = m.node_tree.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(os.path.join(TEX, tex), check_existing=True)
        m.node_tree.links.new(t.outputs["Color"], b.inputs["Base Color"])
    if emit:
        b.inputs["Emission Color"].default_value = lin(emit)
        b.inputs["Emission Strength"].default_value = 0.8
    MATS[name] = m
    return m


M = {
    "green": lambda: mat("TramGreen", "#2f4a3a", 0.45),
    "cream": lambda: mat("TramCream", "#e2d9c0", 0.5),
    "dark": lambda: mat("TramDark", "#1d1b19", 0.5, 0.5),
    "glass": lambda: mat("TramGlass", "#3a4442", 0.05, 0.0, alpha=0.32),
    "roof": lambda: mat("TramRoof", "#9c9586", 0.85),             # painted canvas, light in the photographs
    "wood": lambda: mat("TramWood", "#6a4a2e", 0.55),             # saloon interior: varnished teak, benches
    "lining": lambda: mat("TramLining", "#c4a45c", 0.35, 0.6),    # gold lining-out on the panels, brass rails
    "steel": lambda: mat("TramSteel", "#6e6a64", 0.35, 0.85),     # tyres, springs, the trolley base
    "lamp": lambda: mat("TramLamp", "#f4e6c0", 0.2, emit="#ffe9b8"),
    "boards": lambda: mat("TramBoards", "#ffffff", 0.7, tex="tram_boards_zh.png"),
}
PARTS = []


def finish(bm, key, name):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    COLL.objects.link(o)
    me.materials.append(M[key]())
    PARTS.append((o, key))
    return o


def box(a, b, key, name="box"):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector(tuple(a[i] + (v.co[i] + 0.5) * (b[i] - a[i]) for i in range(3)))
    return finish(bm, key, name)


def cyl(c, r, h, key, segs=12, axis="Z", r2=None, name="cyl"):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r if r2 is None else r2, depth=h)
    rot = {"Z": Matrix.Identity(3), "X": Matrix.Rotation(math.pi / 2, 3, "Y"), "Y": Matrix.Rotation(math.pi / 2, 3, "X")}[axis]
    for v in bm.verts:
        v.co = rot @ v.co + Vector(c)
    return finish(bm, key, name)


def rod(p0, p1, r, key, segs=6):
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r, depth=d.length)
    q = d.to_track_quat("Z", "Y").to_matrix()
    for v in bm.verts:
        v.co = q @ (v.co + Vector((0, 0, d.length / 2))) + p0
    return finish(bm, key, "rod")


def board(x0, x1, y, z0, z1, v0, v1, flip=False):
    """A flat textured board facing -Y (flip: facing +Y), reading left to right from outside; v0..v1 picks
    the strip in tram_boards (top half = roof advertisement, bottom quarter = route board)."""
    bm = bmesh.new()
    pts = [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
    if flip:
        pts = [(x1, y, z0), (x0, y, z0), (x0, y, z1), (x1, y, z1)]
    vs = [bm.verts.new(Vector(p)) for p in pts]
    f = bm.faces.new(vs)
    lay = bm.loops.layers.uv.new("UV")
    for loop, uv in zip(f.loops, ((0, v0), (1, v0), (1, v1), (0, v1))):
        loop[lay].uv = uv
    return finish(bm, "boards", "board")


def decal(c, right, up, w, h, u0, u1, v0, v1):
    """A textured quad centred on c, `right` and `up` unit vectors in its plane (it faces right x up),
    showing the region u0..u1, v0..v1 of tram_boards (numbers, initials, route)."""
    c, right, up = Vector(c), Vector(right).normalized(), Vector(up).normalized()
    bm = bmesh.new()
    pts = [c - right * w / 2 - up * h / 2, c + right * w / 2 - up * h / 2, c + right * w / 2 + up * h / 2, c - right * w / 2 + up * h / 2]
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    lay = bm.loops.layers.uv.new("UV")
    for loop, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
        loop[lay].uv = uv
    return finish(bm, "boards", "decal")


def outline(x0, x1, z0, z1, y, w=0.016, key="lining"):
    """A rectangle of lining on a panel face at y (slightly proud of it)."""
    t = 0.004 if y > 0 else -0.004
    ya, yb = sorted((y, y + t))
    box((x0, ya, z0), (x1, yb, z0 + w), key)
    box((x0, ya, z1 - w), (x1, yb, z1), key)
    box((x0, ya, z0), (x0 + w, yb, z1), key)
    box((x1 - w, ya, z0), (x1, yb, z1), key)


SAL = 3.0          # saloon half-length
END = 4.15         # over the dashes (TRAM.half)
HW = 1.05          # half-width
FLOOR, WAIST, EAVE, ROOF = 0.85, 1.75, 2.75, 3.05


def build():
    # truck: frame, four wheels, axle boxes, life-guard trays
    box((-2.0, -0.85, 0.42), (2.0, 0.85, 0.62), "dark")
    for x in (-1.25, 1.25):
        for y in (-0.62, 0.62):
            cyl((x, y, 0.38), 0.38, 0.1, "dark", segs=20, axis="Y")
            cyl((x, y * 1.02, 0.38), 0.385, 0.05, "steel", segs=24, axis="Y")              # the tyre, worn bright
            cyl((x, y * 1.12, 0.38), 0.12, 0.12, "dark", segs=8, axis="Y")
            cyl((x, y * 1.19, 0.38), 0.06, 0.03, "steel", segs=8, axis="Y")               # axle-box cover
            for k, (hw, dz) in enumerate(((0.42, 0.0), (0.36, 0.022), (0.29, 0.044), (0.21, 0.066))):  # leaf spring
                box((x - hw, y * 1.12 - 0.04, 0.53 - dz), (x + hw, y * 1.12 + 0.04, 0.545 - dz), "steel")
            for sx in (-1, 1):                                                            # brake shoes on their hangers
                box((x + sx * 0.4 - 0.03, y - 0.05, 0.25), (x + sx * 0.4 + 0.03, y + 0.05, 0.5), "dark")
        box((x - 0.35, -0.75, 0.3), (x + 0.35, -0.68, 0.5), "dark")
        box((x - 0.35, 0.68, 0.3), (x + 0.35, 0.75, 0.5), "dark")
    for s in (-1, 1):
        box((s * END - 0.25 if s > 0 else -END, -0.75, 0.18), (END if s > 0 else -END + 0.25, 0.75, 0.24), "dark")   # life guard
        for y in (-0.6, 0.6):                                                             # its hangers to the underframe
            box((s * (END - 0.15) - 0.03, y - 0.03, 0.22), (s * (END - 0.15) + 0.03, y + 0.03, 0.64), "dark")
    # body: underframe, green lower panels, cream window band, saloon roof
    box((-END + 0.1, -HW, 0.62), (END - 0.1, HW, FLOOR), "dark")
    for sy in (-1, 1):  # the lower side panels, hollow behind them so the saloon can be seen into
        box((-SAL, sy * HW - 0.025, FLOOR), (SAL, sy * HW + 0.025, WAIST), "green")
        box((-SAL, sy * (HW - 0.045) - 0.01, FLOOR), (SAL, sy * (HW - 0.045) + 0.01, WAIST), "wood")
        box((-SAL, sy * HW - 0.035, FLOOR - 0.02), (SAL, sy * HW + 0.035, FLOOR + 0.07), "dark")   # rocker moulding
        yf = sy * (HW + 0.026)
        for k in range(3):  # three lined-out panels a side, the middle one carrying the initials and number
            x0, x1 = -SAL + 0.1 + k * (2 * SAL - 0.2) / 3, -SAL + 0.1 + (k + 1) * (2 * SAL - 0.2) / 3
            outline(x0 + 0.06, x1 - 0.06, FLOOR + 0.16, WAIST - 0.12, yf)
        r = Vector((1, 0, 0)) if sy < 0 else Vector((-1, 0, 0))
        decal((0.0, sy * (HW + 0.031), (FLOOR + WAIST) / 2 + 0.03), r, (0, 0, 1), 1.2, 0.3, 0.25, 0.75, 0.25, 0.5)
        decal((-1.7 if sy < 0 else 1.7, sy * (HW + 0.031), (FLOOR + WAIST) / 2 + 0.03), r, (0, 0, 1), 0.5, 0.25, 0.0, 0.25, 0.25, 0.5)
    for sy in (-1, 1):
        box((-SAL, sy * HW - 0.045, WAIST - 0.05), (SAL, sy * HW + 0.045, WAIST + 0.05), "cream")   # waist rail
        box((-SAL, sy * HW - 0.04, EAVE - 0.12), (SAL, sy * HW + 0.04, EAVE), "cream")            # cant rail
    n = 6
    pitch = (2 * SAL) / n
    for k in range(n + 1):                                                                # window posts
        x = -SAL + k * pitch
        for sy in (-1, 1):
            box((x - 0.07, sy * HW - 0.04, WAIST), (x + 0.07, sy * HW + 0.04, EAVE - 0.12), "cream")
    for k in range(n):
        x0, x1 = -SAL + k * pitch + 0.07, -SAL + (k + 1) * pitch - 0.07
        for y in (-HW + 0.04, HW - 0.04):
            box((x0, y - 0.02, WAIST + 0.08), (x1, y + 0.02, EAVE - 0.16), "glass")
            box((x0, y - 0.035 if y < 0 else y + 0.015, WAIST + 0.48), (x1, y - 0.015 if y < 0 else y + 0.035, WAIST + 0.52), "cream")
    for x in (-SAL, SAL):                                                                 # bulkheads with a door light
        box((x - 0.05, -HW, FLOOR), (x + 0.05, -0.35, EAVE), "cream")
        box((x - 0.05, 0.35, FLOOR), (x + 0.05, HW, EAVE), "cream")
        box((x - 0.03, -0.35, 1.0), (x + 0.03, 0.35, EAVE - 0.2), "glass")
    for y, fl in ((-HW - 0.03, False), (HW + 0.03, True)):                                # route boards over the windows
        board(-1.2, 1.2, y, EAVE - 0.11, EAVE + 0.06, 0.0, 0.25, flip=fl)
    box((-SAL + 0.05, -HW + 0.06, FLOOR), (SAL - 0.05, HW - 0.06, FLOOR + 0.02), "dark")   # floor
    box((-SAL + 0.05, -HW + 0.06, EAVE - 0.1), (SAL - 0.05, HW - 0.06, EAVE - 0.08), "cream")  # ceiling
    for sy in (-1, 1):                                                                    # longitudinal benches, backs to the windows
        box((-SAL + 0.2, sy * 0.72 - 0.2, FLOOR), (SAL - 0.2, sy * 0.72 + 0.2, FLOOR + 0.45), "wood")
        box((-SAL + 0.2, sy * 0.95 - 0.04, FLOOR + 0.45), (SAL - 0.2, sy * 0.95 + 0.04, WAIST + 0.18), "wood")
        rod((-SAL + 0.15, sy * 0.45, EAVE - 0.2), (SAL - 0.15, sy * 0.45, EAVE - 0.2), 0.012, "lining")   # strap rail
        for k in range(9):
            x = -SAL + 0.5 + k * (2 * SAL - 1.0) / 8
            rod((x, sy * 0.45, EAVE - 0.2), (x, sy * 0.45, EAVE - 0.42), 0.008, "dark")                    # strap
            box((x - 0.035, sy * 0.45 - 0.01, EAVE - 0.47), (x + 0.035, sy * 0.45 + 0.01, EAVE - 0.42), "dark")
    for x in (-1.8, 0.0, 1.8):                                                            # ceiling lamps
        cyl((x, 0.0, EAVE - 0.14), 0.07, 0.06, "lamp", segs=10)
    # platforms: floor, curved dash (five facets), headlamp, corner stanchions, step
    for s in (-1, 1):
        box((min(s * SAL, s * (END - 0.05)), -HW + 0.05, 0.62), (max(s * SAL, s * (END - 0.05)), HW - 0.05, FLOOR), "dark")
        segs = 6
        for k in range(segs):
            a0, a1 = -math.pi / 2 + k * math.pi / segs, -math.pi / 2 + (k + 1) * math.pi / segs
            p0 = Vector((s * (SAL + 0.55 + 0.6 * math.cos(a0)), HW * math.sin(a0), 0))
            p1 = Vector((s * (SAL + 0.55 + 0.6 * math.cos(a1)), HW * math.sin(a1), 0))
            bm = bmesh.new()
            vs = [bm.verts.new(p0 + Vector((0, 0, FLOOR))), bm.verts.new(p1 + Vector((0, 0, FLOOR))), bm.verts.new(p1 + Vector((0, 0, WAIST + 0.1))), bm.verts.new(p0 + Vector((0, 0, WAIST + 0.1)))]
            f = bm.faces.new(vs if s > 0 else vs[::-1])
            bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.04)
            finish(bm, "green", "dash")
            box((min(p0.x, p1.x) - 0.02, min(p0.y, p1.y) - 0.02, WAIST + 0.08), (max(p0.x, p1.x) + 0.02, max(p0.y, p1.y) + 0.02, WAIST + 0.14), "cream")
        cyl((s * (END - 0.02), 0.0, 1.35), 0.13, 0.12, "dark", segs=12, axis="X")          # headlamp
        cyl((s * (END + 0.04), 0.0, 1.35), 0.09, 0.02, "lamp", segs=12, axis="X")
        cyl((s * (END + 0.01), 0.0, 1.35), 0.135, 0.03, "lining", segs=14, axis="X")      # brass bezel
        decal((s * (END + 0.012), 0.0, 1.05), (0, s, 0), (0, 0, 1), 0.44, 0.22, 0.0, 0.25, 0.25, 0.5)  # fleet number
        for k in range(6):                                                                # lifeguard gate under the dash
            y = -0.55 + k * 0.22
            box((s * (END - 0.1) - 0.015, y - 0.015, 0.24), (s * (END - 0.1) + 0.015, y + 0.015, 0.6), "dark")
        for y in (-HW + 0.12, HW - 0.12):
            rod((s * (END - 0.35), y, WAIST + 0.1), (s * (END - 0.35), y, EAVE), 0.025, "dark")
        rod((s * (END - 0.1), -0.4, WAIST + 0.1), (s * (END - 0.1), 0.4, WAIST + 0.1), 0.02, "dark")
        for y in (-1, 1):                                                                 # step, hung off the platform
            box((min(s * SAL, s * (END - 0.4)), y * HW - 0.14 if y < 0 else HW - 0.05, 0.45), (max(s * SAL, s * (END - 0.4)), HW + 0.05 if y > 0 else -HW + 0.05, 0.5), "dark")
            for xx in (s * (SAL + 0.08), s * (END - 0.48)):
                box((xx - 0.03, y * (HW + 0.05) - 0.03, 0.47), (xx + 0.03, y * (HW + 0.05) + 0.03, 0.66), "dark")
        box((s * (END - 0.6) - 0.3, -0.4, ROOF - 0.08), (s * (END - 0.6) + 0.3, 0.4, ROOF + 0.25), "dark")             # destination box
        decal((s * (END - 0.6 + 0.305), 0.0, ROOF + 0.085), (0, s, 0), (0, 0, 1), 0.5, 0.26, 0.75, 1.0, 0.25, 0.5)  # route 1
    # roof: faceted arch over saloon and platforms, a clerestory with small lights, roof ad boards
    prof = [(-HW - 0.06, EAVE), (-0.75, EAVE + 0.2), (-0.35, EAVE + 0.28), (0.35, EAVE + 0.28), (0.75, EAVE + 0.2), (HW + 0.06, EAVE)]
    bm = bmesh.new()
    rings = [[bm.verts.new(Vector((x, y, z))) for y, z in prof] for x in (-END + 0.05, END - 0.05)]
    for k in range(len(prof) - 1):
        bm.faces.new((rings[0][k], rings[0][k + 1], rings[1][k + 1], rings[1][k]))
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.05)
    finish(bm, "roof", "roof")
    box((-2.6, -0.45, EAVE + 0.26), (2.6, 0.45, ROOF + 0.18), "cream")                   # clerestory
    box((-2.7, -0.55, ROOF + 0.18), (2.7, 0.55, ROOF + 0.24), "roof")
    for k in range(8):
        x = -2.3 + k * 0.66
        for y in (-0.455, 0.455):
            box((x - 0.2, y - 0.01, EAVE + 0.33), (x + 0.2, y + 0.01, ROOF + 0.12), "glass")
    for y, fl in ((-0.62, False), (0.62, True)):                                          # roof advertising boards
        box((-2.4, y - 0.02 if y < 0 else y, ROOF - 0.02), (2.4, y if y < 0 else y + 0.02, ROOF + 0.42), "dark")
        board(-2.35, 2.35, y - 0.025 if y < 0 else y + 0.025, ROOF + 0.0, ROOF + 0.4, 0.5, 1.0, flip=fl)
    # trolley pole: sprung base on the roof, trailing back up to the contact wire at 5.8 m
    box((-1.7, -0.25, ROOF + 0.24), (-1.1, 0.25, ROOF + 0.4), "dark")
    cyl((-1.4, 0.0, ROOF + 0.46), 0.11, 0.12, "steel", segs=14)                         # the sprung swivel
    for y in (-0.16, 0.16):
        rod((-1.62, y, ROOF + 0.42), (-1.18, y, ROOF + 0.42), 0.035, "steel", segs=8)    # the base springs
    head = Vector((-4.9, 0.0, 5.66))   # trolley wheel top at 5.78, just under the 5.8 m contact wire
    rod((-1.4, 0.0, ROOF + 0.4), head, 0.03, "dark", segs=6)
    cyl((head.x - 0.05, 0.0, head.z + 0.06), 0.06, 0.04, "dark", segs=10, axis="Y")       # trolley wheel
    rod((head.x + 0.15, 0.0, head.z - 0.05), (-END + 0.1, 0.0, WAIST + 0.1), 0.006, "dark", segs=4)  # retriever rope


def join():
    groups = {}
    for o, key in PARTS:
        groups.setdefault(key, []).append(o)
    merged = []
    for key, objs in groups.items():
        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        if len(objs) > 1:
            bpy.ops.object.join()
        j = bpy.context.view_layer.objects.active
        j.name = j.data.name = f"Tram_{key}"
        merged.append(j)
    return merged


def main():
    build()
    objs = join()
    tris = 0
    for o in objs:
        o.data.calc_loop_triangles()
        tris += len(o.data.loop_triangles)
    print(f"TRAM objects={len(objs)} tris={tris}")
    scn = bpy.context.scene
    scn.render.engine = "BLENDER_EEVEE"
    scn.render.resolution_x, scn.render.resolution_y = 1400, 800
    scn.view_settings.view_transform = "AgX"
    w = bpy.data.worlds.new("W")
    scn.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.82, 0.78, 0.7, 1)
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.0
    sun.rotation_euler = (math.radians(50), 0, math.radians(140))
    COLL.objects.link(sun)
    bpy.ops.mesh.primitive_plane_add(size=30)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    COLL.objects.link(cam)
    scn.camera = cam
    for name, eye in (("tram-34.png", (7.5, -7.0, 2.2)), ("tram-side.png", (0.0, -10.0, 2.0))):
        cam.location = Vector(eye)
        cam.rotation_euler = (Vector((0, 0, 2.0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = 35
        scn.render.filepath = os.path.join(PREV, name)
        bpy.ops.render.render(write_still=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    path = os.path.join(OUT, "tram.glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True, export_image_format="WEBP", export_yup=True)
    print(f"EXPORTED {path} {os.path.getsize(path) // 1024} kB")


main()
