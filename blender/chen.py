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
from mathutils import Matrix, Vector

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
    # the nose of the face Jenny chose (docs/screens/v2/chen-face-34.png, 23 Oct): the higher bridge of 12d73ff
    # is undone (3 Dec: "use this version")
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


_MATS = {}


def pbr(name, tex=None, color="#cccccc", rough=0.6, alpha=None, metal=0.0, normal=None, nscale=1.0, nstrength=1.0):
    """glTF-safe Principled material; one per name, so repeated parts share it (fewer draw calls)."""
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    _MATS[name] = m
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
    if normal:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (nscale, nscale, 1)
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = image(normal, color=False)
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = nstrength
        nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])
        nt.links.new(n.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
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
    teeth = HS.add_mhclo_asset(os.path.join(MH, "teeth/teeth_base/teeth_base.mhclo"), human, asset_type="Teeth", subdiv_levels=0, material_type="NONE")
    tongue = HS.add_mhclo_asset(os.path.join(MH, "tongue/tongue01/tongue01.mhclo"), human, asset_type="Tongue", subdiv_levels=0, material_type="NONE")
    for o in (teeth, tongue):
        for m in list(o.modifiers):
            if m.type == "SUBSURF":
                o.modifiers.remove(m)
    assign(teeth, pbr("Teeth", color="#e6dccb", rough=0.35))
    assign(tongue, pbr("Tongue", color="#a8605a", rough=0.5))
    build_human.mouth = (teeth, tongue)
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
        flare = 0.045 * min(1.0, max(0.0, (pelvis_top + 0.06 - z) / 0.14))  # the jacket hangs off the hips
        v.co += v.normal * ((0.016 + flare) if z < neck_base - 0.03 else 0.006 + 0.008 * max(0.0, (neck_base - z) / 0.03))
    iron(t)  # after the puff: the offset follows the skin's normals, which radiate from the nipple poles
    # the navel is a pole too: the puff along its radiating normals folds the cloth into a star (a hole, once
    # the chest is straightened); a membrane over it, pinned at its rim, as for the crowd's nipples
    import people_lib
    tw = t.matrix_world
    mid = [tw @ v.co for v in t.data.vertices if abs((tw @ v.co).x) < 0.012 and pelvis_top - 0.02 < (tw @ v.co).z < pelvis_top + 0.16 and (tw @ v.co).y < 0]
    if mid:
        navel = max(mid, key=lambda p: p.y)  # the deepest point down the front midline
        people_lib.membrane(t, [navel], r=0.045, iterations=120)
    # and over the nipples, where ironing alone leaves a small crater
    ng = human.vertex_groups.get("nipple")
    if ng:
        hw = human.matrix_world
        for sgn in (1, -1):
            pts = [hw @ v.co for v in human.data.vertices if (hw @ v.co).x * sgn > 0 and any(x.group == ng.index and x.weight > 0.3 for x in v.groups)]
            if pts:
                people_lib.membrane(t, [sum(pts, Vector()) / len(pts)])
    for m in list(t.modifiers):
        if m.type != "ARMATURE":
            t.modifiers.remove(m)
    assign(t, pbr("Cloth", color=COL["cloth"], rough=0.9, normal=os.path.join(PROC, "cloth_wool_n.png"), nscale=30, nstrength=0.5))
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
    # the native Chen's collar (blender/native/cloth.py collar): three rows, a flared foot that overlaps the
    # tunic's neckline (no mesh teeth showing at the join), the band, a top turned in 3 mm; open a finger's width at
    # the front; 2.2 mm cloth, smoothed once
    rx, ry = rx - 0.001, ry - 0.001                     # ~5 mm of ease over the neck, as on the native collar
    bm = bmesh.new()
    rows = []
    for z, grow in ((neckline - 0.012, 0.012), (neckline + 0.010, 0.001), (neckline + 0.030, -0.003)):
        rows.append([bm.verts.new((math.sin(a) * (rx + grow), cy - math.cos(a) * (ry + grow), z))
                     for a in (math.radians(6 + i * (348 / 55)) for i in range(56))])   # angle 0 = the front
    for r0, r1 in zip(rows, rows[1:]):
        for i in range(55):
            bm.faces.new((r0[i], r0[i + 1], r1[i + 1], r1[i]))
    me = bpy.data.meshes.new("Collar")
    bm.to_mesh(me)
    bm.free()
    c = bpy.data.objects.new("Collar", me)
    bpy.context.collection.objects.link(c)
    sol = c.modifiers.new("S", "SOLIDIFY")
    sol.thickness = 0.0022
    sol.offset = 1
    sub = c.modifiers.new("Sub", "SUBSURF")
    sub.levels = sub.render_levels = 1
    activate(c)
    bpy.ops.object.modifier_apply(modifier="S")
    bpy.ops.object.modifier_apply(modifier="Sub")
    bpy.ops.object.shade_smooth()
    assign(c, pbr("Cloth", color=COL["cloth"], rough=0.92))
    g = c.vertex_groups.new(name="neck_01")
    g.add([v.index for v in c.data.vertices], 1.0, "REPLACE")
    # the foot lies on the tunic: half on the chest, so the join holds when the neck moves
    foot = [v.index for v in c.data.vertices if v.co.z < neckline + 0.002]
    g.add(foot, 0.5, "REPLACE")
    c.vertex_groups.new(name="spine_03").add(foot, 0.5, "REPLACE")
    return c


def cap(human, eye_z, rig):
    """Student cap (学生帽) that is actually worn: the band follows the head's own cross-section on a
    plane tipped back (front just above the brows, back 2.5 cm lower), soft wool crown a little wider
    than the band with a slightly domed top, short leather visor pitched down, brass badge."""
    mw = human.matrix_world
    pts = [mw @ v.co for v in human.data.vertices]
    (x0, x1), (y0, y1), top = head_bounds(human, eye_z)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    z_front, tilt = eye_z + 0.042, 0.014           # rim height at the front; how much lower at the back
    zr = lambda y: z_front + (y - y0) / (y1 - y0) * (-tilt)  # MPFB faces -Y: y0 is the face side
    segs, band_h = 48, 0.04
    rim, crown_z = [], []
    for k in range(segs):
        a = 2 * math.pi * k / segs
        d = Vector((math.cos(a), math.sin(a), 0))
        best = 0.0
        for p in pts:
            q = Vector((p.x - cx, p.y - cy, 0))
            if q.length < 1e-4 or abs(p.z - zr(p.y)) > 0.008:
                continue
            if q.normalized().dot(d) > 0.985:
                best = max(best, q.length)
        rim.append(best + 0.004)
        # how high the skull rises in this direction (outer half of the radius only): the soft crown rests on it
        hz = [p.z for p in pts if p.z > zr(p.y) and Vector((p.x - cx, p.y - cy, 0)).length > 0.45 * max(best, 0.05)
              and Vector((p.x - cx, p.y - cy, 0)).normalized().dot(d) > 0.97]
        crown_z.append(max(hz) if hz else None)
    # fill any empty sectors from neighbours
    for k in range(segs):
        if rim[k] < 0.03:
            rim[k] = max(rim[(k - 1) % segs], rim[(k + 1) % segs], 0.08)
        if crown_z[k] is None:
            crown_z[k] = top
    k_front = min(range(segs), key=lambda k: abs(math.sin(2 * math.pi * k / segs) + 1))
    k_back = min(range(segs), key=lambda k: abs(math.sin(2 * math.pi * k / segs) - 1))
    front_top = max(crown_z[k_front], z_front + band_h) + 0.008
    back_top = max(max(crown_z), top) + 0.008
    bm = bmesh.new()
    rows = []
    for h, grow in ((0.0, 0.0), (band_h, 0.006), (band_h + 0.014, 0.014)):
        row = []
        for k in range(segs):
            a = 2 * math.pi * k / segs
            r = rim[k] + grow
            x, y = cx + r * math.cos(a), cy + r * math.sin(a)
            z = zr(y) + h
            if h > band_h:
                # the soft crown's edge: one smooth, monotone height from front to back (no per-angle steps),
                # always clearing the skull
                ang = abs(math.atan2(math.cos(a), -math.sin(a)))  # 0 at the face (-Y), pi at the back
                f = (1 - math.cos(ang)) / 2
                z = max(zr(y) + band_h + 0.008, front_top + (back_top - front_top) * f)
            row.append(bm.verts.new((x, y, z)))
        rows.append(row)
    for r0, r1 in zip(rows, rows[1:]):
        for k in range(segs):
            bm.faces.new((r0[k], r0[(k + 1) % segs], r1[(k + 1) % segs], r1[k]))
    # domed top: two inner rings rising toward the centre
    last = rows[-1]
    ztop = sum(v.co.z for v in last) / segs
    inner = []
    for f, lift in ((0.6, 0.007), (0.25, 0.011)):
        inner.append([bm.verts.new((cx + (v.co.x - cx) * f, cy + (v.co.y - cy) * f, ztop + lift)) for v in last])
    for r0, r1 in zip([last] + inner[:-1], inner):
        for k in range(segs):
            bm.faces.new((r0[k], r0[(k + 1) % segs], r1[(k + 1) % segs], r1[k]))
    c0 = bm.verts.new((cx, cy, ztop + 0.012))
    for k in range(segs):
        bm.faces.new((inner[-1][k], inner[-1][(k + 1) % segs], c0))
    bm.normal_update()
    rim_pts = [v.co.copy() for v in rows[0]]  # keep before the bmesh is freed
    me = bpy.data.meshes.new("CapCrown")
    bm.to_mesh(me)
    bm.free()
    crown = bpy.data.objects.new("CapCrown", me)
    bpy.context.collection.objects.link(crown)
    # visor: follows the front of the rim (±65°), 5 cm deep, pitched down ~25°
    bm = bmesh.new()
    front_k = [k for k in range(segs) if abs(((2 * math.pi * k / segs) - (-math.pi / 2) + math.pi) % (2 * math.pi) - math.pi) < math.radians(65)]
    front_k.sort(key=lambda k: math.cos(2 * math.pi * k / segs))
    inner_v, outer_v = [], []
    for k in front_k:
        p = rim_pts[k]
        a = 2 * math.pi * k / segs
        depth = 0.05 * max(0.0, -math.sin(a)) ** 0.7
        inner_v.append(bm.verts.new((p.x, p.y, p.z + 0.002)))
        outer_v.append(bm.verts.new((p.x + 0.15 * depth * math.cos(a), p.y + depth * math.sin(a) * 1.0, p.z + 0.002 - depth * 0.45)))
    for k in range(len(front_k) - 1):
        bm.faces.new((inner_v[k], inner_v[k + 1], outer_v[k + 1], outer_v[k]))
    me = bpy.data.meshes.new("Visor")
    bm.to_mesh(me)
    bm.free()
    visor = bpy.data.objects.new("Visor", me)
    bpy.context.collection.objects.link(visor)
    vs_mod = visor.modifiers.new("S", "SOLIDIFY")
    vs_mod.thickness = 0.003
    fk = min(range(segs), key=lambda k: abs(math.sin(2 * math.pi * k / segs) + 1))
    fp = rim_pts[fk]
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.0075, location=(fp.x, fp.y - 0.003, fp.z + 0.022))
    badge = bpy.context.object
    badge.scale = (1, 0.45, 1)
    assign(crown, pbr("CapCloth", color=COL["cap"], rough=0.85, normal=os.path.join(PROC, "cloth_wool_n.png"), nscale=10, nstrength=0.6))
    assign(visor, pbr("Visor", color="#121112", rough=0.38))
    assign(badge, pbr("Brass", color=COL["brass"], rough=0.35, metal=0.9))
    activate(visor)
    bpy.ops.object.modifier_apply(modifier="S")
    activate(crown)
    for o in (visor, badge):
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
    c["rim_front"], c["rim_tilt"], c["y0"], c["y1"] = z_front, tilt, y0, y1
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


