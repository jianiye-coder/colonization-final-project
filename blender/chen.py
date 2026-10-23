"""Chen Liang (陈良), 19, student at Shanghai University. A composite character, not a real person.
Design v2 / review M1: the face gate. Builds a glTF-safe MPFB2 human, head and bust first:

  identity      MPFB macros (East Asian, 19, slight) + a handful of face targets so he isn't the
                stock MakeHuman face (a big "doll" cue)
  eyes          high-poly eyes on two new bones (eye_L / eye_R) so the site can aim the gaze
  morphs        MakeHuman CC0 expression units as morph targets: blink L/R, jaw/mouth open, smile,
                brows up / down, mouth down. Brows and lashes get matching morphs (refit per unit),
                so the lashes close with the lids.
  clothes       a black 学生装 stand-collar tunic cut from the body (it hides the head/body skin
                seam), brass buttons, and a peaked student cap over short side-parted black hair
  materials     Skin, Eyes (cornea alpha), Brows, Lashes, Hair (alpha-tested), Cloth, Brass

Run:
  /opt/homebrew/bin/blender --background --factory-startup --python blender/chen.py -- public/models docs/screens/v2
CC0 inputs in assets-src/mh (makehuman_system_assets_cc0.zip); MPFB output is CC0.
"""
import addon_utils
import bmesh
import bpy
import math
import os
import sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[0] if argv else "public/models")
PREV = os.path.abspath(argv[1] if len(argv) > 1 else "docs/screens/v2")
HERE = os.path.dirname(os.path.abspath(__file__))
MH = os.path.join(os.path.dirname(HERE), "assets-src", "mh")
PROC = os.path.join(os.path.dirname(HERE), "assets-src", "mh_proc")
os.makedirs(OUT, exist_ok=True)
os.makedirs(PREV, exist_ok=True)

addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService as HS  # noqa: E402
from bl_ext.user_default.mpfb.services.targetservice import TargetService as TS  # noqa: E402
from bl_ext.user_default.mpfb.services.clothesservice import ClothesService as CS  # noqa: E402
from bl_ext.user_default.mpfb.entities.clothes.mhclo import Mhclo  # noqa: E402

TROOT = os.path.join(os.path.dirname(os.path.dirname(sys.modules[HS.__module__].__file__)), "data", "targets")

IDENTITY = [  # subtle: a lean, angular 19-year-old face
    ("head/head-oval", 0.35), ("head/head-fat-decr", 0.35), ("cheek/l-cheek-bones-incr", 0.3), ("cheek/r-cheek-bones-incr", 0.3),
    ("cheek/l-cheek-volume-decr", 0.25), ("cheek/r-cheek-volume-decr", 0.25), ("chin/chin-prominent-incr", 0.2),
    ("chin/chin-width-decr", 0.15), ("mouth/mouth-scale-horiz-decr", 0.12), ("mouth/mouth-lowerlip-volume-incr", 0.15),
    ("nose/nose-point-width-decr", 0.2), ("nose/nose-hump-incr", 0.1), ("forehead/forehead-scale-vert-incr", 0.15),
    ("neck/neck-scale-horiz-decr", 0.1),
]
UNITS = {  # morph name -> expression unit (asian set)
    "blink_L": "eye-left-closure", "blink_R": "eye-right-closure", "jaw": "mouth-open", "smile": "mouth-corner-puller",
    "brows_up": ("eyebrows-left-inner-up", "eyebrows-right-inner-up"), "brows_down": ("eyebrows-left-down", "eyebrows-right-down"),
    "mouth_down": "mouth-depression",
}
COL = {"cloth": "#2c2c31", "brass": "#a8884e", "cap": "#202024"}


