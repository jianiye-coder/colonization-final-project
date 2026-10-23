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


def mat(name, color, rough=0.6, metal=0.0, tex=None, emit=None):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(color)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if tex:
        t = m.node_tree.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(os.path.join(TEX, tex), check_existing=True)
        m.node_tree.links.new(t.outputs["Color"], b.inputs["Base Color"])
    if emit:
        b.inputs["Emission Color"].default_value = lin(emit)
        b.inputs["Emission Strength"].default_value = 1.5
    MATS[name] = m
    return m


M = {
    "green": lambda: mat("TramGreen", "#2f4a3a", 0.45),
    "cream": lambda: mat("TramCream", "#e2d9c0", 0.5),
    "dark": lambda: mat("TramDark", "#1d1b19", 0.5, 0.5),
    "glass": lambda: mat("TramGlass", "#262c2e", 0.1, 0.2),
    "roof": lambda: mat("TramRoof", "#5a5650", 0.85),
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


SAL = 3.0          # saloon half-length
END = 4.15         # over the dashes (TRAM.half)
HW = 1.05          # half-width
FLOOR, WAIST, EAVE, ROOF = 0.85, 1.75, 2.75, 3.05


def build():
    # truck: frame, four wheels, axle boxes, life-guard trays
    box((-2.0, -0.85, 0.42), (2.0, 0.85, 0.62), "dark")
    for x in (-1.25, 1.25):
        for y in (-0.62, 0.62):
            cyl((x, y, 0.38), 0.38, 0.1, "dark", segs=16, axis="Y")
            cyl((x, y * 1.12, 0.38), 0.12, 0.12, "dark", segs=8, axis="Y")
        box((x - 0.35, -0.75, 0.3), (x + 0.35, -0.68, 0.5), "dark")
        box((x - 0.35, 0.68, 0.3), (x + 0.35, 0.75, 0.5), "dark")
    for s in (-1, 1):
        box((s * END - 0.25 if s > 0 else -END, -0.75, 0.18), (END if s > 0 else -END + 0.25, 0.75, 0.24), "dark")   # life guard
        for y in (-0.6, 0.6):                                                             # its hangers to the underframe
            box((s * (END - 0.15) - 0.03, y - 0.03, 0.22), (s * (END - 0.15) + 0.03, y + 0.03, 0.64), "dark")
    # body: underframe, green lower panels, cream window band, saloon roof
    box((-END + 0.1, -HW, 0.62), (END - 0.1, HW, FLOOR), "dark")
    box((-SAL, -HW, FLOOR), (SAL, HW, WAIST), "green")
    box((-SAL, -HW - 0.02, WAIST - 0.05), (SAL, HW + 0.02, WAIST + 0.05), "cream")     # waist rail
    box((-SAL, -HW, EAVE - 0.12), (SAL, HW, EAVE), "cream")                              # cant rail
    n = 6
    pitch = (2 * SAL) / n
    for k in range(n + 1):                                                                # window posts
        x = -SAL + k * pitch
        box((x - 0.07, -HW, WAIST), (x + 0.07, HW, EAVE - 0.12), "cream")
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
    for y in (-0.7, 0.7):                                                                 # longitudinal benches
        box((-SAL + 0.2, y - 0.22, FLOOR), (SAL - 0.2, y + 0.22, FLOOR + 0.45), "dark")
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
        cyl((s * (END + 0.04), 0.0, 1.35), 0.09, 0.02, "glass", segs=12, axis="X")
        for y in (-HW + 0.12, HW - 0.12):
            rod((s * (END - 0.35), y, WAIST + 0.1), (s * (END - 0.35), y, EAVE), 0.025, "dark")
        rod((s * (END - 0.1), -0.4, WAIST + 0.1), (s * (END - 0.1), 0.4, WAIST + 0.1), 0.02, "dark")
        for y in (-1, 1):                                                                 # step, hung off the platform
            box((min(s * SAL, s * (END - 0.4)), y * HW - 0.14 if y < 0 else HW - 0.05, 0.45), (max(s * SAL, s * (END - 0.4)), HW + 0.05 if y > 0 else -HW + 0.05, 0.5), "dark")
            for xx in (s * (SAL + 0.08), s * (END - 0.48)):
                box((xx - 0.03, y * (HW + 0.05) - 0.03, 0.47), (xx + 0.03, y * (HW + 0.05) + 0.03, 0.66), "dark")
        box((s * (END - 0.6) - 0.3, -0.4, ROOF - 0.08), (s * (END - 0.6) + 0.3, 0.4, ROOF + 0.25), "dark")             # destination box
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