def hair_shell(human, eye_z, cap_obj):
    """Close-cropped hair as a shell over the skull, copied from the head skin (shared UVs and weights).
    The hairline is a smooth curve around the head (not MPFB's scalp group): high and gently rounded at the
    forehead, in at the temples, down to eye level in front of the ears, low at the nape. Thickness tapers
    from ~6 mm on the crown to ~1.5 mm at the edge, so it reads as hair rather than paint or a helmet."""
    zr = (lambda y: cap_obj["rim_front"] - (y - cap_obj["y0"]) / (cap_obj["y1"] - cap_obj["y0"]) * cap_obj["rim_tilt"]) if cap_obj else None
    (x0, x1), (y0, y1), top = head_bounds(human, eye_z)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    # hairline height by angle from the face (0 = front/-Y, pi = back)
    keys = [(0.0, eye_z + 0.068), (math.radians(35), eye_z + 0.06), (math.radians(55), eye_z + 0.03),
            (math.radians(80), eye_z - 0.004), (math.radians(110), eye_z - 0.02), (math.radians(150), eye_z - 0.065), (math.pi, eye_z - 0.075)]
    def hairline(ang):
        for (a0, z0), (a1, z1) in zip(keys, keys[1:]):
            if a0 <= ang <= a1:
                t = (ang - a0) / (a1 - a0)
                t = t * t * (3 - 2 * t)
                return z0 + (z1 - z0) * t
        return keys[-1][1]
    def ang_of(p):
        return abs(math.atan2(p.x - cx, -(p.y - cy)))  # 0 at the face, pi at the back
    h = human.copy()
    h.data = human.data.copy()
    h.name = h.data.name = "HairShell"
    bpy.context.collection.objects.link(h)
    if h.data.shape_keys:
        activate(h)
        bpy.ops.object.shape_key_remove(all=True, apply_mix=False)
    mw = h.matrix_world
    ears = h.vertex_groups["ears"].index if "ears" in h.vertex_groups else -1
    head_gi = h.vertex_groups["head"].index
    def keep(v):
        p = mw @ v.co
        if any(g.group == ears and g.weight > 0.2 for g in v.groups):
            return False
        if not any(g.group == head_gi and g.weight > 0.3 for g in v.groups):
            return False
        if zr is not None and p.z > zr(p.y) + 0.01:
            return False
        return p.z > hairline(ang_of(p)) - 0.016  # a margin below the line, faded out by the alpha map
    delete_verts(h, keep)
    for v in h.data.vertices:
        p = mw @ v.co
        lift = min(1.0, max(0.0, (p.z - hairline(ang_of(p))) / 0.035))
        v.co += v.normal * (0.0015 + 0.0045 * lift)
    for m in list(h.modifiers):
        if m.type != "ARMATURE":
            h.modifiers.remove(m)
    # soft hairline: rasterise per-vertex alpha into the shell's own UV space, broken up by strand noise
    import numpy as np
    alpha = {}
    for v in h.data.vertices:
        p = mw @ v.co
        d = p.z - hairline(ang_of(p))
        t = min(1.0, max(0.0, (d + 0.014) / 0.02))
        alpha[v.index] = t * t * (3 - 2 * t)
    N = 1024
    A = np.zeros((N, N), np.float32)
    uv = h.data.uv_layers.active.data
    h.data.calc_loop_triangles()
    for tri in h.data.loop_triangles:
        P = np.array([uv[li].uv[:] for li in tri.loops], np.float32) * (N - 1)
        av = np.array([alpha[vi] for vi in tri.vertices], np.float32)
        x0, y0 = np.floor(P.min(0)).astype(int)
        x1, y1 = np.ceil(P.max(0)).astype(int)
        if x1 - x0 > 200 or y1 - y0 > 200:
            continue
        xs, ys = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        (ax, ay), (bx, by), (cx2, cy2) = P
        den = (by - cy2) * (ax - cx2) + (cx2 - bx) * (ay - cy2)
        if abs(den) < 1e-9:
            continue
        w0 = ((by - cy2) * (xs - cx2) + (cx2 - bx) * (ys - cy2)) / den
        w1 = ((cy2 - ay) * (xs - cx2) + (ax - cx2) * (ys - cy2)) / den
        w2 = 1 - w0 - w1
        inside = (w0 >= -0.02) & (w1 >= -0.02) & (w2 >= -0.02)
        val = w0 * av[0] + w1 * av[1] + w2 * av[2]
        yy, xx = ys[inside].clip(0, N - 1), xs[inside].clip(0, N - 1)
        A[yy, xx] = np.maximum(A[yy, xx], val[inside])
    rng = np.random.default_rng(3)
    strands = np.asarray(bpy.data.images.load(os.path.join(PROC, "hair_short_c.png"), check_existing=True).pixels[:], np.float32)
    noise = rng.random((N, N)).astype(np.float32)
    edge = np.clip((A - 0.15 * noise - 0.05) * 1.6, 0, 1)  # thinning, broken edge where alpha is partial
    edge = np.where(A > 0.97, 1.0, edge)
    col = np.zeros((N, N, 4), np.float32)
    col[..., 0], col[..., 1], col[..., 2] = 0.022, 0.019, 0.017
    col[..., 3] = edge
    img = bpy.data.images.new("hair_alpha", N, N, alpha=True)
    img.pixels = col.ravel()  # Blender images are bottom-up like UV space
    img.filepath_raw = os.path.join(PROC, "hair_alpha.png")
    img.file_format = "PNG"
    img.save()
    m = pbr("HairShort", os.path.join(PROC, "hair_alpha.png"), rough=0.55, alpha="blend", normal=os.path.join(PROC, "hair_short_n.png"), nscale=8, nstrength=0.8)
    assign(h, m)
    del strands
    return h