def srgb_lin(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (1.0,)


def image(path, color=True):
    im = bpy.data.images.load(path, check_existing=True)
    if not color:
        im.colorspace_settings.name = "Non-Color"
    return im


def pbr(name, tex=None, color="#cccccc", rough=0.6, alpha=None, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if tex:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = image(tex)
        nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
        if alpha == "clip":
            gt = nt.nodes.new("ShaderNodeMath")
            gt.operation = "GREATER_THAN"
            gt.inputs[1].default_value = 0.35
            nt.links.new(t.outputs["Alpha"], gt.inputs[0])
            nt.links.new(gt.outputs[0], b.inputs["Alpha"])
            m.surface_render_method = "DITHERED"
        elif alpha:
            nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
            m.surface_render_method = "BLENDED"
    else:
        b.inputs["Base Color"].default_value = srgb_lin(color)
    return m


def assign(o, m):
    o.data.materials.clear()
    o.data.materials.append(m)


def activate(o):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o


def group_center(o, name):
    gi = o.vertex_groups[name].index
    pts = [o.matrix_world @ v.co for v in o.data.vertices if any(g.group == gi and g.weight > 0.5 for g in v.groups)]
    return sum(pts, Vector()) / len(pts)


def delete_verts(o, keep):
    """keep(mesh_vertex) -> bool, evaluated on the mesh data (vertex groups live there, not in bmesh)."""
    kept = {v.index for v in o.data.vertices if keep(v)}
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index not in kept], context="VERTS")
    bm.to_mesh(o.data)
    bm.free()


def dominant_groups(o, bones):
    """Name of the bone with the highest skin weight per vertex (ignores MPFB's Left/Right/Mid/helper groups)."""
    names = {g.index: g.name for g in o.vertex_groups}
    out = []
    for v in o.data.vertices:
        best = max((g for g in v.groups if names[g.group] in bones), key=lambda g: g.weight, default=None)
        out.append(names[best.group] if best else None)
    return out


# ---------------------------------------------------------------------------
def build_human():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    d = TS.get_default_macro_info_dict()
    d.update(gender=1.0, age=0.44, muscle=0.5, weight=0.42, proportions=0.6, height=0.62)
    d["race"] = {"asian": 1.0, "caucasian": 0.0, "african": 0.0}
    human = HS.create_human(macro_detail_dict=d, feet_on_ground=True, scale=0.1)
    for rel, w in IDENTITY:
        TS.load_target(human, os.path.join(TROOT, rel + ".target.gz"), weight=w)
    TS.bake_targets(human)
    if human.data.shape_keys:
        activate(human)
        bpy.ops.object.shape_key_remove(all=True, apply_mix=True)
    rig = HS.add_builtin_rig(human, "game_engine")
    eyeL, eyeR = group_center(human, "joint-l-eye"), group_center(human, "joint-r-eye")
    eyes = HS.add_mhclo_asset(os.path.join(MH, "eyes/high-poly/high-poly.mhclo"), human, asset_type="Eyes", subdiv_levels=0, material_type="NONE")
    brows = HS.add_mhclo_asset(os.path.join(MH, "eyebrows/eyebrow001/eyebrow001.mhclo"), human, asset_type="Eyebrows", subdiv_levels=0, material_type="NONE")
    lashes = HS.add_mhclo_asset(os.path.join(MH, "eyelashes/eyelashes02/eyelashes02.mhclo"), human, asset_type="Eyelashes", subdiv_levels=0, material_type="NONE")
    hair = HS.add_mhclo_asset(os.path.join(MH, "hair/short04/short04.mhclo"), human, asset_type="Hair", subdiv_levels=0, material_type="NONE")
    for o in (human, eyes, brows, lashes, hair):
        for m in list(o.modifiers):
            if m.type == "SUBSURF":
                o.modifiers.remove(m)
    return rig, human, eyes, brows, lashes, hair, eyeL, eyeR


def refit(f, human, path):
    m = Mhclo()
    m.load(path)
    m.clothes = f
    CS.fit_clothes_to_human(f, human, mhclo=m, set_parent=False)


