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


def pbr(name, tex=None, color="#cccccc", rough=0.6, alpha=None, metal=0.0, normal=None, nscale=1.0, nstrength=1.0):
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
    NOCAP = os.environ.get("NOCAP") == "1"
    c = cap(human, eyeL.z, rig)
    bpy.data.objects.remove(hair)
    hair = hair_shell(human, eyeL.z, None if NOCAP else c)
    if NOCAP:
        bpy.data.objects.remove(c)
    bind(hair, rig)
    for o in (t, btn):
        bind(o, rig)
    meshes = [human, eyes, brows, lashes, hair, t, btn] + ([] if NOCAP else [c])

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
    path = os.path.join(OUT, "chen_nocap.glb" if NOCAP else "chen.glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_image_format="WEBP",
                              export_morph=True, export_morph_normal=False, export_apply=False)
    print(f"CHEN tris={total} glb_kb={os.path.getsize(path) // 1024} eyes={tuple(round(x, 3) for x in eyeL)} head_top={head_top:.3f}")


main()