def materials(human, eyes, brows, lashes, hair):
    assign(human, pbr("Skin", os.path.join(PROC, "skin_chen.png"), rough=0.5, normal=os.path.join(PROC, "skin_pores_n.png"), nscale=14, nstrength=0.35))
    assign(eyes, pbr("Eyes", os.path.join(PROC, "eye_darkbrown.png"), rough=0.04, alpha="blend"))
    assign(brows, pbr("Brows", os.path.join(PROC, "brows_dark.png"), rough=0.8, alpha="blend"))
    assign(lashes, pbr("Lashes", os.path.join(MH, "eyelashes/eyelashes02/eyelashes02.png"), rough=0.8, alpha="blend"))



def bind(o, rig):
    if not any(m.type == "ARMATURE" for m in o.modifiers):
        m = o.modifiers.new("Armature", "ARMATURE")
        m.object = rig
    o.parent = rig


# ---------------------------------------------------------------------------
# Body: trousers, cloth shoes, the body culled under the clothes
FEET = {"foot_l", "foot_r", "ball_l", "ball_r"}
LEGS = {"pelvis", "thigh_l", "thigh_r", "calf_l", "calf_r"}


def cut_garment(human, name, keep_fn, offset_fn, material):
    g = human.copy()
    g.data = human.data.copy()
    g.name = g.data.name = name
    bpy.context.collection.objects.link(g)
    if g.data.shape_keys:
        activate(g)
        bpy.ops.object.shape_key_remove(all=True, apply_mix=False)
    delete_verts(g, keep_fn)
    mw = g.matrix_world
    for v in g.data.vertices:
        v.co += v.normal * offset_fn(mw @ v.co)
    for m in list(g.modifiers):
        if m.type != "ARMATURE":
            g.modifiers.remove(m)
    assign(g, material)
    return g