def add_morphs(human, followers):
    """Expression units → shape keys on the body; brows and lashes refit per unit and keyed too."""
    activate(human)
    if not human.data.shape_keys:
        human.shape_key_add(name="Basis", from_mix=False)
    base = {f.name: [v.co.copy() for v, in zip(f.data.vertices)] for f, _ in followers}
    for f, _ in followers:
        f.shape_key_add(name="Basis", from_mix=False)
    for name, units in UNITS.items():
        units = units if isinstance(units, tuple) else (units,)
        keys = [TS.load_target(human, os.path.join(TROOT, "expression/units/asian", u + ".target.gz"), weight=1.0) for u in units]
        # merge the loaded unit keys into one named key
        for kb in human.data.shape_keys.key_blocks:
            kb.value = 0.0
        loaded = [kb for kb in human.data.shape_keys.key_blocks if kb.name != "Basis" and not kb.name.startswith(("m_", "temporary"))]
        for kb in loaded:
            kb.value = 1.0
        mix = human.shape_key_add(name="m_" + name, from_mix=True)
        for kb in loaded:
            human.shape_key_remove(kb)
        # refit followers with the unit applied, capture their shape, then restore
        mix.value = 1.0
        for f, path in followers:
            refit(f, human, path)
            sk = f.shape_key_add(name="m_" + name, from_mix=False)
            for i, v in enumerate(f.data.vertices):
                sk.data[i].co = v.co.copy()
            for i, v in enumerate(f.data.vertices):
                v.co = base[f.name][i]
        mix.value = 0.0
        del keys
    for f, path in followers:
        refit(f, human, path)
    for kb in human.data.shape_keys.key_blocks:
        if kb.name.startswith("m_"):
            kb.name = kb.name[2:]
    for f, _ in followers:
        for kb in f.data.shape_keys.key_blocks:
            if kb.name.startswith("m_"):
                kb.name = kb.name[2:]


def eye_bones(rig, eyes, eyeL, eyeR):
    activate(rig)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = rig.data.edit_bones
    inv = rig.matrix_world.inverted()
    for name, c in (("eye_L", eyeL), ("eye_R", eyeR)):
        b = eb.new(name)
        b.head = inv @ c
        b.tail = inv @ (c + Vector((0, -0.03, 0)))  # MPFB faces -Y
        b.parent = eb["head"]
    bpy.ops.object.mode_set(mode="OBJECT")
    for g in list(eyes.vertex_groups):
        eyes.vertex_groups.remove(g)
    gl, gr = eyes.vertex_groups.new(name="eye_L"), eyes.vertex_groups.new(name="eye_R")
    mw = eyes.matrix_world
    for v in eyes.data.vertices:
        ((gl if (mw @ v.co).x > 0 else gr)).add([v.index], 1.0, "REPLACE")


def tunic(human, neck_base, pelvis_top, bones, collar_top):
    """Black stand-collar student tunic cut from the body: torso, arms to the wrist, collar band."""
    upper = {"pelvis", "spine_01", "spine_02", "spine_03", "clavicle_l", "clavicle_r", "upperarm_l", "upperarm_r", "lowerarm_l", "lowerarm_r", "neck_01"}
    dom = dominant_groups(human, bones)
    mw = human.matrix_world
    t = human.copy()
    t.data = human.data.copy()
    t.name = t.data.name = "Tunic"
    bpy.context.collection.objects.link(t)
    if t.data.shape_keys:
        activate(t)
        bpy.ops.object.shape_key_remove(all=True, apply_mix=False)

    def keep(v):
        g = dom[v.index]
        z = (mw @ v.co).z
        if g not in upper:
            return False
        if z > collar_top:
            return False
        if g == "neck_01":
            return z < collar_top  # the stand collar rises up the neck
        if g == "pelvis":
            return z > pelvis_top - 0.16  # tunic hem below the hip
        return True
    from collections import Counter
    print("TUNIC dominant groups:", Counter(dom).most_common(14))
    delete_verts(t, keep)
    print("TUNIC verts:", len(t.data.vertices))
    # flatten the collar's top boundary onto one height: a clean, straight edge instead of mesh teeth
    bm = bmesh.new()
    bm.from_mesh(t.data)
    inv = t.matrix_world.inverted()
    for e in bm.edges:
        if e.is_boundary:
            for v in e.verts:
                w = t.matrix_world @ v.co
                if w.z > collar_top - 0.03:
                    v.co = inv @ Vector((w.x, w.y, collar_top))
    bm.to_mesh(t.data)
    bm.free()
    # puff it out from the skin
    me = t.data
    for v in me.vertices:
        z = (mw @ v.co).z
        v.co += v.normal * (0.009 if z < neck_base - 0.01 else 0.006)
    for m in list(t.modifiers):
        if m.type != "ARMATURE":
            t.modifiers.remove(m)
    assign(t, pbr("Cloth", color=COL["cloth"], rough=0.92))
    return t