def iron(o, groups=("nipple", "nippleTip"), rings=5, iterations=24):
    """Flatten cloth over the body's nipple poles (cloth cut from the skin would otherwise show them).
    Adapted from Leafboat's rower_mpfb.py."""
    idx = {g.index for g in o.vertex_groups if g.name in groups}
    if not idx:
        return
    bm = bmesh.new()
    bm.from_mesh(o.data)
    dl = bm.verts.layers.deform.active
    sel = {v for v in bm.verts if any(v[dl].get(i, 0.0) > 0.01 for i in idx)}
    for _ in range(rings):
        sel |= {e.other_vert(v) for v in list(sel) for e in v.link_edges}
    sel = [v for v in sel if not v.is_boundary]
    for _ in range(iterations):
        bmesh.ops.smooth_vert(bm, verts=sel, factor=0.6, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.to_mesh(o.data)
    bm.free()


def clear_custom_normals(o):
    """Garments cut from the skin inherit MPFB's custom normals, which keep shading the body's details
    (nipples, toes) even after the shape is smoothed. Drop them so normals follow the new shape."""
    activate(o)
    try:
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
    except RuntimeError:
        pass
    bpy.ops.object.shade_smooth()


def smooth_region(o, pick, iterations=30, factor=0.7):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    mw = o.matrix_world
    sel = [v for v in bm.verts if pick(mw @ v.co, v) and not v.is_boundary]
    for _ in range(iterations):
        bmesh.ops.smooth_vert(bm, verts=sel, factor=factor, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.to_mesh(o.data)
    bm.free()


def trousers(human, bones, waist_z, ankle_z):
    dom = dominant_groups(human, bones)
    mw = human.matrix_world
    def keep(v):
        z = (mw @ v.co).z
        return dom[v.index] in LEGS and ankle_z + 0.035 < z < waist_z
    # loose cotton: fuller at the thigh, close at the ankle
    knee_z = ankle_z + 0.42
    off = lambda p: 0.026 if p.z < knee_z else 0.026 - 0.008 * min(1.0, (p.z - knee_z) / 0.25)  # straight-leg cotton
    tr = cut_garment(human, "Trousers", keep, off, pbr("Trouser", color="#3f4552", rough=0.92, normal=os.path.join(PROC, "cloth_wool_n.png"), nscale=26, nstrength=0.45))
    iron(tr, groups=("genitals",), rings=6, iterations=30)
    # a straight hem at the ankle
    bm = bmesh.new()
    bm.from_mesh(tr.data)
    hem = ankle_z + 0.04
    for e in bm.edges:
        if e.is_boundary:
            for v in e.verts:
                if v.co.z < hem + 0.03:
                    v.co.z = hem
    bm.to_mesh(tr.data)
    bm.free()
    return tr


def shoes(human, bones, ankle_z):
    """Black cloth shoes (布鞋) on a pale sole, with a short white sock to the trouser hem. Built as a
    smooth last sized to each foot (the skin's toes can't be smoothed away), skinned to foot / ball."""
    dom = dominant_groups(human, bones)
    mw = human.matrix_world
    made = []
    for side, sx in (("l", 1), ("r", -1)):
        pts = [mw @ v.co for v in human.data.vertices if dom[v.index] in (f"foot_{side}", f"ball_{side}")]
        x0, x1 = min(p.x for p in pts), max(p.x for p in pts)
        y0, y1 = min(p.y for p in pts), max(p.y for p in pts)  # y0 = toe tip (MPFB faces -Y)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        rx, ry, rz = (x1 - x0) / 2 + 0.007, (y1 - y0) / 2 + 0.006, 0.048
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=14, radius=1.0)
        for v in bm.verts:
            x, y, z = v.co
            # a last: fuller at the ball, lower at the toe, flat sole
            taper = 1.0 - 0.25 * max(0.0, -y) ** 2
            v.co = Vector((cx + x * rx * taper, cy + y * ry, max(0.0, 0.036 + z * rz * (0.75 if y < 0 else 1.0))))
        # sock: a short tube from inside the shoe up past the trouser hem
        ax, ay = cx, cy + ry * 0.55
        rs = min(rx, 0.042)
        rows = []
        for z in (0.05, ankle_z + 0.02, ankle_z + 0.06):
            rows.append([bm.verts.new((ax + rs * math.cos(a), ay + rs * 0.9 * math.sin(a), z)) for a in (2 * math.pi * k / 18 for k in range(18))])
        sock_faces = []
        for r0, r1 in zip(rows, rows[1:]):
            for k in range(18):
                sock_faces.append(bm.faces.new((r0[k], r0[(k + 1) % 18], r1[(k + 1) % 18], r1[k])))
        me = bpy.data.meshes.new(f"Shoe_{side}")
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(f"Shoe_{side}", me)
        bpy.context.collection.objects.link(o)
        o.data.materials.append(pbr("ShoeCloth", color="#141416", rough=0.9, normal=os.path.join(PROC, "cloth_wool_n.png"), nscale=12, nstrength=0.4))
        o.data.materials.append(pbr("Sole", color="#d9d3c4", rough=0.95))
        o.data.materials.append(pbr("Sock", color="#e4ddcc", rough=0.95))
        n_shoe = len(o.data.polygons) - len(sock_faces)
        for poly in o.data.polygons:
            zs = [o.data.vertices[i].co.z for i in poly.vertices]
            if poly.index >= n_shoe:
                poly.material_index = 2
            elif max(zs) < 0.012:
                poly.material_index = 1
        gf, gb, gc = o.vertex_groups.new(name=f"foot_{side}"), o.vertex_groups.new(name=f"ball_{side}"), o.vertex_groups.new(name=f"calf_{side}")
        split = cy - ry * 0.35
        for v in o.data.vertices:
            if v.co.z > ankle_z + 0.01:
                gc.add([v.index], 1.0, "REPLACE")
            elif v.co.y < split:
                gb.add([v.index], 1.0, "REPLACE")
            else:
                gf.add([v.index], 1.0, "REPLACE")
        activate(o)
        bpy.ops.object.shade_smooth()
        made.append(o)
    activate(made[0])
    made[1].select_set(True)
    bpy.ops.object.join()
    sh = bpy.context.object
    sh.name = sh.data.name = "Shoes"
    return sh


def group_center_any(o, names):
    for n in names:
        if n in o.vertex_groups and any(any(g.group == o.vertex_groups[n].index for g in v.groups) for v in o.data.vertices):
            return group_center(o, n)
    return None


def cull_body(human, bones, collar_top):
    """Delete the skin under the clothes (it would poke through when he moves), keeping the head, the neck
    above the collar and the hands, plus two rings of margin so cuffs and collar never open a gap."""
    dom = dominant_groups(human, bones)
    mw = human.matrix_world
    hands = {b for b in bones if any(k in b for k in ("hand", "thumb", "index", "middle", "ring", "pinky"))}
    keep = set()
    for v in human.data.vertices:
        g = dom[v.index]
        z = (mw @ v.co).z
        if g == "head" or g in hands or (g == "neck_01" and z > collar_top - 0.012):
            keep.add(v.index)
    bm = bmesh.new()
    bm.from_mesh(human.data)
    bm.verts.ensure_lookup_table()
    for _ in range(2):
        ring = {o.index for i in keep for e in bm.verts[i].link_edges for o in e.verts}
        keep |= ring
    bm.free()
    delete_verts(human, lambda v: v.index in keep)


# ---------------------------------------------------------------------------
# Animation: Idle, Walk, Talk (hand-keyed by aiming bones in armature space; MPFB faces -Y, +X = his left)
FPS = 30
WALK_SPEED = 1.12  # m/s the site moves him while Walk plays (stride from the leg geometry below)


def aim_bone(rig, name, direction):
    pb = rig.pose.bones[name]
    M = pb.matrix.copy()
    cur = (M.to_3x3() @ Vector((0, 1, 0))).normalized()
    q = cur.rotation_difference(Vector(direction).normalized())
    t = M.translation.copy()
    M.translation = (0, 0, 0)
    M = q.to_matrix().to_4x4() @ M
    M.translation = t
    pb.matrix = M
    bpy.context.view_layer.update()


def rotate_bone(rig, name, axis, deg):
    pb = rig.pose.bones[name]
    M = pb.matrix.copy()
    t = M.translation.copy()
    M.translation = (0, 0, 0)
    M = Matrix.Rotation(math.radians(deg), 4, Vector(axis)) @ M
    M.translation = t
    pb.matrix = M
    bpy.context.view_layer.update()


def reset_pose(rig):
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)
    bpy.context.view_layer.update()


def fwd(deg, side=0.0):
    """Down-pointing direction tipped `deg` forward (-Y) with a little sideways splay."""
    a = math.radians(deg)
    return Vector((side, -math.sin(a), -math.cos(a))).normalized()


FOOT_REST = {}


def pose_body(rig, legs, arms, pelvis_yaw=0.0, bob=0.0, sway=0.0, breath=0.0, head_pitch=0.0, head_yaw=0.0, lean=0.0):
    reset_pose(rig)
    if bob or sway:
        pb = rig.pose.bones["pelvis"]
        M = pb.matrix.copy()
        M.translation += Vector((sway, 0, bob))
        pb.matrix = M
        bpy.context.view_layer.update()
    if pelvis_yaw:
        rotate_bone(rig, "pelvis", (0, 0, 1), pelvis_yaw)
        rotate_bone(rig, "spine_01", (0, 0, 1), -pelvis_yaw * 0.7)
    if lean:
        rotate_bone(rig, "spine_01", (1, 0, 0), -lean)
    if breath:
        rotate_bone(rig, "spine_03", (1, 0, 0), -breath)
    if head_pitch or head_yaw:
        rotate_bone(rig, "head", (0, 0, 1), head_yaw)
        rotate_bone(rig, "head", (1, 0, 0), -head_pitch)
    for side, sx in (("l", 1), ("r", -1)):
        th, kn, ft = legs[side]
        aim_bone(rig, f"thigh_{side}", fwd(th, sx * 0.03))
        aim_bone(rig, f"calf_{side}", fwd(th - kn, sx * 0.02))
        base = FOOT_REST[side]
        a = math.atan2(-base.z, -base.y) - math.radians(ft)  # pitch the foot (+ft = toes up)
        aim_bone(rig, f"foot_{side}", Vector((0, -math.cos(a), -math.sin(a))))
        ua, ea, ux = arms[side]
        aim_bone(rig, f"upperarm_{side}", fwd(ua, sx * ux))
        aim_bone(rig, f"lowerarm_{side}", fwd(ua + ea, sx * 0.05))
        aim_bone(rig, f"hand_{side}", fwd(ua + ea + 4, sx * 0.04))