def head_bounds(human, eye_z):
    mw = human.matrix_world
    pts = [mw @ v.co for v in human.data.vertices if (mw @ v.co).z > eye_z + 0.03]
    xs, ys, zs = [p.x for p in pts], [p.y for p in pts], [p.z for p in pts]
    return (min(xs), max(xs)), (min(ys), max(ys)), max(zs)


def ring(name, rx, ry, z0, z1, segs=40, cy=0.0, flare=0.0):
    """Open elliptical tube (z0 → z1); flare widens the top."""
    bm = bmesh.new()
    rows = []
    for z, f in ((z0, 0.0), (z1, flare)):
        rows.append([bm.verts.new(((rx + f) * math.cos(a), cy + (ry + f) * math.sin(a), z)) for a in (2 * math.pi * k / segs for k in range(segs))])
    for k in range(segs):
        bm.faces.new((rows[0][k], rows[0][(k + 1) % segs], rows[1][(k + 1) % segs], rows[1][k]))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    return o


def collar(human, tunic_obj, rig):
    """Stand collar sitting on the tunic's neckline, sized to the neck at that height."""
    tw = tunic_obj.matrix_world
    neckline = max((tw @ v.co).z for v in tunic_obj.data.vertices if abs((tw @ v.co).x) < 0.03)
    mw = human.matrix_world
    z = neckline + 0.02
    band = [mw @ v.co for v in human.data.vertices if abs((mw @ v.co).z - z) < 0.006 and abs((mw @ v.co).x) < 0.075]
    xs, ys = [p.x for p in band], [p.y for p in band]
    cy = (min(ys) + max(ys)) / 2
    rx, ry = (max(xs) - min(xs)) / 2 + 0.006, (max(ys) - min(ys)) / 2 + 0.006
    c = ring("Collar", rx + 0.004, ry + 0.004, neckline - 0.012, neckline + 0.032, cy=cy, flare=-0.002)
    sol = c.modifiers.new("S", "SOLIDIFY")
    sol.thickness = 0.004
    activate(c)
    bpy.ops.object.modifier_apply(modifier="S")
    bpy.ops.object.shade_smooth()
    assign(c, pbr("Cloth", color=COL["cloth"], rough=0.92))
    g = c.vertex_groups.new(name="neck_01")
    g.add([v.index for v in c.data.vertices], 1.0, "REPLACE")
    return c


def cap(human, eye_z, rig):
    """Peaked student cap (学生帽) fitted to the head: crown band on the hairline, flat top, visor angled down, badge."""
    (x0, x1), (y0, y1), top = head_bounds(human, eye_z)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2 + 0.006
    rx, ry = (x1 - x0) / 2 + 0.012, (y1 - y0) / 2 + 0.012
    z0 = eye_z + 0.055            # rim, just above the brows at the front
    z1 = max(z0 + 0.052, top + 0.012)  # a soft, low crown (~5 cm), always clearing the scalp
    band = ring("CapBand", rx, ry, z0, z1, cy=cy, flare=0.012)
    bm = bmesh.new()             # flat top disc
    segs = 40
    vs = [bm.verts.new((cx + (rx + 0.012) * math.cos(a), cy + (ry + 0.012) * math.sin(a), z1)) for a in (2 * math.pi * k / segs for k in range(segs))]
    bm.faces.new(vs)
    me = bpy.data.meshes.new("CapTop")
    bm.to_mesh(me)
    bm.free()
    topo = bpy.data.objects.new("CapTop", me)
    bpy.context.collection.objects.link(topo)
    # visor: half-ellipse leaving the front of the rim, 6 cm deep, tipped down 18°
    bm = bmesh.new()
    front = cy - ry
    pts = [bm.verts.new((cx + rx * 0.82 * math.cos(a), front, z0 + 0.004)) for a in (math.pi * k / 16 for k in range(17))]
    outer = [bm.verts.new((cx + rx * 0.82 * math.cos(a), front - 0.065 * math.sin(a) - 0.004, z0 + 0.004 - 0.02 * math.sin(a))) for a in (math.pi * k / 16 for k in range(17))]
    for k in range(16):
        bm.faces.new((pts[k], pts[k + 1], outer[k + 1], outer[k]))
    me = bpy.data.meshes.new("Visor")
    bm.to_mesh(me)
    bm.free()
    visor = bpy.data.objects.new("Visor", me)
    bpy.context.collection.objects.link(visor)
    vs_mod = visor.modifiers.new("S", "SOLIDIFY")
    vs_mod.thickness = 0.003
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.008, location=(cx, front - 0.004, z0 + 0.018))
    badge = bpy.context.object
    badge.scale = (1, 0.45, 1)
    for o in (band, topo):
        assign(o, pbr("CapCloth", color=COL["cap"], rough=0.8))
    assign(visor, pbr("Visor", color="#0d0d0f", rough=0.22))
    assign(badge, pbr("Brass", color=COL["brass"], rough=0.35, metal=0.9))
    for o in (band, visor):
        activate(o)
        for md in list(o.modifiers):
            bpy.ops.object.modifier_apply(modifier=md.name)
    activate(band)
    for o in (topo, visor, badge):
        o.select_set(True)
    bpy.ops.object.join()
    c = bpy.context.object
    c.name = c.data.name = "Cap"
    bpy.ops.object.shade_smooth()
    g = c.vertex_groups.new(name="head")
    g.add([v.index for v in c.data.vertices], 1.0, "REPLACE")
    m = c.modifiers.new("Armature", "ARMATURE")
    m.object = rig
    c.parent = rig
    return c


def buttons(human, t):
    """Five brass buttons down the centre front of the tunic."""
    mw = t.matrix_world
    front = [mw @ v.co for v in t.data.vertices if abs((mw @ v.co).x) < 0.006]
    zs = sorted(p.z for p in front)
    z_hi, z_lo = zs[-1] - 0.05, zs[0] + 0.06
    made = []
    for i in range(5):
        z = z_hi - (z_hi - z_lo) * i / 4
        y = min(p.y for p in front if abs(p.z - z) < 0.02) - 0.003
        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=0.007, location=(0, y, z))
        made.append(bpy.context.object)
    activate(made[0])
    for o in made:
        o.select_set(True)
    bpy.ops.object.join()
    b = bpy.context.object
    b.name = b.data.name = "Buttons"
    assign(b, pbr("Brass", color=COL["brass"], rough=0.35, metal=0.9))
    g = b.vertex_groups.new(name="spine_03")
    g.add([v.index for v in b.data.vertices], 1.0, "REPLACE")
    return b


def materials(human, eyes, brows, lashes, hair):
    assign(human, pbr("Skin", os.path.join(MH, "skins/young_asian_male/young_lightskinned_male_diffuse3.png"), rough=0.52))
    assign(eyes, pbr("Eyes", os.path.join(MH, "eyes/materials/brown_eye.png"), rough=0.05, alpha="blend"))
    assign(brows, pbr("Brows", os.path.join(MH, "eyebrows/eyebrow001/eyebrow001.png"), rough=0.8, alpha="clip"))
    assign(lashes, pbr("Lashes", os.path.join(MH, "eyelashes/eyelashes02/eyelashes02.png"), rough=0.8, alpha="clip"))
    assign(hair, pbr("Hair", os.path.join(PROC, "short04_black.png"), rough=0.45, alpha="clip"))


def bind(o, rig):
    if not any(m.type == "ARMATURE" for m in o.modifiers):
        m = o.modifiers.new("Armature", "ARMATURE")
        m.object = rig
    o.parent = rig