POSED = ["pelvis", "spine_01", "spine_03", "head"] + [f"{b}_{s}" for b in ("thigh", "calf", "foot", "upperarm", "lowerarm", "hand") for s in "lr"]


def key_all(rig, frame):
    for name in POSED:
        pb = rig.pose.bones[name]
        pb.keyframe_insert("rotation_quaternion", frame=frame, group=name)
    rig.pose.bones["pelvis"].keyframe_insert("location", frame=frame, group="pelvis")


def leg_phase(p):
    """(thigh°, knee°, foot°) over one step cycle p∈[0,1): stance 0–0.6, swing 0.6–1."""
    smooth = lambda t: t * t * (3 - 2 * t)
    if p < 0.6:
        t = p / 0.6
        th = 22 - 40 * t
        kn = 6 + 12 * math.sin(math.pi * min(1, t / 0.5)) * (1 - t)
        ft = -2 + (-18 * smooth(max(0, (t - 0.75) / 0.25)))
    else:
        t = (p - 0.6) / 0.4
        th = -18 + 40 * smooth(t)
        kn = 10 + 52 * math.sin(math.pi * t) ** 1.2
        ft = 8 * math.sin(math.pi * t)
    return th, kn, ft


def bake_animations(rig):
    bpy.context.scene.render.fps = FPS  # glTF clip durations follow the scene rate
    rig.animation_data_create()
    for side in "lr":
        b = rig.data.bones[f"foot_{side}"]
        FOOT_REST[side] = (b.tail_local - b.head_local).normalized()
    clips = []
    down = {"l": (0, 14, 0.13), "r": (0, 14, 0.13)}

    act = bpy.data.actions.new("Idle")
    rig.animation_data.action = act
    N = 4 * FPS
    for fr in range(0, N + 1, 3):
        ph = 2 * math.pi * fr / N
        legs = {"l": (1.5, 3, 0), "r": (-1.0, 2, 0)}
        arms = {"l": (1 + 0.8 * math.sin(ph), 12, 0.13), "r": (1 + 0.8 * math.sin(ph + 0.4), 12, 0.13)}
        pose_body(rig, legs, arms, sway=0.008 * math.sin(ph), breath=1.4 * math.sin(2 * ph), head_pitch=1.5 * math.sin(ph + 1), head_yaw=2 * math.sin(ph * 0.5))
        key_all(rig, fr)
    clips.append((act, N))

    act = bpy.data.actions.new("Walk")
    rig.animation_data.action = act
    N = FPS  # one full cycle (two steps) in 1 s
    for fr in range(0, N + 1):
        p = fr / N
        L, R = leg_phase(p), leg_phase((p + 0.5) % 1)
        # arms swing opposite the legs
        arms = {"l": (-0.55 * R[0], 16 + 6 * max(0, -R[0]) / 20, 0.12), "r": (-0.55 * L[0], 16 + 6 * max(0, -L[0]) / 20, 0.12)}
        bob = 0.012 * math.cos(4 * math.pi * p)
        pose_body(rig, {"l": L, "r": R}, arms, pelvis_yaw=5 * math.sin(2 * math.pi * p), bob=bob, lean=3, head_pitch=-2)
        key_all(rig, fr)
    clips.append((act, N))

    act = bpy.data.actions.new("Talk")
    rig.animation_data.action = act
    N = 3 * FPS
    for fr in range(0, N + 1, 2):
        t = fr / N
        g = math.sin(math.pi * min(1, t / 0.45)) if t < 0.45 else 0.0          # one open-hand gesture
        g2 = math.sin(math.pi * max(0, (t - 0.5) / 0.4)) if 0.5 < t < 0.9 else 0.0
        arms = {"l": (2, 12, 0.13), "r": (8 + 14 * g + 8 * g2, 14 + 58 * g + 40 * g2, 0.15 + 0.05 * g)}
        legs = {"l": (1.5, 3, 0), "r": (-1.0, 2, 0)}
        pose_body(rig, legs, arms, breath=1.2 * math.sin(4 * math.pi * t), head_pitch=3 * math.sin(6 * math.pi * t), head_yaw=4 * math.sin(2 * math.pi * t))
        key_all(rig, fr)
    clips.append((act, N))

    for act, n in clips:
        tr = rig.animation_data.nla_tracks.new()
        tr.name = act.name
        stp = tr.strips.new(act.name, 0, act)
        stp.frame_end = n
    rig.animation_data.action = None
    reset_pose(rig)