# ---------------------------------------------------------------------------
def stage():
    scn = bpy.context.scene
    scn.render.engine = "BLENDER_EEVEE"
    scn.render.resolution_x, scn.render.resolution_y = 900, 1100
    scn.view_settings.view_transform = "AgX"
    w = bpy.data.worlds.new("W")
    scn.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.72, 0.68, 0.6, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.8
    for name, kind, energy, rot, loc in (("Sun", "SUN", 2.6, (55, 0, 35), (0, 0, 0)), ("Fill", "AREA", 80, (70, 0, -40), (-1.5, -1.8, 1.7))):
        L = bpy.data.objects.new(name, bpy.data.lights.new(name, kind))
        L.data.energy = energy
        L.rotation_euler = tuple(math.radians(a) for a in rot)
        L.location = loc
        if kind == "AREA":
            L.data.size = 2
        scn.collection.objects.link(L)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scn.collection.objects.link(cam)
    scn.camera = cam
    return cam


def shot(cam, target, dist, lens, yaw, name):
    t = Vector(target)
    cam.location = t + Vector((math.sin(math.radians(yaw)) * dist, -math.cos(math.radians(yaw)) * dist, 0.03))
    cam.rotation_euler = (t - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    bpy.context.scene.render.filepath = os.path.join(PREV, name)
    bpy.ops.render.render(write_still=True)


def tris(o):
    dg = bpy.context.evaluated_depsgraph_get()
    me = o.evaluated_get(dg).to_mesh()
    me.calc_loop_triangles()
    n = len(me.loop_triangles)
    o.evaluated_get(dg).to_mesh_clear()
    return n


def main():
    rig, human, eyes, brows, lashes, hair, eyeL, eyeR = build_human()
    head_top = max((hair.matrix_world @ v.co).z for v in hair.data.vertices)
    front_y = min((human.matrix_world @ v.co).y for v in human.data.vertices if (human.matrix_world @ v.co).z > eyeL.z - 0.02)
    neck_base, pelvis_top = group_center(human, "joint-neck").z, group_center(human, "joint-pelvis").z
    # morphs need MakeHuman's original vertex numbering (mhclo fitting), so they come before the cut
    add_morphs(human, [(brows, os.path.join(MH, "eyebrows/eyebrow001/eyebrow001.mhclo")), (lashes, os.path.join(MH, "eyelashes/eyelashes02/eyelashes02.mhclo"))])
    # helpers go before cutting clothes
    gi = human.vertex_groups["body"].index
    delete_verts(human, lambda v: any(g.group == gi and g.weight > 0.5 for g in v.groups))
    t = tunic(human, neck_base, pelvis_top, {b.name for b in rig.data.bones}, neck_base + 0.028)
    btn = buttons(human, t)
    eye_bones(rig, eyes, eyeL, eyeR)
    materials(human, eyes, brows, lashes, hair)
    c = cap(human, eyeL.z, rig)
    crown_top = max(v.co.z for v in c.data.vertices)
    delete_verts(hair, lambda v: (hair.matrix_world @ v.co).z < crown_top - 0.008)  # only what would poke through the top
    for o in (t, btn):
        bind(o, rig)
    meshes = [human, eyes, brows, lashes, hair, t, btn, c]

    cam = stage()
    face = (0, 0, eyeL.z - 0.02)
    shot(cam, face, 1.2, 85, 0, "chen-face-front.png")
    shot(cam, face, 1.2, 85, 38, "chen-face-34.png")
    human.data.shape_keys.key_blocks["blink_L"].value = 1
    human.data.shape_keys.key_blocks["blink_R"].value = 1
    for f in (brows, lashes):
        f.data.shape_keys.key_blocks["blink_L"].value = 1
        f.data.shape_keys.key_blocks["blink_R"].value = 1
    shot(cam, face, 1.2, 85, 15, "chen-face-blink.png")
    for o in (human, brows, lashes):
        for kb in o.data.shape_keys.key_blocks:
            kb.value = 0
    shot(cam, (0, 0, eyeL.z - 0.35), 4.0, 50, 20, "chen-bust-4m.png")

    total = sum(tris(o) for o in meshes)
    bpy.ops.object.select_all(action="DESELECT")
    for o in [rig, *meshes]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = rig
    path = os.path.join(OUT, "chen.glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_image_format="WEBP",
                              export_morph=True, export_morph_normal=False, export_apply=False)
    print(f"CHEN tris={total} glb_kb={os.path.getsize(path) // 1024} eyes={tuple(round(x, 3) for x in eyeL)} head_top={head_top:.3f}")


main()