def render_clip_sheet(rig, cam, clip, n_frames, frames=8):
    """Contact sheet (side view) of a clip: proof the pose reads and nothing pokes through."""
    scn = bpy.context.scene
    rig.animation_data.action = bpy.data.actions[clip]
    paths = []
    for i in range(frames):
        fr = round(i * n_frames / frames)
        scn.frame_set(fr)
        shot(cam, (0, 0, 0.95), 4.2, 50, 90, f"anim-{clip}-{i}.png")
        paths.append(os.path.join(PREV, f"anim-{clip}-{i}.png"))
    rig.animation_data.action = None
    return paths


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
    ankle_z = (group_center(human, "joint-l-ankle").z + group_center(human, "joint-r-ankle").z) / 2
    # morphs need MakeHuman's original vertex numbering (mhclo fitting), so they come before the cut
    teeth, tongue = build_human.mouth
    add_morphs(human, [(brows, os.path.join(MH, "eyebrows/eyebrow001/eyebrow001.mhclo")), (lashes, os.path.join(MH, "eyelashes/eyelashes02/eyelashes02.mhclo")),
                       (teeth, os.path.join(MH, "teeth/teeth_base/teeth_base.mhclo")), (tongue, os.path.join(MH, "tongue/tongue01/tongue01.mhclo"))])
    # helpers go before cutting clothes
    gi = human.vertex_groups["body"].index
    delete_verts(human, lambda v: any(g.group == gi and g.weight > 0.5 for g in v.groups))
    bones = {b.name for b in rig.data.bones}
    collar_top = neck_base + 0.028
    # straighten the chest before the tunic is cut from it (people_lib.straighten_chest, as for the crowd):
    # otherwise the cloth keeps the round of the pectorals and the nipples, and he reads as having a bust
    sys.path.insert(0, HERE)
    from types import SimpleNamespace
    import people_lib
    people_lib.straighten_chest(human, SimpleNamespace(neck_base=neck_base, pelvis_top=pelvis_top, bones=bones), 1.0)
    # the tunic stops at the neckline; the stand collar is its own band over it (as on the native Chen), not the
    # tunic's cloth run up the neck (that left a wide, toothed opening at the front)
    t = tunic(human, neck_base, pelvis_top, bones, neck_base + 0.004)
    col = collar(human, t, rig)
    tr = trousers(human, bones, pelvis_top + 0.06, ankle_z)
    sh = shoes(human, bones, ankle_z)
    btn = buttons(human, t)
    eye_bones(rig, eyes, eyeL, eyeR)
    materials(human, eyes, brows, lashes, hair)
    NOCAP = os.environ.get("NOCAP") == "1"
    c = cap(human, eyeL.z, rig)
    bpy.data.objects.remove(hair)
    hair = hair_shell(human, eyeL.z, None if NOCAP else c)
    if NOCAP:
        bpy.data.objects.remove(c)
    bind(hair, rig)
    for o in (t, tr, hair):
        clear_custom_normals(o)
    cull_body(human, bones, collar_top)
    for o in (t, btn, tr, sh, col):
        bind(o, rig)
    meshes = [human, eyes, brows, lashes, hair, t, col, btn, tr, sh, *build_human.mouth] + ([] if NOCAP else [c])
    bake_animations(rig)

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
    if os.environ.get("DEBUG_FEET") == "1":
        for o in meshes:
            o.hide_render = o.name not in os.environ.get("SHOW", "Shoes").split(",")
        shot(cam, (0, 0, 0.08), 1.2, 60, 30, "feet-" + os.environ.get("SHOW", "Shoes") + ".png")
        for o in meshes:
            o.hide_render = False
        print("DBG meshes:", [(o.name, len(o.data.vertices)) for o in meshes])
    if os.environ.get("SHEETS", "1") == "1":
        for clip, n in (("Idle", 4 * FPS), ("Walk", FPS), ("Talk", 3 * FPS)):
            render_clip_sheet(rig, cam, clip, n)

    total = sum(tris(o) for o in meshes)
    bpy.ops.object.select_all(action="DESELECT")
    for o in [rig, *meshes]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = rig
    path = os.path.join(OUT, "chen_nocap.glb" if NOCAP else "chen.glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_image_format="WEBP",
                              export_morph=True, export_morph_normal=False, export_apply=False, export_skins=True,
                              export_animations=True, export_animation_mode="NLA_TRACKS", export_force_sampling=True,
                              export_optimize_animation_size=True, export_def_bones=False)
    print(f"CHEN tris={total} glb_kb={os.path.getsize(path) // 1024} eyes={tuple(round(x, 3) for x in eyeL)} head_top={head_top:.3f}")


main()
