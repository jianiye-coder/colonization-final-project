"""Shared MPFB2 (MakeHuman for Blender) pipeline for the Nanking Road crowd, May 1925.

Adapted from blender/chen.py (which stays untouched): macro + identity targets, MakeHuman CC0 assets from
assets-src/mh, eye bones, clothes cut from the body, iron(), clear_custom_normals(), procedural cloth
shoes and hand-keyed clips. What is new here, for a crowd that has to fit a draw-call budget:

  one mesh, one material   every part (skin, eyes, brows, clothes, hat, props, even a rickshaw) is joined
                           into a single skinned mesh with one alpha-tested atlas texture, so a person costs
                           one draw call plus one shadow call
  tint slots               a `_slot` vertex attribute (1 upper garment, 2 lower, 3 hat, 4 accent) lets the
                           game recolour one GLB into several people
  IK gait                  legs are solved with an analytic two-bone IK against foot targets that move at
                           exactly the root speed while planted, so there is no foot sliding by construction
                           (and the drift is measured, not assumed)

Coordinates as in MPFB: the human faces -Y, +X is his left, Z up, feet on z = 0.
"""
import addon_utils
import bmesh
import bpy
import math
import os
import sys
from collections import Counter
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree
import numpy as np
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MH = os.path.join(ROOT, "assets-src", "mh")
PROC = os.path.join(ROOT, "assets-src", "mh_proc")
TMP = os.path.join(ROOT, "assets-src", "people_tmp")
os.makedirs(TMP, exist_ok=True)

addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService as HS  # noqa: E402
from bl_ext.user_default.mpfb.services.targetservice import TargetService as TS  # noqa: E402

TROOT = os.path.join(os.path.dirname(os.path.dirname(sys.modules[HS.__module__].__file__)), "data", "targets")
sys.path.insert(0, HERE)
from garment_finish import sleeve_ease, woven_tile
import people_face as PF  # noqa: E402
FPS = 30
FEET = {"foot_l", "foot_r", "ball_l", "ball_r"}
LEGS = {"pelvis", "thigh_l", "thigh_r", "calf_l", "calf_r"}
UPPER = {"pelvis", "spine_01", "spine_02", "spine_03", "clavicle_l", "clavicle_r", "upperarm_l", "upperarm_r",
         "lowerarm_l", "lowerarm_r", "neck_01"}


# ------------------------------------------------------------------------------------------------ utils
def srgb_lin(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def srgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


def activate(o):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o


def group_center(o, name):
    gi = o.vertex_groups[name].index
    pts = [o.matrix_world @ v.co for v in o.data.vertices if any(g.group == gi and g.weight > 0.5 for g in v.groups)]
    return sum(pts, Vector()) / len(pts)


def delete_verts(o, keep):
    kept = {v.index for v in o.data.vertices if keep(v)}
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index not in kept], context="VERTS")
    bm.to_mesh(o.data)
    bm.free()


def dominant_groups(o, bones):
    names = {g.index: g.name for g in o.vertex_groups}
    out = []
    for v in o.data.vertices:
        best = max((g for g in v.groups if names[g.group] in bones), key=lambda g: g.weight, default=None)
        out.append(names[best.group] if best else None)
    return out


def iron(o, groups=("nipple", "nippleTip"), rings=5, iterations=24):
    """Flatten cloth over the body's nipple poles (from chen.py)."""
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


def smooth_all(o, iterations=4, factor=0.5, keep_boundary=True):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    sel = [v for v in bm.verts if not (keep_boundary and v.is_boundary)]
    for _ in range(iterations):
        bmesh.ops.smooth_vert(bm, verts=sel, factor=factor, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.to_mesh(o.data)
    bm.free()


def clear_custom_normals(o):
    activate(o)
    try:
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
    except RuntimeError:
        pass
    bpy.ops.object.shade_smooth()


def new_obj(name, bm):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    return o


def weight_all(o, bone, w=1.0):
    g = o.vertex_groups.get(bone) or o.vertex_groups.new(name=bone)
    g.add([v.index for v in o.data.vertices], w, "REPLACE")


def apply_mods(o):
    activate(o)
    for m in list(o.modifiers):
        if m.type != "ARMATURE":
            bpy.ops.object.modifier_apply(modifier=m.name)


def smoothstep(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------------------------------------ Person
class Person:
    """One MPFB human plus its parts. parts: list of (object, [tile per material index], uv_mode, slot)."""

    def __init__(self, name):
        self.name = name
        self.parts = []
        self.tiles = {}
        self.meta = {}

    def tile(self, key, **spec):
        if key not in self.tiles:
            self.tiles[key] = spec
        return key

    def add(self, o, tiles, uv="keep", slot=0, bind=True):
        if bind:
            self.bind(o)
        self.parts.append((o, tiles if isinstance(tiles, (list, tuple)) else [tiles], uv, slot))
        return o

    def bind(self, o):
        if not any(m.type == "ARMATURE" for m in o.modifiers):
            m = o.modifiers.new("Armature", "ARMATURE")
            m.object = self.rig
        o.parent = self.rig


JAW_UNIT = "mouth-open"  # MakeHuman CC0 expression unit (as chen.py's 'jaw')


def capture_jaw(P, human):
    """The mouth opened (the shout on 30 May: the crowd's mouths open on the slogan). Index-based targets only load
    on the full base mesh, and the body is culled and joined later, so: load the unit now, keep its offsets by
    original vertex index (an 'origidx' attribute that survives the cull), and drop the key; finalize() rebuilds it
    as a shape key named 'jaw' on the joined mesh."""
    P.jaw = {}
    path = os.path.join(TROOT, "expression/units/asian", JAW_UNIT + ".target.gz")
    if not os.path.exists(path):
        return
    n = len(human.data.vertices)
    at = human.data.attributes.new("origidx", "INT", "POINT")
    at.data.foreach_set("value", list(range(n)))
    base = [v.co.copy() for v in human.data.vertices]
    activate(human)
    human.shape_key_add(name="Basis", from_mix=False)
    TS.load_target(human, path, weight=1.0)
    kb = [k for k in human.data.shape_keys.key_blocks if k.name != "Basis"][-1]
    for i in range(n):
        d = kb.data[i].co - base[i]
        if d.length > 1e-5:
            P.jaw[i] = d.copy()
    bpy.ops.object.shape_key_remove(all=True, apply_mix=False)
    for i, v in enumerate(human.data.vertices):
        v.co = base[i]


def mouth_cavity(P):
    """A dark inside to the mouth, so an open mouth shows a mouth and not the street through the head: a small
    flattened ball behind the lips, rigid on the head (hidden inside the closed mouth)."""
    if not P.jaw:
        return
    mw = P.human.matrix_world
    at = P.human.data.attributes.get("origidx")
    if not at:
        return
    idx = [0] * len(P.human.data.vertices)
    at.data.foreach_get("value", idx)  # (the base mesh's helper geometry is gone by now: map by original index)
    big = 0.35 * max(x.length for x in P.jaw.values())
    pts = [mw @ v.co for v, oi in zip(P.human.data.vertices, idx) if oi in P.jaw and P.jaw[oi].length > big]
    if not pts:
        return
    c = sum(pts, Vector()) / len(pts)
    P.tile("mouthin", kind="color", color="#1a0c0a", noise=0.02, size=16, grain=8, slot=0, stripes=None, slant=1.0)
    knob(P, (c.x, c.y + 0.016, c.z + 0.012), 0.02, "mouthin", slot=0, name="MouthIn", scale=(1.1, 0.8, 0.75), segs=10)


def build_human(P, macros, race, identity=(), skin=None, eyebrows="eyebrow001", hair_mhclo=None):
    """Macros + identity targets, game_engine rig, eyes, brows, lashes (and optionally an MH hair mesh)."""
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    d = TS.get_default_macro_info_dict()
    d.update(macros)
    d["race"] = race
    human = HS.create_human(macro_detail_dict=d, feet_on_ground=True, scale=0.1)
    # the cast's own targets, then a face of this person's own (seeded by name): ~20 targets, asymmetry,
    # and a resting expression (relaxed lids)
    P.seed = zlib.crc32(P.name.encode()) & 0xFFFF
    rkey = "asian" if race.get("asian", 0) >= 0.5 else "caucasian"
    gen = PF.identity(P.seed, rkey, macros.get("age", 0.5), macros.get("weight", 0.5), exclude=P.meta.get("face_exclude", ()))
    # the body under the clothes is culled and never seen: a flat chest lets cloth hang like cloth (a
    # muscular MakeHuman chest otherwise shows through any garment that keeps its clearance)
    if macros.get("gender", 1.0) > 0.5:
        gen = gen + [("torso/torso-muscle-pectoral-decr", 1.0)]
    else:
        gen = gen + [("breast/breast-point-decr", 0.7)]
    for rel, w in list(identity) + gen:
        path = os.path.join(TROOT, rel + ".target.gz")
        if os.path.exists(path):
            TS.load_target(human, path, weight=w)
    P.identity = list(identity) + gen
    TS.bake_targets(human)
    if human.data.shape_keys:
        activate(human)
        bpy.ops.object.shape_key_remove(all=True, apply_mix=True)
    capture_jaw(P, human)
    rig = HS.add_builtin_rig(human, "game_engine")
    P.rig, P.human = rig, human
    P.eyeL, P.eyeR = group_center(human, "joint-l-eye"), group_center(human, "joint-r-eye")
    eyes = HS.add_mhclo_asset(os.path.join(MH, "eyes/high-poly/high-poly.mhclo"), human, asset_type="Eyes", subdiv_levels=0, material_type="NONE")
    brows = HS.add_mhclo_asset(os.path.join(MH, f"eyebrows/{eyebrows}/{eyebrows}.mhclo"), human, asset_type="Eyebrows", subdiv_levels=0, material_type="NONE")
    lashes = HS.add_mhclo_asset(os.path.join(MH, "eyelashes/eyelashes02/eyelashes02.mhclo"), human, asset_type="Eyelashes", subdiv_levels=0, material_type="NONE")
    hair = None
    if hair_mhclo:
        hair = HS.add_mhclo_asset(os.path.join(MH, hair_mhclo), human, asset_type="Hair", subdiv_levels=0, material_type="NONE")
    for o in (human, eyes, brows, lashes) + ((hair,) if hair else ()):
        for m in list(o.modifiers):
            if m.type == "SUBSURF":
                o.modifiers.remove(m)
    P.eyes, P.brows, P.lashes, P.mh_hair = eyes, brows, lashes, hair
    # landmarks
    P.neck_base = group_center(human, "joint-neck").z
    P.pelvis_top = group_center(human, "joint-pelvis").z
    P.ankle_z = (group_center(human, "joint-l-ankle").z + group_center(human, "joint-r-ankle").z) / 2
    P.knee_z = (group_center(human, "joint-l-knee").z + group_center(human, "joint-r-knee").z) / 2
    P.collar_top = P.neck_base + 0.028
    P.mouth = group_center(human, "joint-mouth")
    ng = human.vertex_groups.get("nipple")
    P.nipples = []
    if ng:
        mwh = human.matrix_world
        for sgn in (1, -1):
            pts = [mwh @ v.co for v in human.data.vertices if (mwh @ v.co).x * sgn > 0 and any(x.group == ng.index and x.weight > 0.3 for x in v.groups)]
            if pts:
                P.nipples.append(sum(pts, Vector()) / len(pts))
    gi = human.vertex_groups["body"].index
    delete_verts(human, lambda v: any(g.group == gi and g.weight > 0.5 for g in v.groups))  # drop helpers
    P.bones = {b.name for b in rig.data.bones}
    P.dom = dominant_groups(human, P.bones)
    # the body under the clothes is culled, but every garment is cut from it: straighten its chest first, so
    # the cloth comes out without a bust and no skin is left to poke through where the cloth was pulled in
    if P.meta.get("chest", 1.0) * float(os.environ.get("PEOPLE_CHEST", "1")) > 0:
        straighten_chest(human, P, P.meta.get("chest", 1.0) * float(os.environ.get("PEOPLE_CHEST", "1")))
    eye_bones(P)
    # skin tile from a MakeHuman texture with an optional tone change
    male = macros.get("gender", 1.0) > 0.5
    P.face = dict(seed=P.seed, age=macros.get("age", 0.5), stubble=skin.get("stubble", 0.55 if male and macros.get("age", 0.5) > 0.45 else 0.0),
                  iris=skin.get("iris", (0.17, 0.10, 0.065)), under=skin.get("under", 1.0))  # under: how dark the under-eye is painted
    P.tile("skin", kind="image", path=skin["path"], size=1024, tone=skin.get("tone"), sat=skin.get("sat", 0.95))
    P.tile("eyes", kind="image", path=os.path.join(MH, "eyes/materials/brown_eye.png") if skin.get("eye") is None else skin["eye"], size=256, rough=0.06)
    P.tile("brows", kind="image", path=os.path.join(MH, f"eyebrows/{eyebrows}/{eyebrows}.png"), size=256, tone=skin.get("brow_tone", "#211a15"), brows=True, rough=0.6)
    P.tile("lashes", kind="image", path=os.path.join(MH, "eyelashes/eyelashes02/eyelashes02.png"), size=128, tone="#0d0b0a", recolor=True)
    P.add(eyes, "eyes", bind=False)
    P.add(brows, "brows", bind=False)
    # no lash cards: at street distance they read as black wire; the lash line is painted into the skin
    bpy.data.objects.remove(lashes)
    P.tiles.pop("lashes", None)
    mouth_cavity(P)
    return P


def eye_bones(P):
    rig, eyes = P.rig, P.eyes
    activate(rig)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = rig.data.edit_bones
    inv = rig.matrix_world.inverted()
    for name, c in (("eye_L", P.eyeL), ("eye_R", P.eyeR)):
        b = eb.new(name)
        b.head = inv @ c
        b.tail = inv @ (c + Vector((0, -0.03, 0)))
        b.parent = eb["head"]
    bpy.ops.object.mode_set(mode="OBJECT")
    for g in list(eyes.vertex_groups):
        eyes.vertex_groups.remove(g)
    gl, gr = eyes.vertex_groups.new(name="eye_L"), eyes.vertex_groups.new(name="eye_R")
    mw = eyes.matrix_world
    for v in eyes.data.vertices:
        (gl if (mw @ v.co).x > 0 else gr).add([v.index], 1.0, "REPLACE")
    P.bones |= {"eye_L", "eye_R"}


def head_bounds(P):
    mw = P.human.matrix_world
    pts = [mw @ v.co for v in P.human.data.vertices if (mw @ v.co).z > P.eyeL.z + 0.03]
    xs, ys, zs = [p.x for p in pts], [p.y for p in pts], [p.z for p in pts]
    return (min(xs), max(xs)), (min(ys), max(ys)), max(zs)


# ------------------------------------------------------------------------------------------------ garments
def copy_body(P, name):
    g = P.human.copy()
    g.data = P.human.data.copy()
    g.name = g.data.name = name
    bpy.context.collection.objects.link(g)
    if g.data.shape_keys:
        activate(g)
        bpy.ops.object.shape_key_remove(all=True, apply_mix=False)
    for m in list(g.modifiers):
        if m.type != "ARMATURE":
            g.modifiers.remove(m)
    return g


def arm_t(P, v, bone):
    """0 at the bone's head, 1 at its tail (rest), for a vertex in world space."""
    b = P.rig.data.bones[bone]
    h, t = P.rig.matrix_world @ b.head_local, P.rig.matrix_world @ b.tail_local
    d = t - h
    return (v - h).dot(d) / d.length_squared


def on_arm(P, p, t0=0.0, r=0.085):
    """Is a world point on the upper arm beyond the fraction t0 of the bone (0 = the shoulder joint), within r
    of its axis? The side is the one whose upper arm is on the point's side of the body."""
    for bone in ("upperarm_l", "upperarm_r"):
        b = P.rig.data.bones[bone]
        h, t = P.rig.matrix_world @ b.head_local, P.rig.matrix_world @ b.tail_local
        if (h.x > 0) != (p.x > 0):
            continue
        d = t - h
        s = (p - h).dot(d) / d.length_squared
        return s > t0 and (p - (h + d * s)).length < r
    return False


def relax_armholes(g, P, iters=24):
    """The armholes of a sleeveless garment, cut along mesh edges, zigzag by a centimetre or two and read as
    torn: smooth each open loop above the hem and below the neck along itself."""
    mw = g.matrix_world
    bm = bmesh.new()
    bm.from_mesh(g.data)
    loop = set()
    for e in bm.edges:
        if e.is_boundary:
            for v in e.verts:
                p = mw @ v.co
                if P.pelvis_top + 0.05 < p.z < P.neck_base - 0.035 and abs(p.x) > 0.06:
                    loop.add(v)
    for _ in range(iters):
        new = {}
        for v in loop:
            nb = [e.other_vert(v) for e in v.link_edges if e.is_boundary and e.other_vert(v) in loop]
            if len(nb) == 2:
                new[v] = (v.co * 2 + nb[0].co + nb[1].co) / 4
        for v, c in new.items():
            v.co = c
    bm.to_mesh(g.data)
    bm.free()
    return len(loop)


def cut(P, name, keep, offset, tile, slot, iron_groups=("nipple", "nippleTip"), decimate=0.55, flatten=None, smooth=0, drape=None, chest=0.0):
    """A garment cut from the body: keep(dom_group, world_pos) -> bool, offset(world_pos, dom) -> metres."""
    g = copy_body(P, name)
    dom = P.dom
    mw = g.matrix_world
    delete_verts(g, lambda v: keep(dom[v.index], mw @ v.co, v.index))
    gdom = dominant_groups(g, P.bones)
    chest_rigid(g, P)
    for v in g.data.vertices:
        v.co += v.normal * offset(mw @ v.co, gdom[v.index])
    if flatten:
        flatten(g)
    if iron_groups:
        iron(g, groups=iron_groups)
    if smooth:  # cloth doesn't follow muscle relief: relax the shape...
        # ...then push anything that sank back out to its intended distance from the (smoothed) body, so a
        # garment never shrinks into the skin or the garment under it. Two rounds: a muscular chest needs it.
        bvh = body_bvh(P)
        for it, (n_it, fac) in enumerate(((smooth, 0.5), (max(4, smooth // 2), 0.4))):
            if it:
                iron(g, rings=6, iterations=20)
            smooth_all(g, iterations=n_it, factor=fac)
            for v in g.data.vertices:
                p = mw @ v.co
                loc, nrm, _, d = bvh.find_nearest(p)
                if loc is None:
                    continue
                want = offset(p, gdom[v.index])
                out = p - loc
                if out.dot(nrm) < 0:
                    out = -out
                if d < want:
                    v.co = mw.inverted() @ (loc + (out.normalized() if out.length > 1e-6 else nrm) * want)
    if drape:
        moved = drape_front(g, *drape)
        if moved:  # a soft fall, not columns: relax the draped verts front-to-back only
            bm = bmesh.new()
            bm.from_mesh(g.data)
            bm.verts.ensure_lookup_table()
            sel = [bm.verts[i] for i in moved if not bm.verts[i].is_boundary]
            sel = list({e.other_vert(v) for v in sel for e in v.link_edges} | set(sel))
            for _ in range(25):
                bmesh.ops.smooth_vert(bm, verts=sel, factor=0.6, use_axis_x=False, use_axis_y=True, use_axis_z=False)
            bm.to_mesh(g.data)
            bm.free()
    if chest:
        straighten_chest(g, P, chest)
    if iron_groups:
        membrane(g, getattr(P, "nipples", []))
    if decimate and decimate < 1:
        m = g.modifiers.new("D", "DECIMATE")
        m.ratio = decimate
        m.use_collapse_triangulate = True
        activate(g)
        bpy.ops.object.modifier_move_to_index(modifier="D", index=0)
        bpy.ops.object.modifier_apply(modifier="D")
    # keep armature modifier first in stack order (decimate applied already)
    clear_custom_normals(g)
    P.add(g, tile, slot=slot)
    return g


ARMS = ("upperarm", "lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky")  # everything else on the front of the torso is chest


def straighten_chest(g, P, amount, bin_w=0.01, half_w=0.17):
    """A coat seen from the side runs almost straight from below the collar to the belly: cloth cut from the
    body otherwise keeps the round of the chest, and in profile or raking sun every figure reads as having
    a bust. On the front of the torso, every point is pulled toward the straight line from the front of the
    upper chest to the front of the waist above and below it, out of its hollows as well as back from its
    rounds (amount: 1 = straight, 0 = as cut). Those two ends are measured in thin columns and smoothed
    across the chest, so neighbouring columns agree and no ridge is left between them; the moved verts are
    then relaxed front-to-back so the fall stays soft."""
    mw = g.matrix_world
    nm = mw.to_3x3()
    z_top, z_bot = P.neck_base - 0.07, P.pelvis_top + 0.1
    gdom = dominant_groups(g, P.bones)
    pts = []
    for v in g.data.vertices:
        p = mw @ v.co
        # the front half of the torso by position, not by facing: the underside of the chest faces down, and
        # it is exactly the hollow that has to be filled
        if not any(k in gdom[v.index] for k in ARMS) and abs(p.x) < half_w and p.y < -0.02 and (nm @ v.normal).y < 0.3 and z_bot - 0.02 < p.z < z_top + 0.02:
            pts.append((v, p))
    n = int(round(2 * half_w / bin_w)) + 1
    xb = [-half_w + k * bin_w for k in range(n)]

    def edge(z0):  # the front of the cloth at height z0, per column (the figure faces −y), gaps filled, smoothed
        ys = [None] * n
        for v, p in pts:
            if abs(p.z - z0) < 0.015:
                k = int(round((p.x + half_w) / bin_w))
                ys[k] = p.y if ys[k] is None else min(ys[k], p.y)
        known = [k for k in range(n) if ys[k] is not None]
        if not known:
            return None
        for k in range(n):
            if ys[k] is None:
                lo = max([q for q in known if q < k], default=None)
                hi = min([q for q in known if q > k], default=None)
                ys[k] = ys[hi] if lo is None else ys[lo] if hi is None else ys[lo] + (ys[hi] - ys[lo]) * (k - lo) / (hi - lo)
        for _ in range(3):
            ys = [(ys[max(0, k - 1)] + 2 * ys[k] + ys[min(n - 1, k + 1)]) / 4 for k in range(n)]
        return ys

    top, bot = edge(z_top), edge(z_bot)
    if top is None or bot is None:
        return []

    def at(arr, x):
        f = min(n - 1.0, max(0.0, (x + half_w) / bin_w))
        k = min(n - 2, int(f))
        return arr[k] + (arr[k + 1] - arr[k]) * (f - k)

    moved = []
    for v, p in pts:
        t = (z_top - p.z) / (z_top - z_bot)
        if not 0.0 < t < 1.0:
            continue
        line = at(top, p.x) + (at(bot, p.x) - at(top, p.x)) * t
        # eased in at the band's ends and toward the sides so there is no step
        w = amount * min(1.0, 4 * t, 4 * (1 - t)) * min(1.0, (half_w - abs(p.x)) / 0.05)
        if w > 0 and abs(line - p.y) > 1e-4:
            v.co = mw.inverted() @ Vector((p.x, p.y + (line - p.y) * w, p.z))
            moved.append(v.index)
    if moved:
        bm = bmesh.new()
        bm.from_mesh(g.data)
        bm.verts.ensure_lookup_table()
        sel = [bm.verts[i] for i in moved if not bm.verts[i].is_boundary]
        sel = list({e.other_vert(v) for v in sel for e in v.link_edges if not e.other_vert(v).is_boundary} | set(sel))
        # only a light pass: the cross-section is round, and a long front-to-back relax drags the straightened
        # front back toward the sides, which raised a new ridge over the nipples
        for _ in range(3):
            bmesh.ops.smooth_vert(bm, verts=sel, factor=0.5, use_axis_x=False, use_axis_y=True, use_axis_z=False)
        bm.to_mesh(g.data)
        bm.free()
    return moved


def membrane(g, centres, r=0.065, iterations=90):
    """Replace a disc of cloth round each nipple with a smooth membrane pinned at its rim: ironing alone
    leaves a crater with a raised ring, which reads as a mound under the sun."""
    if not centres:
        return
    mw = g.matrix_world
    bm = bmesh.new()
    bm.from_mesh(g.data)
    sel = [v for v in bm.verts if not v.is_boundary and any(((mw @ v.co) - c).length < r for c in centres)]
    for _ in range(iterations):
        bmesh.ops.smooth_vert(bm, verts=sel, factor=0.75, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.to_mesh(g.data)
    bm.free()


def chest_rigid(g, P):
    """Cloth over the chest follows the spine, not the arms: the skin's clavicle / upper-arm weights there
    make the cloth balloon into two mounds when the arms go back (hands behind the back) or swing."""
    names = {x.index: x.name for x in g.vertex_groups}
    arm = {i for i, n in names.items() if n.startswith(("clavicle_", "upperarm_"))}
    mw = g.matrix_world
    nb = P.neck_base
    for v in g.data.vertices:
        p = mw @ v.co
        if p.y > -0.02 or abs(p.x) > 0.14 or not (P.pelvis_top < p.z < nb - 0.04):
            continue
        k = min(1.0, max(0.0, (0.14 - abs(p.x)) / 0.05))  # fade toward the armpits
        ws = {x.group: x.weight for x in v.groups}
        a = sum(w for gi, w in ws.items() if gi in arm)
        if a <= 0:
            continue
        rest = sum(w for gi, w in ws.items() if gi not in arm and names[gi] in P.bones)
        for gi in arm:
            if gi in ws:
                g.vertex_groups[names[gi]].add([v.index], ws[gi] * (1 - k), "REPLACE")
        sp = g.vertex_groups.get("spine_03") or g.vertex_groups.new(name="spine_03")
        sp.add([v.index], ws.get(sp.index, 0.0) + a * k, "REPLACE")


_BVH = {}


def body_bvh(P):
    """BVH of a smoothed copy of the rest-pose body (before culling): what garment clearance is measured
    against, so the cloth keeps its ease without being pushed back out over nipples, navel or muscle."""
    if P.name not in _BVH:
        g = copy_body(P, "BodyProxy")
        iron(g, rings=10, iterations=60)
        smooth_all(g, iterations=60, factor=0.7, keep_boundary=False)  # only for clearance: shrinking is harmless
        me = g.data
        _BVH[P.name] = BVHTree.FromPolygons([g.matrix_world @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
        bpy.data.objects.remove(g)
    return _BVH[P.name]


def drape_front(g, z_top, z_bottom, bin_w=0.02):
    """Cloth falls straight down from the chest instead of tucking in under it: on the front of the torso,
    no vertex sits further back than the lowest point of the cloth above it in its column."""
    mw = g.matrix_world
    cols = {}
    moved = []
    for v in g.data.vertices:
        p = mw @ v.co
        if z_bottom < p.z < z_top + 0.1 and v.normal.y < -0.25 and abs(p.x) < 0.16:
            cols.setdefault(round(p.x / bin_w), []).append(v)
    for vs in cols.values():
        vs.sort(key=lambda v: -(mw @ v.co).z)
        front = None
        for v in vs:
            p = mw @ v.co
            if front is not None and p.z < z_top and p.y > front:
                v.co = mw.inverted() @ Vector((p.x, front, p.z))
                moved.append(v.index)
            front = p.y if front is None else min(front, p.y)
    return moved


def flatten_boundary(z_of, below=True, margin=0.03):
    """Snap open boundary loops near a height to that height (straight hems / collars)."""
    def f(g):
        bm = bmesh.new()
        bm.from_mesh(g.data)
        for e in bm.edges:
            if e.is_boundary:
                for v in e.verts:
                    z = z_of(v.co)
                    if z is None:
                        continue
                    if (below and v.co.z < z + margin) or (not below and v.co.z > z - margin):
                        v.co.z = z
        bm.to_mesh(g.data)
        bm.free()
    return f


def jacket(P, tile, slot=1, hem=-0.14, sleeve=1.0, puff=0.016, flare=0.04, collar=True, name="Jacket", vneck=None, hem_curve=0.0, ring=False, decimate=None, cap=0.0):
    """Upper garment cut from the body. hem: metres relative to the pelvis joint; sleeve: fraction of the
    forearm covered (1 = to the wrist); vneck: (depth below neck base, half width) opens a V at the front.
    cap (sleeveless only): how far down the upper arm the shoulders run, as a fraction of the bone (0 = cut at the joint)."""
    pt, nb, ct = P.pelvis_top, P.neck_base, P.collar_top

    def hem_z(x):
        return pt + hem + hem_curve * min(1.0, abs(x) / 0.18) ** 2

    def keep(gname, p, i):
        if gname in ("thigh_l", "thigh_r"):  # the sides of the hips above the hem: without them the hem has notches
            return p.z >= hem_z(p.x)
        if gname not in UPPER or p.z > ct:
            return False
        if sleeve < 0 and not collar and p.z > nb + 0.005:
            return False  # a waistcoat: a level neckline whatever bone the skin follows (the chest's ran up the neck in tongues)
        if gname == "neck_01":
            return p.z < ct if collar else p.z < nb + 0.005
        if sleeve < 0 and (gname in ("lowerarm_l", "lowerarm_r") or on_arm(P, p, t0=cap)):
            return False  # sleeveless (waistcoat): cut round the arm at the shoulder joint, or `cap` down it (by shape, not by weight group)
        if gname in ("lowerarm_l", "lowerarm_r") and arm_t(P, p, gname) > sleeve:
            return False
        if gname in ("pelvis", "spine_01", "spine_02") and p.z < hem_z(p.x):
            return False
        if vneck and p.y < -0.02 and p.z > nb - vneck[0]:
            dz = (p.z - (nb - vneck[0])) / vneck[0]
            if abs(p.x) < vneck[1] * min(1.0, dz + 0.15):
                return False
        return True

    def off(p, gname):
        fl = flare * min(1.0, max(0.0, (pt + 0.06 - p.z) / 0.14))
        if p.z > nb - 0.03:  # (a waistcoat 6 mm further out: at the same ease it and the gown cut through each other)
            return 0.006 + 0.008 * max(0.0, (nb - p.z) / 0.03) + (0.006 if sleeve < 0 else 0.0)
        if sleeve < 0 and gname in ("upperarm_l", "upperarm_r", "clavicle_l", "clavicle_r"):
            return min(puff, 0.022) + 0.004  # a waistcoat's shoulders: just over the gown, not standing off like a cape
        fold = sleeve_ease(arm_t(P, p, gname)) if sleeve > 0 and gname in ("lowerarm_l", "lowerarm_r") else 0.0
        return puff + 0.004 + fl + fold

    ct2 = ct if collar else nb + 0.005
    fl0 = flatten_boundary(lambda co: ct2 if co.z > ct2 - 0.03 and abs(co.y) < 0.2 else None, below=False)

    def fl(g):  # a straight collar, and a straight hem (and smooth armholes)
        fl0(g)
        snap_hem(g, P, hem_z)
        if sleeve < 0:
            relax_armholes(g, P)
    if vneck:
        def fl2(g, fl=fl):
            fl(g)
            bm = bmesh.new()
            bm.from_mesh(g.data)
            z0 = nb - vneck[0]
            for e in bm.edges:
                if e.is_boundary:
                    for v in e.verts:
                        if v.co.y < -0.02 and z0 - 0.01 < v.co.z < nb + 0.02 and abs(v.co.x) < vneck[1] * 1.4:
                            dz = (v.co.z - z0) / vneck[0]
                            v.co.x = math.copysign(max(0.004, vneck[1] * min(1.0, dz + 0.15)), v.co.x if abs(v.co.x) > 1e-4 else 1)
            bm.to_mesh(g.data)
            bm.free()
        fl = fl2
    # sleeveless garments keep full resolution: decimating them leaves ragged armholes
    dec = decimate if decimate is not None else (1.0 if sleeve < 0 else 0.55)
    g = cut(P, name, keep, off, tile, slot, flatten=fl, smooth=P.meta.get("cloth_smooth", 8), drape=(nb - 0.08, pt - 0.1) if P.meta.get("drape") else None, decimate=dec,
            chest=P.meta.get("chest", 1.0) * float(os.environ.get("PEOPLE_CHEST", "1")))  # PEOPLE_CHEST=0: as cut (trials)
    snap_hem(g, P, hem_z)  # again: decimation can lift a few hem verts back off the line
    if sleeve > 0:
        snap_cuffs(g, P, sleeve)
    if ring:
        stand_collar(P, g, tile, slot)
    return g


HEM_GROUPS = ("pelvis", "spine_01", "spine_02", "thigh_l", "thigh_r")


def snap_hem(g, P, hem_z, margin=0.07):
    """Cut along mesh edges, a hem zigzags up and down by centimetres, and where it rides up the trousers or
    the hem skirt below no longer overlap it: the hem reads as torn. Snap every open edge of the torso (not
    the cuffs) that lies within `margin` of the hem line onto it, then even it out round the body."""
    mw = g.matrix_world
    inv = mw.inverted()
    gdom = dominant_groups(g, P.bones)
    bm = bmesh.new()
    bm.from_mesh(g.data)
    bm.verts.ensure_lookup_table()
    hem = set()
    for e in bm.edges:
        if e.is_boundary:
            for v in e.verts:
                p = mw @ v.co
                if gdom[v.index] in HEM_GROUPS and p.z < hem_z(p.x) + margin:
                    hem.add(v)
    for v in hem:
        p = mw @ v.co
        v.co = inv @ Vector((p.x, p.y, hem_z(p.x)))
    # the snapped loop keeps the zigzag in plan (in and out); relax it along the loop, in x and y only
    for _ in range(6):
        new = {}
        for v in hem:
            nb = [e.other_vert(v) for e in v.link_edges if e.is_boundary and e.other_vert(v) in hem]
            if len(nb) == 2:
                new[v] = (v.co + nb[0].co + nb[1].co) / 3
        for v, c in new.items():
            v.co.x, v.co.y = c.x, c.y
    bm.to_mesh(g.data)
    bm.free()


def snap_cuffs(g, P, sleeve):
    """The sleeve's open end, cut along mesh edges, came out ragged (small torn tags at the wrist: Jenny, "不完整"):
    move each cuff vertex along the forearm onto one plane across it, at the fraction `sleeve` of the bone."""
    if not 0 < sleeve < 1.05:
        return
    mw = g.matrix_world
    inv = mw.inverted()
    gdom = dominant_groups(g, P.bones)
    bm = bmesh.new()
    bm.from_mesh(g.data)
    bm.verts.ensure_lookup_table()
    for e in bm.edges:
        if not e.is_boundary:
            continue
        for v in e.verts:
            bone = gdom[v.index]
            if bone not in ("lowerarm_l", "lowerarm_r", "hand_l", "hand_r"):
                continue
            arm = "lowerarm_" + bone[-1]
            b = P.rig.data.bones[arm]
            h, t = P.rig.matrix_world @ b.head_local, P.rig.matrix_world @ b.tail_local
            p = mw @ v.co
            u = arm_t(P, p, arm)
            if sleeve - 0.08 < u < sleeve + 0.12:  # only the ring at the cuff (a wider window stretched thin faces back up the arm)
                v.co = inv @ (p + (t - h) * (min(sleeve, 1.0) - u))
    bm.to_mesh(g.data)
    bm.free()


def stand_collar(P, garment, tile, slot, height=0.032):
    """A stand collar ring sized to the neck, sitting on the garment's neckline (from chen.py)."""
    tw = garment.matrix_world
    pts = [(tw @ v.co) for v in garment.data.vertices if abs((tw @ v.co).x) < 0.03]
    neckline = max(p.z for p in pts)
    mw = P.human.matrix_world
    z = neckline + 0.02
    # the neck itself (not the jaw or the trapezius): only neck-dominant skin at that height
    band = [mw @ v.co for v in P.human.data.vertices if P.dom[v.index] == "neck_01" and abs((mw @ v.co).z - z) < 0.008]
    if len(band) < 6:
        return None
    xs, ys = [p.x for p in band], [p.y for p in band]
    cy = (min(ys) + max(ys)) / 2
    rx, ry = (max(xs) - min(xs)) / 2 + 0.006, (max(ys) - min(ys)) / 2 + 0.006
    bm = bmesh.new()
    rows = []
    segs = 32
    for zz, f in ((neckline - 0.03, 0.002), (neckline + 0.004, -0.001)):
        rows.append([bm.verts.new(((rx + f) * math.cos(a), cy + (ry + f) * math.sin(a), zz)) for a in (2 * math.pi * k / segs for k in range(segs))])
    for k in range(segs):
        bm.faces.new((rows[0][k], rows[0][(k + 1) % segs], rows[1][(k + 1) % segs], rows[1][k]))
    c = new_obj(garment.name + "Collar", bm)
    sol = c.modifiers.new("S", "SOLIDIFY")
    sol.thickness = 0.004
    apply_mods(c)
    bpy.ops.object.shade_smooth()
    weight_all(c, "neck_01")
    P.add(c, tile, uv="cyl", slot=slot)
    return c


def fitted_collar(P, garment, tile, slot, piping=None, name="GownCollar"):
    """A gown's stand collar (立领) fitted over its own neckline: at each height the band runs outside both the
    garment's cut edge and the neck (support functions round the neck's centre), so the toothed neckline of a
    garment cut from the body stays inside it. From just below the neck base to the collar top, the top drawn in
    to the neck; 3 mm cloth, rounded; a thin piping of another tile round the top edge."""
    nb, ct = P.neck_base, P.collar_top
    mw, gw = P.human.matrix_world, garment.matrix_world
    neck = [mw @ v.co for v in P.human.data.vertices if P.dom[v.index] == "neck_01"]
    cloth = [gw @ v.co for v in garment.data.vertices]
    band0 = [p for p in neck if abs(p.z - (nb + 0.012)) < 0.01]
    cx = sum(p.x for p in band0) / len(band0)
    cy = (min(p.y for p in band0) + max(p.y for p in band0)) / 2
    segs = 40
    zs = [nb - 0.006, nb + 0.006, ct - 0.008, ct + 0.006]
    rows_sup = []
    for k, z in enumerate(zs):
        nk = [p for p in neck if abs(p.z - z) < 0.008] or band0
        dirs, sn = section_support(nk, cx, cy, segs)
        gk = [p for p in cloth if abs(p.z - z) < 0.008 and math.hypot(p.x - cx, p.y - cy) < 0.11]
        sg = section_support(gk, cx, cy, segs)[1] if gk else sn
        ease = (0.006, 0.005, 0.004, 0.003)[k]                 # a little over the gown at the foot, close at the top
        rows_sup.append([max(sn[j] + 0.006, sg[j] + 0.002) + ease for j in range(segs)])
    for k in (2, 1, 0):  # never narrower lower down
        rows_sup[k] = [max(rows_sup[k][j], rows_sup[k + 1][j]) for j in range(segs)]
    rows_sup[3] = [min(rows_sup[3][j], rows_sup[2][j]) for j in range(segs)]  # the top drawn in, not flaring out
    # the foot dips at the front, where the gown's neckline is cut lowest, and rests on the cloth there
    zf = [zs[0] - 0.018 * max(0.0, -d.y) ** 1.5 for d in dirs]
    near = [p for p in cloth + neck if p.z < zs[1] and p.z > zs[0] - 0.035 and math.hypot(p.x - cx, p.y - cy) < 0.13]
    for j, d in enumerate(dirs):
        best = rows_sup[0][j] - 0.010
        for p in near:
            if abs(p.z - zf[j]) < 0.008:
                q = Vector((p.x - cx, p.y - cy, 0))
                if q.length > 1e-6 and q.normalized().dot(d) > 0.97:
                    best = max(best, q.dot(d) + 0.002)
        rows_sup[0][j] = max(rows_sup[0][j] - 0.004, best + 0.004)
    bm = bmesh.new()
    rows = [[bm.verts.new((cx + rows_sup[k][j] * d.x, cy + rows_sup[k][j] * d.y, zf[j] if k == 0 else z)) for j, d in enumerate(dirs)] for k, z in enumerate(zs)]
    for a_, b_ in zip(rows, rows[1:]):
        for j in range(segs):
            bm.faces.new((a_[j], a_[(j + 1) % segs], b_[(j + 1) % segs], b_[j]))
    c = new_obj(name, bm)
    sol = c.modifiers.new("S", "SOLIDIFY")
    sol.thickness = 0.003
    sol.offset = 1
    sub = c.modifiers.new("Sub", "SUBSURF")
    sub.levels = 1
    apply_mods(c)
    bpy.ops.object.shade_smooth()
    weight_all(c, "neck_01")
    foot = [v.index for v in c.data.vertices if (c.matrix_world @ v.co).z < nb + 0.002]
    if foot and "spine_03" in P.bones:  # the foot lies on the gown: half on the chest, so the join holds when the head turns
        c.vertex_groups["neck_01"].add(foot, 0.5, "REPLACE")
        (c.vertex_groups.get("spine_03") or c.vertex_groups.new(name="spine_03")).add(foot, 0.5, "REPLACE")
    P.add(c, tile, uv="cyl", slot=slot)
    if piping:
        bm = bmesh.new()
        top = rows_sup[3]
        pr = [[bm.verts.new((cx + (top[j] + 0.0035) * d.x, cy + (top[j] + 0.0035) * d.y, z)) for j, d in enumerate(dirs)] for z in (zs[3] - 0.007, zs[3] + 0.0015)]
        for j in range(segs):
            bm.faces.new((pr[0][j], pr[0][(j + 1) % segs], pr[1][(j + 1) % segs], pr[1][j]))
        t = new_obj(name + "Piping", bm)
        sol = t.modifiers.new("S", "SOLIDIFY")
        sol.thickness = 0.0025
        apply_mods(t)
        bpy.ops.object.shade_smooth()
        weight_all(t, "neck_01")
        P.add(t, piping, uv="cyl", slot=slot)
    return c


def surface_ribbon(P, garment, path_pts, width, tile, slot, lift=0.003, name="Ribbon", bone=None, surface_vertices=None):
    """A narrow strip laid on a garment's surface along a polyline (the 大襟 overlap edge, lapels, a tie).
    Weights are copied from the nearest garment vertex so it moves with the cloth."""
    me = garment.data
    mw = garment.matrix_world
    kd_pts = [mw @ v.co for v in me.vertices]
    allowed = surface_vertices if surface_vertices is not None else range(len(kd_pts))
    if surface_vertices is None:
        bvh = BVHTree.FromObject(garment, bpy.context.evaluated_depsgraph_get())
    else:
        polys = [tuple(p.vertices) for p in me.polygons if all(i in allowed for i in p.vertices)]
        bvh = BVHTree.FromPolygons(kd_pts, polys)
    from mathutils.kdtree import KDTree
    kd = KDTree(len(allowed))
    for i in allowed:
        kd.insert(kd_pts[i], i)
    kd.balance()
    # resample the path densely
    pts = []
    for a, b in zip(path_pts, path_pts[1:]):
        a, b = Vector(a), Vector(b)
        n = max(1, int((b - a).length / 0.012))
        pts += [a.lerp(b, k / n) for k in range(n)]
    pts.append(Vector(path_pts[-1]))
    bm = bmesh.new()
    rows = []
    src = []
    for i, p in enumerate(pts):
        loc, nrm, _, _ = bvh.find_nearest(p)
        if loc is None:
            continue
        nrm = nrm.normalized()
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        s = nrm.cross(t).normalized() * (width / 2)
        c = loc + nrm * lift
        rows.append((bm.verts.new(c - s), bm.verts.new(c + s)))
        src.append(kd.find(loc)[1])
    for (a0, b0), (a1, b1) in zip(rows, rows[1:]):
        bm.faces.new((a0, b0, b1, a1))
    o = new_obj(name, bm)
    # copy weights
    names = {g.index: g.name for g in garment.vertex_groups}
    for k, vi in enumerate(src):
        for g in me.vertices[vi].groups:
            nm = names[g.group]
            if nm in P.bones:
                vg = o.vertex_groups.get(nm) or o.vertex_groups.new(name=nm)
                vg.add([2 * k, 2 * k + 1], g.weight, "REPLACE")
    if bone:
        for vg in list(o.vertex_groups):
            o.vertex_groups.remove(vg)
        weight_all(o, bone)
    P.add(o, tile, uv="flat", slot=slot)
    return o


def dajin(P, garment, tile, slot):
    """The side-fastening 大襟 edge: from the collar's centre front across the chest to the right armpit,
    then down the right side seam to the hem. (+X is his left, so his right is -X.)"""
    tw = garment.matrix_world
    # The outstretched rest-pose sleeves used to attract the side seam and its weights.
    dom = dominant_groups(garment, P.bones)
    torso = {v.index for v in garment.data.vertices if not (dom[v.index] or "").startswith(ARMS)}
    vs = [tw @ garment.data.vertices[i].co for i in torso]
    nb = P.neck_base
    front_y = lambda z, x: min((p.y for p in vs if abs(p.z - z) < 0.015 and abs(p.x - x) < 0.02), default=-0.1)
    hem = min(p.z for p in vs if abs(p.x + 0.12) < 0.04)
    path = []
    for k in range(9):
        t = k / 8
        x = -0.17 * smoothstep(t) * 0.95
        z = nb - 0.005 - 0.11 * t ** 1.4
        path.append((x, front_y(z, x) - 0.01, z))
    side = [p for p in vs if p.x < -0.12]
    sx = min(p.x for p in side) if side else -0.17
    for k in range(1, 7):
        z = path[-1][2] - (path[-1][2] - hem - 0.02) * k / 6
        row = [p for p in vs if abs(p.z - z) < 0.012 and p.x < -0.1]
        if not row:
            continue
        p = min(row, key=lambda q: q.x)
        path.append((p.x + 0.01, p.y - 0.01, z))
    surface_ribbon(P, garment, path, 0.012, tile, slot, name=garment.name + "Dajin", surface_vertices=torso)


def trousers(P, tile, slot=2, hem=0.04, puff=0.026, ankle_tight=0.008, name="Trousers", waist=0.06, top_z=None):
    """Loose cotton trousers cut from the legs; hem: metres above the ankle joint (0.04 = to the ankle,
    0.25 = rolled to mid-calf)."""
    pt, az = P.pelvis_top, P.ankle_z
    knee_z = P.knee_z

    zt = pt + waist if top_z is None else top_z

    def keep(gname, p, i):
        return gname in LEGS and az + hem < p.z < zt

    def off(p, gname):
        top = min(1.0, max(0.0, (p.z - (pt - 0.14)) / 0.1))  # tuck the waist in under the jacket
        if p.z > knee_z:
            return puff - (puff - 0.01) * top
        return puff - ankle_tight * min(1.0, (knee_z - p.z) / 0.3)

    hz = az + hem + 0.005
    g = cut(P, name, keep, off, tile, slot, iron_groups=("genitals",), flatten=flatten_boundary(lambda co: hz if co.z < hz + 0.04 else None))
    return g


def skirt(P, tile, slot=2, top=-0.02, hem_z=0.3, flare_front=0.09, flare_side=0.05, thigh_follow=0.45, name="Skirt", segs=40, rows=9, measure=True,
          panels=0, leg_pad=0.03):
    """A lofted skirt (gown lower half or a woman's skirt) from just under the hip to hem_z. Its radius per
    angle is the support function of the body's cross-section (both legs) plus clearance, never narrowing
    downward. Lower rows follow the thighs partly so the hem moves with the legs instead of letting them
    pass through it.

    panels=K (long gowns, skirts): instead of following the thighs, the cloth hangs from K panel bones round
    the waist (skirt_0.., children of the pelvis) that people_anim swings out each frame just enough to clear
    the legs (with a lag, for follow-through): the way games rig long coats and skirts without cloth simulation.
    The front then drapes over the leading knee instead of creasing between the legs."""
    mw = P.human.matrix_world
    body = [(mw @ v.co, P.dom[v.index]) for v in P.human.data.vertices]
    z0 = P.pelvis_top + top
    cx = 0.0
    ys = [p.y for p, g in body if abs(p.z - z0) < 0.02]
    cy = (min(ys) + max(ys)) / 2
    dirs = [Vector((math.cos(2 * math.pi * k / segs), math.sin(2 * math.pi * k / segs), 0)) for k in range(segs)]
    prev = None
    ring_pts = []
    for r in range(rows):
        t = r / (rows - 1)
        z = z0 + (hem_z - z0) * t
        pts = [Vector((p.x - cx, p.y - cy, 0)) for p, g in body if abs(p.z - z) < 0.025 and g in LEGS | FEET]
        if len(pts) < 20:  # below the leg data: reuse the row above
            sup = prev
        else:
            sup = [max(q.dot(d) for q in pts) for d in dirs]
        cur = []
        for k, d in enumerate(dirs):
            fb = abs(d.y)  # front/back
            clr = 0.016 + (flare_front * fb + flare_side * (1 - fb)) * smoothstep(t * 1.15)
            val = sup[k] + clr
            if prev is not None:
                val = max(val, ring_prev[k])
            cur.append(val)
        ring_prev = cur
        prev = sup
        ring_pts.append((z, cur))
    bm = bmesh.new()
    vrows = []
    for z, rr in ring_pts:
        vrows.append([bm.verts.new((cx + rr[k] * d.x, cy + rr[k] * d.y, z)) for k, d in enumerate(dirs)])
    for a, b in zip(vrows, vrows[1:]):
        for k in range(segs):
            bm.faces.new((a[k], a[(k + 1) % segs], b[(k + 1) % segs], b[k]))
    o = new_obj(name, bm)
    sm = o.modifiers.new("SM", "SMOOTH")
    sm.iterations = 2
    sm.factor = 0.4
    apply_mods(o)
    # weights: pelvis at the top; lower rows follow the thigh on their side, centre front/back split
    # weights: pelvis at the top; lower rows follow the leg on their side (thigh above the knee, calf
    # below it, so the hem moves with the shins), centre front/back split between both legs
    gp = o.vertex_groups.new(name="pelvis")
    if panels:
        _skirt_panels(P, o, gp, panels, cx, cy, z0, hem_z, ring_pts, segs, dirs, leg_pad)
        activate(o)
        bpy.ops.object.shade_smooth()
        P.add(o, tile, uv="cyl", slot=slot)
        if measure:
            P.meta["skirt"] = o.name
        return o
    G = {n: o.vertex_groups.new(name=n) for n in ("thigh_l", "thigh_r", "calf_l", "calf_r")}
    kz = P.knee_z
    for v in o.data.vertices:
        t = min(1.0, max(0.0, (z0 - v.co.z) / (z0 - hem_z)))
        fol = thigh_follow * smoothstep(t * 1.3)
        side = min(1.0, max(-1.0, v.co.x / 0.06))  # +1 left, -1 right
        c = smoothstep((kz + 0.08 - v.co.z) / 0.16)  # 0 above the knee, 1 below
        gp.add([v.index], 1.0 - fol, "REPLACE")
        for sd, w in (("l", fol * (0.5 + 0.5 * side)), ("r", fol * (0.5 - 0.5 * side))):
            if w * (1 - c) > 1e-3:
                G["thigh_" + sd].add([v.index], w * (1 - c), "REPLACE")
            if w * c > 1e-3:
                G["calf_" + sd].add([v.index], w * c, "REPLACE")
    activate(o)
    bpy.ops.object.shade_smooth()
    P.add(o, tile, uv="cyl", slot=slot)
    if measure:
        P.meta["skirt"] = o.name
    return o


def _skirt_panels(P, o, gp, K, cx, cy, z0, hem_z, ring_pts, segs, dirs, leg_pad):
    """Panel bones + weights for skirt(panels=K), and what people_anim needs to swing them (P.meta).
    Each panel is two segments: skirt_k from the waist (pivot on the skirt's axis) to knee height on the cloth,
    and skirt_k_lo from there to the hem, so the cloth can be pushed out by the thigh and still hang from the
    knee instead of flaring like a cone."""
    step = segs // K
    rings = [(z, [rr[(k * step) % segs] for k in range(K)]) for z, rr in ring_pts]

    def ring_r(k, z):
        zz = max(min(z, rings[0][0]), rings[-1][0])
        for (za, ra), (zb, rb) in zip(rings, rings[1:]):
            if zb <= zz <= za:
                w = (za - zz) / max(za - zb, 1e-6)
                return ra[k] * (1 - w) + rb[k] * w
        return rings[-1][1][k]
    zk = min(P.knee_z + 0.03, hem_z + 0.6 * (z0 - hem_z))
    band = min(0.06, 0.4 * (zk - hem_z))
    bones = []
    for k in range(K):
        a = 2 * math.pi * k / K
        d = Vector((math.cos(a), math.sin(a), 0))
        rh, rm = ring_r(k, zk), ring_r(k, hem_z)
        hinge = (cx + d.x * rh, cy + d.y * rh, zk)
        bones.append((f"skirt_{k}", (cx, cy, z0), hinge, "pelvis"))
        bones.append((f"skirt_{k}_lo", hinge, (cx + d.x * rm, cy + d.y * rm, hem_z), f"skirt_{k}"))
    add_bones(P, bones)
    GU = [o.vertex_groups.new(name=f"skirt_{k}") for k in range(K)]
    GL = [o.vertex_groups.new(name=f"skirt_{k}_lo") for k in range(K)]
    for v in o.data.vertices:
        z = v.co.z
        if z >= zk + band:
            up = smoothstep((z0 - z) / (z0 - zk - band) * 2.0)
            lo = 0.0
        else:
            b = smoothstep((zk + band - z) / (2 * band))
            up, lo = 1.0 - b, b
        pel = 1.0 - up - lo
        ang = math.atan2(v.co.y - cy, v.co.x - cx) % (2 * math.pi)
        u = ang / (2 * math.pi) * K
        k0 = int(math.floor(u)) % K
        w1 = u - math.floor(u)
        w1 = w1 * w1 * (3 - 2 * w1)
        if pel > 1e-4:
            gp.add([v.index], pel, "REPLACE")
        for G, w in ((GU, up), (GL, lo)):
            if w * (1 - w1) > 1e-4:
                G[k0].add([v.index], w * (1 - w1), "REPLACE")
            if w * w1 > 1e-4:
                G[(k0 + 1) % K].add([v.index], w * w1, "REPLACE")
    # legs as capsules: samples along thigh / calf / foot with the leg's radius there (body + trousers + leg_pad)
    rig = P.rig
    mw = P.human.matrix_world
    body = [(mw @ v.co, P.dom[v.index]) for v in P.human.data.vertices]
    legs = {}
    for s_ in "lr":
        out = []
        for bn in (f"thigh_{s_}", f"calf_{s_}", f"foot_{s_}"):
            b = rig.data.bones[bn]
            h, tl = b.head_local, b.tail_local
            ax = tl - h
            L2 = ax.length_squared
            vs = [p for p, g in body if g == bn]
            n = 6 if bn != f"foot_{s_}" else 3
            for i in range(n + 1):
                t = i / n
                ds = sorted(((p - h) - ax * ((p - h).dot(ax) / L2)).length for p in vs if abs((p - h).dot(ax) / L2 - t) < 0.6 / n)
                rad = ds[int(len(ds) * 0.9)] if ds else 0.05
                out.append((bn, t, rad + leg_pad))
        legs[s_] = out
    P.meta["skirt_panels"] = dict(K=K, cx=cx, cy=cy, z0=z0, zk=zk, band=band, hem_z=hem_z, rings=rings, legs=legs)


def cull_under(P, under, over, reach=0.06, keep_fn=None):
    """Delete the part of a garment that another garment covers (a gown under a waistcoat). Cut from the
    same body with different ease, the two layers cross in places and the inner one shows through in
    patches; hidden cloth need not exist. A vertex is covered if the outer garment lies within `reach`
    along its normal, in front or behind (so the patches that poke through go too). One ring of margin
    is kept, so the cut edge stays tucked under the outer garment. keep_fn(world_pos) -> True keeps a vertex
    whatever (cloth that shows beyond the outer garment's edges: a gown's collar above a waistcoat)."""
    bvh = BVHTree.FromObject(over, bpy.context.evaluated_depsgraph_get())
    mw = under.matrix_world
    nm = mw.to_3x3()
    covered = set()
    for v in under.data.vertices:
        p, n = mw @ v.co, (nm @ v.normal).normalized()
        if keep_fn and keep_fn(p):
            continue
        if bvh.ray_cast(p, n, reach)[0] is not None or bvh.ray_cast(p, -n, reach)[0] is not None:
            covered.add(v.index)
    bm = bmesh.new()
    bm.from_mesh(under.data)
    bm.verts.ensure_lookup_table()
    keep = {v.index for v in bm.verts if v.index not in covered}
    keep |= {o.index for i in list(keep) for e in bm.verts[i].link_edges for o in e.verts}
    bm.free()
    delete_verts(under, lambda v: v.index in keep)
    return len(under.data.vertices)


def cull_body(P, keep_groups=(), keep_fn=None):
    """Delete the skin under the clothes, keeping head, hands, neck above the collar (+ keep_groups /
    keep_fn for bare feet, bare calves or forearms), plus two rings of margin."""
    human, dom = P.human, P.dom
    mw = human.matrix_world
    hands = {b for b in P.bones if any(k in b for k in ("hand", "thumb", "index", "middle", "ring", "pinky"))}
    keep = set()
    for v in human.data.vertices:
        g = dom[v.index]
        p = mw @ v.co
        if g == "head" or g in hands or (g == "neck_01" and p.z > P.collar_top - 0.012) or g in keep_groups or (keep_fn and keep_fn(g, p)):
            keep.add(v.index)
    bm = bmesh.new()
    bm.from_mesh(human.data)
    bm.verts.ensure_lookup_table()
    for _ in range(2):
        keep |= {o.index for i in keep for e in bm.verts[i].link_edges for o in e.verts}
    bm.free()
    delete_verts(human, lambda v: v.index in keep)
    P.dom = dominant_groups(human, P.bones)


# ------------------------------------------------------------------------------------------------ shoes
def shoes(P, tile_upper, tile_sole, tile_sock=None, slot=4, height=0.048, boot=0.0, sock_h=0.06, name="Shoes"):
    """A smooth last per foot (from chen.py's cloth shoe): cloth shoes, leather shoes, or boots (boot > 0
    raises a shaft up the calf)."""
    mw = P.human.matrix_world
    dom = dominant_groups(P.human, P.bones) if len(P.dom) != len(P.human.data.vertices) else P.dom
    made = []
    az = P.ankle_z
    for side in ("l", "r"):
        pts = [mw @ v.co for v in P.human.data.vertices if dom[v.index] in (f"foot_{side}", f"ball_{side}")]
        if not pts:
            pts = P.meta[f"foot_pts_{side}"]
        x0, x1 = min(p.x for p in pts), max(p.x for p in pts)
        y0, y1 = min(p.y for p in pts), max(p.y for p in pts)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        rx, ry, rz = (x1 - x0) / 2 + 0.007, (y1 - y0) / 2 + 0.006, height
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=10, radius=1.0)
        for v in bm.verts:
            x, y, z = v.co
            taper = 1.0 - 0.25 * max(0.0, -y) ** 2
            v.co = Vector((cx + x * rx * taper, cy + y * ry, max(0.0, 0.036 + z * rz * (0.75 if y < 0 else 1.0))))
        n_shoe = len(bm.faces)
        ax, ay = cx, cy + ry * 0.55
        rs = min(rx, 0.042)
        rows = []
        top = az + (boot if boot else sock_h)
        for z in (0.05, az + 0.02, top):
            rr = rs * (1.0 + (0.25 if boot and z > az + 0.03 else 0.0))
            rows.append([bm.verts.new((ax + rr * math.cos(a), ay + rr * 0.9 * math.sin(a), z)) for a in (2 * math.pi * k / 16 for k in range(16))])
        for r0, r1 in zip(rows, rows[1:]):
            for k in range(16):
                bm.faces.new((r0[k], r0[(k + 1) % 16], r1[(k + 1) % 16], r1[k]))
        o = new_obj(f"{name}_{side}", bm)
        tiles = [tile_upper, tile_sole, tile_sock or tile_upper]
        for poly in o.data.polygons:
            zs = [o.data.vertices[i].co.z for i in poly.vertices]
            if poly.index >= n_shoe:
                poly.material_index = 0 if boot else 2
            elif max(zs) < 0.012:
                poly.material_index = 1
        gf, gb, gc = o.vertex_groups.new(name=f"foot_{side}"), o.vertex_groups.new(name=f"ball_{side}"), o.vertex_groups.new(name=f"calf_{side}")
        split = cy - ry * 0.35
        for v in o.data.vertices:
            if v.co.z > az + 0.01:
                gc.add([v.index], 1.0, "REPLACE")
            elif v.co.y < split:
                gb.add([v.index], 1.0, "REPLACE")
            else:
                gf.add([v.index], 1.0, "REPLACE")
        activate(o)
        bpy.ops.object.shade_smooth()
        P.add(o, tiles, uv="flat", slot=0)
        made.append(o)
    return made


def remember_feet(P):
    mw = P.human.matrix_world
    for side in ("l", "r"):
        P.meta[f"foot_pts_{side}"] = [mw @ v.co for v in P.human.data.vertices if P.dom[v.index] in (f"foot_{side}", f"ball_{side}")]


def sandals(P, tile_sole, tile_strap):
    """Straw sandals (草鞋) on bare feet: a sole slab plus two straps over the instep."""
    made = []
    for side in ("l", "r"):
        pts = P.meta[f"foot_pts_{side}"]
        x0, x1 = min(p.x for p in pts), max(p.x for p in pts)
        y0, y1 = min(p.y for p in pts), max(p.y for p in pts)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        bm = bmesh.new()
        segs = 18
        ring = [(cx + ((x1 - x0) / 2 + 0.008) * math.cos(a) * (1 - 0.15 * max(0, -math.sin(a))), cy + ((y1 - y0) / 2 + 0.01) * math.sin(a)) for a in (2 * math.pi * k / segs for k in range(segs))]
        bot = [bm.verts.new((x, y, 0.0)) for x, y in ring]
        topv = [bm.verts.new((x, y, 0.014)) for x, y in ring]
        bm.faces.new(bot[::-1])
        bm.faces.new(topv)
        for k in range(segs):
            bm.faces.new((bot[k], bot[(k + 1) % segs], topv[(k + 1) % segs], topv[k]))
        n_sole = len(bm.faces)
        # straps: arcs over the foot at two y positions
        for yy, hh in ((cy - (y1 - y0) * 0.18, 0.05), (cy + (y1 - y0) * 0.12, 0.075)):
            row = [p for p in pts if abs(p.y - yy) < 0.015]
            if not row:
                continue
            top_z = max(p.z for p in row) + 0.004
            xa, xb = min(p.x for p in row) - 0.004, max(p.x for p in row) + 0.004
            arc = []
            for k in range(9):
                a = math.pi * k / 8
                arc.append(((xa + xb) / 2 - (xb - xa) / 2 * math.cos(a), yy, 0.012 + (top_z - 0.012) * math.sin(a) ** 0.6))
            va = [bm.verts.new((x, y - 0.008, z)) for x, y, z in arc]
            vb = [bm.verts.new((x, y + 0.008, z)) for x, y, z in arc]
            for k in range(8):
                bm.faces.new((va[k], va[k + 1], vb[k + 1], vb[k]))
        o = new_obj(f"Sandal_{side}", bm)
        for poly in o.data.polygons:
            poly.material_index = 0 if poly.index < n_sole else 1
        gf, gb = o.vertex_groups.new(name=f"foot_{side}"), o.vertex_groups.new(name=f"ball_{side}")
        split = cy - (y1 - y0) * 0.17
        for v in o.data.vertices:
            (gb if v.co.y < split else gf).add([v.index], 1.0, "REPLACE")
        P.add(o, [tile_sole, tile_strap], uv="flat")
        made.append(o)
    return made


# ------------------------------------------------------------------------------------------------ head: hair, beard, hats
def head_rim(P, z_front, tilt, segs=48, pad=0.004):
    """Radius of the head per angle on a plane tipped back (front at z_front, back `tilt` lower)."""
    mw = P.human.matrix_world
    pts = [mw @ v.co for v in P.human.data.vertices if P.dom[v.index] == "head"]
    (x0, x1), (y0, y1), top = head_bounds(P)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    zr = lambda y: z_front + (y - y0) / (y1 - y0) * (-tilt)
    rim = []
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
        rim.append(best + pad)
    for k in range(segs):
        if rim[k] < 0.03:
            rim[k] = max(rim[(k - 1) % segs], rim[(k + 1) % segs], 0.08)
    return dict(rim=rim, cx=cx, cy=cy, zr=zr, top=top, y0=y0, y1=y1, segs=segs, pts=pts)


def loft_hat(P, R, profile, tile, slot=3, name="Hat", top_cap=True, crown_lift=None):
    """Hat body as rings over the head rim. profile: list of (dz above rim, radial grow) rows; the last row
    is closed with a cap. crown_lift(angle) can push rows up by angle (front-peaked turban)."""
    segs = R["segs"]
    bm = bmesh.new()
    rows = []
    for row_spec in profile:
        dz, grow = row_spec[0], row_spec[1]
        sc = row_spec[2] if len(row_spec) > 2 else 1.0
        row = []
        for k in range(segs):
            a = 2 * math.pi * k / segs
            r = R["rim"][k] * sc + grow
            x, y = R["cx"] + r * math.cos(a), R["cy"] + r * math.sin(a)
            lift = crown_lift(a, dz) if crown_lift else 0.0
            row.append(bm.verts.new((x, y, R["zr"](y) + dz + lift)))
        rows.append(row)
    for r0, r1 in zip(rows, rows[1:]):
        for k in range(segs):
            bm.faces.new((r0[k], r0[(k + 1) % segs], r1[(k + 1) % segs], r1[k]))
    if top_cap:
        last = rows[-1]
        cz = sum(v.co.z for v in last) / segs
        c0 = bm.verts.new((sum(v.co.x for v in last) / segs, sum(v.co.y for v in last) / segs, cz + 0.004))
        for k in range(segs):
            bm.faces.new((last[k], last[(k + 1) % segs], c0))
    o = new_obj(name, bm)
    activate(o)
    bpy.ops.object.shade_smooth()
    weight_all(o, "head")
    P.add(o, tile, uv="cyl", slot=slot)
    return o


def brim(P, R, z_at, width, droop, tile, slot=3, name="Brim", thickness=0.004, front_only=None):
    """A flat (or drooping) brim around the rim; front_only=(deg half-angle, depth) makes a visor."""
    segs = R["segs"]
    bm = bmesh.new()
    inner, outer = [], []
    ks = list(range(segs))
    if front_only:
        half, depth = front_only
        ks = [k for k in range(segs) if abs(((2 * math.pi * k / segs) + math.pi / 2 + math.pi) % (2 * math.pi) - math.pi) < math.radians(half)]
        ks.sort(key=lambda k: math.cos(2 * math.pi * k / segs))
    for k in ks:
        a = 2 * math.pi * k / segs
        r = R["rim"][k] + 0.004
        x, y = R["cx"] + r * math.cos(a), R["cy"] + r * math.sin(a)
        z = R["zr"](y) + z_at
        w = width if not front_only else front_only[1] * max(0.0, -math.sin(a)) ** 0.7
        inner.append(bm.verts.new((x, y, z)))
        outer.append(bm.verts.new((x + w * math.cos(a), y + w * math.sin(a), z - droop * (w / max(width, 1e-3)))))
    n = len(ks)
    for k in range(n if not front_only else n - 1):
        k1 = (k + 1) % n
        bm.faces.new((inner[k], inner[k1], outer[k1], outer[k]))
    o = new_obj(name, bm)
    s = o.modifiers.new("S", "SOLIDIFY")
    s.thickness = thickness
    apply_mods(o)
    bpy.ops.object.shade_smooth()
    weight_all(o, "head")
    P.add(o, tile, uv="cyl", slot=slot)
    return o


def knob(P, loc, r, tile, slot=3, name="Knob", bone="head", scale=(1, 1, 1), segs=10):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=max(4, segs // 2), radius=r)
    for v in bm.verts:
        v.co = Vector((v.co.x * scale[0], v.co.y * scale[1], v.co.z * scale[2])) + Vector(loc)
    o = new_obj(name, bm)
    activate(o)
    bpy.ops.object.shade_smooth()
    weight_all(o, bone)
    P.add(o, tile, uv="flat", slot=slot)
    return o


def hat_skullcap(P, tile, knot_tile):
    """瓜皮帽: a close six-panel skullcap following the skull, with a knotted button on top."""
    z_front = P.eyeL.z + 0.07
    R = head_rim(P, z_front, 0.03, pad=0.006)
    H = R["top"] - z_front + 0.008
    prof = [(0.0, 0.0, 1.0), (0.012, 0.002, 1.0)]
    for k in range(1, 7):
        phi = (k / 6) * math.pi / 2 * 0.96
        prof.append((0.012 + H * math.sin(phi), 0.002, math.cos(phi)))
    o = loft_hat(P, R, prof, tile, name="Skullcap")
    zt = max(v.co.z for v in o.data.vertices)
    knob(P, (R["cx"], R["cy"], zt + 0.004), 0.009, knot_tile, name="CapKnot")
    return o


def hat_cap(P, tile, visor_tile, badge_tile=None, band_h=0.04, soft=0.014, visor=0.05, name="Cap"):
    """Peaked cap (student / police / worker's soft cap): band on the head, soft crown, short visor."""
    z_front, tilt = P.eyeL.z + 0.042, 0.014
    R = head_rim(P, z_front, tilt)
    top = R["top"]
    crown = max(top - z_front, band_h) + 0.01
    prof = [(0.0, 0.0), (band_h, 0.006), (band_h + soft, soft)]
    prof += [(crown + 0.004, soft * 0.9), (crown + 0.010, soft * 0.2 - 0.03), (crown + 0.014, -0.06)]
    o = loft_hat(P, R, prof, tile, name=name)
    brim(P, R, 0.002, 0.05, 0.022, visor_tile, name=name + "Visor", thickness=0.003, front_only=(65, visor))
    if badge_tile:
        k = min(range(R["segs"]), key=lambda k: abs(math.sin(2 * math.pi * k / R["segs"]) + 1))
        a = 2 * math.pi * k / R["segs"]
        r = R["rim"][k] + 0.007
        x, y = R["cx"] + r * math.cos(a), R["cy"] + r * math.sin(a)
        knob(P, (x, y - 0.002, R["zr"](y) + band_h * 0.55), 0.008, badge_tile, name=name + "Badge", scale=(1, 0.45, 1))
    return o


def hat_boater(P, tile, band_tile):
    """Straw boater: flat crown, straight sides, flat brim, dark ribbon."""
    z_front, tilt = P.eyeL.z + 0.06, 0.012
    R = head_rim(P, z_front, tilt, pad=0.008)
    flat = [(0.0, 0.0), (0.075, 0.003)]
    o = loft_hat(P, R, flat, tile, name="Boater", top_cap=True)
    # ribbon band
    loft_hat(P, R, [(0.004, 0.0035), (0.03, 0.0045)], band_tile, name="BoaterBand", top_cap=False)
    brim(P, R, 0.002, 0.065, 0.0, tile, name="BoaterBrim", thickness=0.005)
    return o


def hat_fedora(P, tile, band_tile, name="Fedora"):
    """Soft felt or panama hat: pinched crown with a front dip, ribbon, brim snapped down in front."""
    z_front, tilt = P.eyeL.z + 0.055, 0.016
    R = head_rim(P, z_front, tilt, pad=0.008)
    top = R["top"]
    h = top - z_front + 0.04
    dip = lambda a, dz: -0.018 * max(0.0, -math.sin(a)) ** 2 * smoothstep(dz / h) - 0.012 * (abs(math.cos(a)) ** 3) * smoothstep((dz - 0.5 * h) / h)
    prof = [(0.0, 0.0), (h * 0.5, 0.004), (h * 0.85, -0.004), (h, -0.02), (h + 0.004, -0.05)]
    o = loft_hat(P, R, prof, tile, name=name, crown_lift=dip)
    loft_hat(P, R, [(0.004, 0.004), (0.028, 0.004)], band_tile, name=name + "Band", top_cap=False)
    brim(P, R, 0.003, 0.06, 0.012, tile, name=name + "Brim", thickness=0.005)
    return o


def hat_conical(P, tile, radius=0.27, apex_h=0.08, crown=0.12, back=0.0, dome=False):
    """斗笠: a shallow conical straw hat sitting on a small inner band. radius: brim; apex_h: how high the
    point rises above the crown; back: tipped back on the head (radians), as when it is pushed up off the brow."""
    z_front, tilt = P.eyeL.z + 0.07, 0.0
    R = head_rim(P, z_front, tilt, pad=0.01)
    segs = R["segs"]
    bm = bmesh.new()
    apex = bm.verts.new((R["cx"], R["cy"], R["top"] + apex_h))
    rows = []
    ring = [(crown, R["top"] + 0.02 - z_front), (radius, 0.0), (radius + 0.02, -0.014)]
    if dome:  # a rounded crown over the head, then a broad brim that falls away from it almost flat
        base = R["top"] + 0.015 - z_front
        ring = [(crown * math.sin(math.pi / 2 * f), base + (apex_h - 0.015) * math.cos(math.pi / 2 * f)) for f in (0.35, 0.65, 0.88, 1.0)]
        ring += [(crown + (radius - crown) * f, base - (base + 0.01) * f ** 0.8) for f in (0.35, 0.7, 1.0)]
        ring += [(radius + 0.015, -0.03)]
    for rr, dz in ring:
        rows.append([bm.verts.new((R["cx"] + rr * math.cos(2 * math.pi * k / segs), R["cy"] + rr * math.sin(2 * math.pi * k / segs), z_front + dz)) for k in range(segs)])
    for k in range(segs):
        bm.faces.new((apex, rows[0][k], rows[0][(k + 1) % segs]))
    for r0, r1 in zip(rows, rows[1:]):
        for k in range(segs):
            bm.faces.new((r0[k], r1[k], r1[(k + 1) % segs], r0[(k + 1) % segs]))
    if back:  # pivot round the back of the head band
        piv = Vector((R["cx"], R["cy"] + 0.09, z_front))
        rot = Matrix.Rotation(-back, 4, "X")
        for v in bm.verts:
            v.co = piv + (rot @ (v.co - piv))
    o = new_obj("StrawHat", bm)
    s = o.modifiers.new("S", "SOLIDIFY")
    s.thickness = 0.006
    apply_mods(o)
    bpy.ops.object.shade_smooth()
    weight_all(o, "head")
    P.add(o, tile, uv="cyl", slot=3)
    return o


def hat_turban(P, tile, size=1.0):
    """Sikh dastar: wrapped layers rising from the brow to a peak above the forehead, covering the top of
    the ears; diagonal wrap folds come from the tile's stripes (cylindrical UV). size > 1: a fuller, taller
    dastar (Bhag Singh's, as in his portrait)."""
    z_front, tilt = P.eyeL.z + 0.03, 0.05
    R = head_rim(P, z_front, tilt, pad=0.012)
    top = R["top"]
    h = (top - z_front + 0.055) * (1 + 0.6 * (size - 1))

    def lift(a, dz):  # front (-Y, sin a = -1) rises higher: the peaked front of the dastar
        front = max(0.0, -math.sin(a))
        return 0.03 * size * front ** 3 * smoothstep(dz / h)

    prof = [(0.0, 0.0)]
    for k in range(1, 9):
        t = k / 8
        grow = (0.012 + 0.016 * math.sin(t * math.pi * 0.8)) * size - 0.10 * t ** 3.2
        # a small step at each wrap layer
        prof.append((h * t, grow + (0.003 if k % 2 else 0.0)))
    o = loft_hat(P, R, prof, tile, name="Turban", crown_lift=lift)
    return o


def hair_shell(P, keys, color, tile_key, thick=0.0045, N=512, under_hat=None):
    """Close-cropped hair as a shell over the skull, from the head skin (chen.py). keys: hairline height by
    angle from the face ((radians, z offset from the eyes), ...). Alpha is rasterised into the shell's
    body-UV space (its own atlas tile), broken up by noise."""
    eye_z = P.eyeL.z
    (x0, x1), (y0, y1), top = head_bounds(P)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    keys = [(a, eye_z + z) for a, z in keys]

    def hairline(ang):
        for (a0, z0), (a1, z1) in zip(keys, keys[1:]):
            if a0 <= ang <= a1:
                return z0 + (z1 - z0) * smoothstep((ang - a0) / (a1 - a0))
        return keys[-1][1]

    def ang_of(p):
        return abs(math.atan2(p.x - cx, -(p.y - cy)))

    h = copy_body(P, "HairShell")
    mw = h.matrix_world
    ears = h.vertex_groups["ears"].index if "ears" in h.vertex_groups else -1
    head_gi = h.vertex_groups["head"].index

    def keep(v):
        p = mw @ v.co
        if any(g.group == ears and g.weight > 0.2 for g in v.groups):
            return False
        if not any(g.group == head_gi and g.weight > 0.3 for g in v.groups):
            return False
        if under_hat is not None and p.z > under_hat(p):
            return False
        return p.z > hairline(ang_of(p)) - 0.016

    delete_verts(h, keep)
    for v in h.data.vertices:
        p = mw @ v.co
        lift = min(1.0, max(0.0, (p.z - hairline(ang_of(p))) / 0.035))
        v.co += v.normal * (0.0015 + thick * lift)
    alpha = {}
    for v in h.data.vertices:
        p = mw @ v.co
        d = p.z - hairline(ang_of(p))
        alpha[v.index] = smoothstep((d + 0.014) / 0.02)
    clear_custom_normals(h)
    P.tile(tile_key, kind="raster", obj=h.name, alpha=alpha, color=color, size=N, noise=0.15, strands=True, rough=0.5)
    P.add(h, tile_key)
    return h


def beard(P, color, tile_key, full=True, N=512):
    """Full beard and moustache (Sikh constable), dressed close to the jaw: a shell over the lower face from
    the sideburns at the ears, along the cheekbone to the moustache, over the chin and under the jaw;
    the lips stay clear. Upper edge by angle round the head (like the hairline), soft alpha, strands."""
    eye_z = P.eyeL.z
    (x0, x1), (y0, y1), top = head_bounds(P)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    mouth = P.mouth
    # upper edge height by angle from the face (0 = front): moustache under the nose, cheek, sideburn
    keys = [(0.0, eye_z - 0.05), (0.35, eye_z - 0.045), (0.7, eye_z - 0.032), (1.1, eye_z - 0.012), (1.45, eye_z + 0.02), (1.75, eye_z + 0.02)]

    def edge(ang):
        for (a0, z0), (a1, z1) in zip(keys, keys[1:]):
            if a0 <= ang <= a1:
                return z0 + (z1 - z0) * smoothstep((ang - a0) / (a1 - a0))
        return None  # behind the ears: no beard

    ang_of = lambda p: abs(math.atan2(p.x - cx, -(p.y - cy)))
    h = copy_body(P, "Beard")
    mw = h.matrix_world
    head_gi = h.vertex_groups["head"].index
    neck_gi = h.vertex_groups["neck_01"].index if "neck_01" in h.vertex_groups else -1
    ears = h.vertex_groups["ears"].index if "ears" in h.vertex_groups else -1
    lips = h.vertex_groups["lips"].index if "lips" in h.vertex_groups else -1

    def keep(v):
        p = mw @ v.co
        if any(g.group == ears and g.weight > 0.1 for g in v.groups) or any(g.group == lips and g.weight > 0.15 for g in v.groups):
            return False
        on_head = any(g.group == head_gi and g.weight > 0.3 for g in v.groups)
        on_neck = any(g.group == neck_gi and g.weight > 0.3 for g in v.groups) and p.y < cy and p.z > P.collar_top + 0.005
        if not (on_head or on_neck):
            return False
        e = edge(ang_of(p))
        if e is None or p.z > e + 0.01:
            return False
        if Vector(((p.x - mouth.x) * 0.8, 0, (p.z - mouth.z) * 1.5)).length < 0.017 and p.y < mouth.y + 0.02:
            return False  # the mouth itself
        return True

    delete_verts(h, keep)
    for v in h.data.vertices:
        p = mw @ v.co
        e = edge(ang_of(p)) or p.z
        chin = smoothstep((mouth.z - 0.01 - p.z) / 0.05)
        v.co += v.normal * (0.0022 + (0.0075 if full else 0.003) * chin * smoothstep((e - p.z) / 0.025))
    alpha = {}
    for v in h.data.vertices:
        p = mw @ v.co
        e = edge(ang_of(p))
        alpha[v.index] = 0.0 if e is None else smoothstep((e - p.z + 0.002) / 0.022)
    clear_custom_normals(h)
    P.tile(tile_key, kind="raster", obj=h.name, alpha=alpha, color=color, size=N, noise=0.25, strands=True)
    P.add(h, tile_key)
    return h


# a 1920s bob's hairline (angle from the face, height above the eyes): bangs to just above the brows, down
# past the temples, low at the nape
BOB_LINE = [(0.0, 0.03), (0.45, 0.03), (0.8, 0.018), (1.1, -0.002), (1.4, -0.03), (2.0, -0.06), (2.6, -0.08), (math.pi, -0.085)]


def hair_bob(P, color, tile_key, curtain_key="bobhair", top=0.085, bottom=-0.07, open_face=1.05, segs=44, rows=10):
    """A chin-length bob (woman_a) as solid shells, no alpha cards: the cropped shell over the skull with straight
    bangs, and a curtain round the sides and back. The curtain starts close on the skull above the temples (`top`,
    metres above the eyes) where it meets the shell, follows the head down (ears left out of its outline, so it
    covers them rather than standing off them), hangs straight below the widest point and turns in a little at the
    ends, at the jaw (`bottom`). `open_face`: half-angle (rad) left open round the face, so the sides frame the
    cheeks. (MakeHuman's bob02 cards, squeezed into a 512 px tile, read as strips with gaps between them.)"""
    hair_shell(P, BOB_LINE, color, tile_key, thick=0.005)
    P.tile(curtain_key, kind="color", color=color, noise=0.14, size=64, grain=8, slot=3, stripes=None, slant=1.0)
    h = P.human
    mw = h.matrix_world
    ears = h.vertex_groups.get("ears")
    skull = [mw @ v.co for v in h.data.vertices if P.dom[v.index] == "head" and not (ears and any(g.group == ears.index and g.weight > 0.2 for g in v.groups))]
    (x0, x1), (y0, y1), _ = head_bounds(P)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    eye = P.eyeL.z
    a0 = -math.pi / 2 + open_face  # from the face (front = −y) round the back to the other cheek
    angs = [a0 + (2 * math.pi - 2 * open_face) * i / (segs - 1) for i in range(segs)]
    dirs = [Vector((math.cos(a), math.sin(a), 0)) for a in angs]

    def outline(z):  # the skull's radius per direction at height z (0 where there is no skull, under the jaw)
        out = [0.0] * segs
        for p in skull:
            if abs(p.z - z) > 0.007:
                continue
            q = Vector((p.x - cx, p.y - cy, 0))
            L_ = q.length
            if L_ < 1e-4:
                continue
            qn = q / L_
            for i, d in enumerate(dirs):
                if qn.dot(d) > 0.985 and L_ > out[i]:
                    out[i] = L_
        return out

    zs = [eye + top + (bottom - top) * (r / (rows - 1)) for r in range(rows)]
    bm = bmesh.new()
    grid = []
    hang = [0.0] * segs
    for r, z in enumerate(zs):
        t = r / (rows - 1)
        o_ = outline(z)
        row = []
        for i, d in enumerate(dirs):
            hang[i] = max(hang[i], o_[i])  # hangs straight below the widest point: never tucks back in under the jaw
            rr = hang[i] + 0.009 - 0.008 * max(0.0, (t - 0.8) / 0.2) ** 2  # ends turned in a little
            row.append(bm.verts.new((cx + d.x * rr, cy + d.y * rr, z)))
        grid.append(row)
    for r0, r1 in zip(grid, grid[1:]):
        for i in range(segs - 1):
            bm.faces.new((r0[i], r0[i + 1], r1[i + 1], r1[i]))
    o = new_obj("BobCurtain", bm)
    sol = o.modifiers.new("S", "SOLIDIFY")
    sol.thickness = 0.004
    apply_mods(o)
    activate(o)
    bpy.ops.object.shade_smooth()
    weight_all(o, "head")
    P.add(o, curtain_key, uv="cyl", slot=3)
    return o


def mh_hair(P, tile_key, color):
    """A MakeHuman hair mesh (bob) with its own alpha texture, recoloured near-black."""
    o = P.mh_hair
    path = None
    for f in os.listdir(os.path.dirname(os.path.join(MH, "hair/bob02/bob02.mhclo"))):
        if f.endswith("_diffuse.png"):
            path = os.path.join(MH, "hair/bob02", f)
    P.tile(tile_key, kind="image", path=path, size=512, tone=color, recolor=True, keep_luma=True)
    # a 1920s bob: short straight bangs above the brows, not a fringe over the eyes
    (x0, x1), (y0, y1), top = head_bounds(P)
    mw = o.matrix_world
    brow = P.eyeL.z + 0.028
    delete_verts(o, lambda v: not ((mw @ v.co).z < brow and (mw @ v.co).y < y0 + 0.06 and abs((mw @ v.co).x) < 0.07))
    P.add(o, tile_key, bind=False)
    return o


# ------------------------------------------------------------------------------------------------ atlas, merge, export
def _img_array(path):
    im = bpy.data.images.load(path, check_existing=True)
    w, h = im.size
    a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a)
    return a.reshape(h, w, 4)


def _downsample(a, size):
    f = a.shape[0] // size
    if f <= 1:
        return a
    h, w = size, a.shape[1] // f
    a = a[:h * f, :w * f]
    # premultiplied average so transparent texels don't darken the edges
    rgb, al = a[..., :3] * a[..., 3:], a[..., 3:]
    rgb = rgb.reshape(h, f, w, f, 3).mean((1, 3))
    al = al.reshape(h, f, w, f, 1).mean((1, 3))
    rgb = np.where(al > 1e-4, rgb / np.maximum(al, 1e-4), 0)
    return np.concatenate([rgb, al], -1)


def _noise(n, seed, scale=8):
    rng = np.random.default_rng(seed)
    out = np.zeros((n, n), np.float32)
    for s, w in ((scale, 1.0), (scale * 4, 0.5), (n // 2, 0.25)):
        s = max(2, min(n, s))
        base = rng.random((s, s)).astype(np.float32)
        rep = np.kron(base, np.ones((n // s + 1, n // s + 1), np.float32))[:n, :n]
        out += w * (rep - 0.5)
    return out


def _tone_skin(a, tone, sat):
    rgb = a[..., :3]
    lum = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
    rgb = lum[..., None] + (rgb - lum[..., None]) * sat
    if tone:
        # multiply so the mean face colour lands on the requested tone (linear-ish in sRGB space)
        mean = rgb.reshape(-1, 3).mean(0)
        rgb = rgb * (srgb(tone) / np.maximum(mean, 1e-3))[None, None, :] * 0.92
    a[..., :3] = np.clip(rgb, 0, 1)
    return a


ROUGH = {"metal": (0.39, 0.86), "strap": (0.54, 0.0), "brass": (0.35, 0.9), "leather": (0.45, 0.0), "visor": (0.35, 0.0), "shoe": (0.5, 0.0), "toecap": (0.45, 0.0), "pot": (0.5, 0.2),
         "tie": (0.6, 0.0), "iron": (0.45, 0.6), "lacquer": (0.45, 0.0), "tire": (0.8, 0.0)}


STYLE = os.environ.get("PEOPLE_STYLE", "real")  # "ink": picture-book faces, flat cloth, no gloss (people_face)


def tile_maps(P, key, spec, seed):
    """(albedo n×n×4, roughness n×n, metal float, height n×n) for one tile."""
    if STYLE in ("ink", "manhua", "comic") and spec.get("kind") == "color":
        spec = dict(spec, noise=min(spec.get("noise", 0.06), 0.025))
    a = build_tile(P, key, spec, seed)
    n = a.shape[0]
    if STYLE == "comic":
        if key == "skin":
            a = PF.comic_skin(P, a, P.face)
            P.comic_skin_rgb = np.median(a[..., :3].reshape(-1, 3), axis=0)
        elif key == "eyes":
            a = PF.comic_eyes(P, a, getattr(P, "comic_skin_rgb", (0.78, 0.62, 0.5)))
        elif spec.get("brows"):
            a = PF.ink_brows(a, srgb(spec["tone"]))
        return a, np.full((n, n), 0.92, np.float32), 0.0, np.zeros((n, n), np.float32)
    if STYLE == "manhua":
        if key == "skin":
            a = PF.manhua_skin(P, a, P.face)
            P.manhua_skin_rgb = a[..., :3].reshape(-1, 3).mean(0)
        elif key == "eyes":
            a = PF.manhua_eyes(P, a, getattr(P, "manhua_skin_rgb", (0.78, 0.62, 0.5)))
        elif spec.get("brows"):
            a = PF.ink_brows(a, srgb(spec["tone"]))
        return a, np.full((n, n), 0.92, np.float32), 0.0, np.zeros((n, n), np.float32)
    if STYLE == "ink":
        if key == "skin":
            a = PF.ink_skin(P, a, P.face)
        elif key == "eyes":
            a = PF.ink_eyes(P, a)
        elif spec.get("brows"):
            a = PF.ink_brows(a, srgb(spec["tone"]))
        return a, np.full((n, n), 0.92, np.float32), (0.5 if key == "brass" else 0.0), np.zeros((n, n), np.float32)
    if key == "skin":
        a, height, rough = PF.paint_skin(P, a, P.face)
        return a, rough, 0.0, height
    if key == "eyes":
        a = PF.paint_eyes(P, a, P.face["iris"])
    r, metal = ROUGH.get(key, (spec.get("rough", 0.6 if spec["kind"] != "color" else 0.88), 0.0))
    rough = np.full((n, n), r, np.float32)
    height = np.zeros((n, n), np.float32)
    if spec["kind"] == "color":  # weave / straw: a little relief from the tile's own luminance
        lum = a[..., :3].mean(-1)
        height = (lum - PF.blur(lum, 2)) * 1.5
    elif spec["kind"] == "raster" or spec.get("brows"):
        height = (a[..., :3].mean(-1) - 0.2) * 0.3
    woven_tile(key, a, rough, height)
    return a, rough, metal, height


def build_tile(P, key, spec, seed):
    n = spec["size"]
    kind = spec["kind"]
    if kind == "image":
        a = _downsample(_img_array(spec["path"]), n)
        if a.shape[0] != n or a.shape[1] != n:
            a = np.ascontiguousarray(a[:n, :n])
        if key == "skin":
            a = _tone_skin(a.copy(), spec.get("tone"), spec.get("sat", 0.95))
        elif spec.get("brows"):
            a = PF.paint_brows(a.copy(), srgb(spec["tone"]))
        elif spec.get("recolor"):
            c = srgb(spec["tone"])
            if spec.get("keep_luma"):
                lum = a[..., :3] @ np.array([0.299, 0.587, 0.114], np.float32)
                a[..., :3] = np.clip(c[None, None, :] * (0.55 + 0.9 * lum[..., None]), 0, 1)
            else:
                a[..., :3] = c
        return a
    if kind == "color":
        c = srgb(spec["color"])
        nz = _noise(n, seed, spec.get("grain", 8)) * spec.get("noise", 0.06)
        a = np.ones((n, n, 4), np.float32)
        a[..., :3] = np.clip(c[None, None, :] * (1 + nz[..., None]), 0, 1)
        if spec.get("stripes"):  # diagonal wrap folds / straw weave / puttee spiral
            per, amp = spec["stripes"]
            yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
            s = 0.5 + 0.5 * np.sin((xx + yy * spec.get("slant", 1.0)) * 2 * np.pi / per)
            a[..., :3] *= (1 - amp + amp * s[..., None])
        return a
    if kind == "raster":
        o = bpy.data.objects[spec["obj"]]
        alpha = spec["alpha"]
        A = np.zeros((n, n), np.float32)
        uv = o.data.uv_layers.active.data
        o.data.calc_loop_triangles()
        for tri in o.data.loop_triangles:
            Pp = np.array([uv[li].uv[:] for li in tri.loops], np.float32) * (n - 1)
            av = np.array([alpha.get(vi, 1.0) for vi in tri.vertices], np.float32)
            x0, y0 = np.floor(Pp.min(0)).astype(int)
            x1, y1 = np.ceil(Pp.max(0)).astype(int)
            if x1 - x0 > n // 4 or y1 - y0 > n // 4:
                continue
            xs, ys = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
            (ax, ay), (bx, by), (cx2, cy2) = Pp
            den = (by - cy2) * (ax - cx2) + (cx2 - bx) * (ay - cy2)
            if abs(den) < 1e-9:
                continue
            w0 = ((by - cy2) * (xs - cx2) + (cx2 - bx) * (ys - cy2)) / den
            w1 = ((cy2 - ay) * (xs - cx2) + (ax - cx2) * (ys - cy2)) / den
            w2 = 1 - w0 - w1
            inside = (w0 >= -0.05) & (w1 >= -0.05) & (w2 >= -0.05)
            val = w0 * av[0] + w1 * av[1] + w2 * av[2]
            yy, xx = ys[inside].clip(0, n - 1), xs[inside].clip(0, n - 1)
            A[yy, xx] = np.maximum(A[yy, xx], val[inside])
        rng = np.random.default_rng(seed)
        noise = rng.random((n, n)).astype(np.float32)
        edge = np.clip((A - spec.get("noise", 0.15) * noise - 0.05) * 1.6, 0, 1)
        edge = np.where(A > 0.97, 1.0, edge)
        c = srgb(spec["color"])
        a = np.zeros((n, n, 4), np.float32)
        streak = 0.85 + 0.3 * rng.random((n, n)).astype(np.float32)
        if spec.get("strands"):  # hair strands: noise stretched along one axis, plus fine grain
            cols = rng.random((n // 2, n)).astype(np.float32)
            st = np.repeat(cols, 2, axis=0)
            st = (st + np.roll(st, 1, 0) + np.roll(st, 2, 0) + np.roll(st, -1, 0)) / 4
            streak = 0.45 + 1.1 * st + 0.2 * (rng.random((n, n)).astype(np.float32) - 0.5)
        a[..., :3] = np.clip(c[None, None, :] * streak[..., None], 0, 1)
        a[..., 3] = edge
        return a
    raise ValueError(kind)


def pack(P, W=2048, H=1024):
    """Skin in the left 1024², every other tile shelf-packed into the right half."""
    rects = {"skin": (0, 0, 1024, 1024)}
    others = sorted((k for k in P.tiles if k != "skin"), key=lambda k: -P.tiles[k]["size"])
    x, y, shelf = 1024, 0, 0
    for k in others:
        s = P.tiles[k]["size"]
        if x + s > W:
            x, y, shelf = 1024, y + shelf, 0
        if y + s > H:
            raise RuntimeError(f"atlas full at {k}")
        rects[k] = (x, y, s, s)
        x += s
        shelf = max(shelf, s)
    return rects


def _save(name, arr, W, H, color=True):
    img = bpy.data.images.new(name, W, H, alpha=True)
    img.pixels.foreach_set(np.ascontiguousarray(arr, np.float32).ravel())
    img.filepath_raw = os.path.join(TMP, f"{name}.png")
    img.file_format = "PNG"
    img.save()
    if not color:
        img.colorspace_settings.name = "Non-Color"
    return img


def build_atlas(P, W=2048, H=1024):
    """Albedo (alpha-tested) at full size; roughness/metal and detail normal at half size."""
    rects = pack(P, W, H)
    A = np.zeros((H, W, 4), np.float32)
    A[..., :3] = 0.5
    A[..., 3] = 1.0
    Rg = np.full((H, W), 0.85, np.float32)
    Mt = np.zeros((H, W), np.float32)
    Ht = np.zeros((H, W), np.float32)
    for i, (k, (x, y, w, h)) in enumerate(rects.items()):
        t, r, m, ht = tile_maps(P, k, P.tiles[k], seed=1925 + i)
        A[y:y + h, x:x + w] = t[:h, :w]
        Rg[y:y + h, x:x + w] = r[:h, :w]
        Mt[y:y + h, x:x + w] = m
        Ht[y:y + h, x:x + w] = ht[:h, :w]
    nrm = PF.height_to_normal(Ht, strength=5.0)
    half = lambda a: a.reshape(H // 2, 2, W // 2, 2, *a.shape[2:]).mean((1, 3))
    N = np.concatenate([half(nrm), np.ones((H // 2, W // 2, 1), np.float32)], -1)
    MR = np.stack([np.zeros((H // 2, W // 2), np.float32), half(Rg), half(Mt), np.ones((H // 2, W // 2), np.float32)], -1)
    P.atlas = _save(f"atlas_{P.name}", A, W, H)
    P.atlas_n = _save(f"atlasn_{P.name}", N, W // 2, H // 2, color=False)
    P.atlas_mr = _save(f"atlasmr_{P.name}", MR, W // 2, H // 2, color=False)
    P.rects, P.W, P.H = rects, W, H
    return P.atlas


def remap_uvs(P, o, tiles, mode):
    me = o.data
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    while len(me.uv_layers) > 1:
        me.uv_layers.remove(me.uv_layers[1])
    uv = me.uv_layers[0].data
    mw = o.matrix_world
    if mode == "cyl":
        cs = [mw @ v.co for v in me.vertices]
        zmin, zmax = min(c.z for c in cs), max(c.z for c in cs)
        cxx = sum(c.x for c in cs) / len(cs)
        cyy = sum(c.y for c in cs) / len(cs)
    for poly in me.polygons:
        key = tiles[min(poly.material_index, len(tiles) - 1)]
        x, y, w, h = P.rects[key]
        for li in poly.loop_indices:
            if mode == "keep":
                u, v = uv[li].uv
                u, v = min(max(u, 0.0), 1.0), min(max(v, 0.0), 1.0)
            elif mode == "flat":
                u, v = 0.5, 0.5
            else:
                c = cs[me.loops[li].vertex_index]
                u = (math.atan2(c.y - cyy, c.x - cxx) / (2 * math.pi)) % 1.0
                v = (c.z - zmin) / max(zmax - zmin, 1e-4)
                u, v = 0.1 + 0.8 * u, 0.1 + 0.8 * v
            uv[li].uv = ((x + 1 + u * (w - 2)) / P.W, (y + 1 + v * (h - 2)) / P.H)


def finalize(P, rough=0.72):
    """Atlas, UV remap, slot attribute, join everything into one skinned mesh with one material."""
    build_atlas(P)
    m = bpy.data.materials.new(f"Person_{P.name}")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = P.atlas
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    gt = nt.nodes.new("ShaderNodeMath")
    gt.operation = "GREATER_THAN"
    gt.inputs[1].default_value = 0.5
    nt.links.new(t.outputs["Alpha"], gt.inputs[0])
    nt.links.new(gt.outputs[0], b.inputs["Alpha"])
    # roughness (G) / metal (B) and the detail normal: skin, lips, eyes and cloth each get their own sheen
    tm = nt.nodes.new("ShaderNodeTexImage")
    tm.image = P.atlas_mr
    sp = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(tm.outputs["Color"], sp.inputs["Color"])
    nt.links.new(sp.outputs["Green"], b.inputs["Roughness"])
    nt.links.new(sp.outputs["Blue"], b.inputs["Metallic"])
    tn = nt.nodes.new("ShaderNodeTexImage")
    tn.image = P.atlas_n
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = 1.0
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    m.surface_render_method = "DITHERED"
    objs = []
    P.slot_colors = {}
    for o, tiles, mode, slot in [(P.human, ["skin"], "keep", 0)] + P.parts:
        if o.name not in bpy.data.objects:
            continue
        sp = P.tiles.get(tiles[0], {})
        if slot and str(slot) not in P.slot_colors and sp.get("kind") == "color":
            P.slot_colors[str(slot)] = sp["color"]
        apply_non_armature(o)
        remap_uvs(P, o, tiles, mode)
        if o == P.human and getattr(P, "jaw", None) and o.data.attributes.get("origidx"):
            add_jaw_key(P, o)
        at = o.data.attributes.get("_slot") or o.data.attributes.new("_slot", "FLOAT", "POINT")
        at.data.foreach_set("value", [float(slot)] * len(o.data.vertices))
        o.data.materials.clear()
        o.data.materials.append(m)
        for poly in o.data.polygons:
            poly.material_index = 0
        if o.parent != P.rig:
            o.parent = P.rig
        if not any(md.type == "ARMATURE" for md in o.modifiers):
            md = o.modifiers.new("Armature", "ARMATURE")
            md.object = P.rig
        objs.append(o)
    body = P.human
    # the body keeps its custom normals (head); everything else already smooth
    activate(body)
    for o in objs:
        o.select_set(True)
    objs = [o for o in objs if o != body]
    bpy.ops.object.join()
    body = bpy.context.object
    body.name = body.data.name = f"{P.name}"
    # drop vertex groups that aren't bones (MPFB helpers) so the exporter doesn't carry them
    for g in list(body.vertex_groups):
        if g.name not in P.bones:
            body.vertex_groups.remove(g)
    P.mesh = body
    # LOD1 for distant people: the same skinned mesh decimated (weights and UVs survive collapse)
    lod = body.copy()
    lod.data = body.data.copy()
    lod.name = lod.data.name = f"{P.name}_lod1"
    bpy.context.collection.objects.link(lod)
    if lod.data.shape_keys:  # the far copy has no open mouth (and decimation cannot run on a mesh with keys)
        activate(lod)
        bpy.ops.object.shape_key_remove(all=True, apply_mix=False)
    d = lod.modifiers.new("D", "DECIMATE")
    d.ratio = P.meta.get("lod_ratio", 0.2)
    d.use_collapse_triangulate = True
    activate(lod)
    bpy.ops.object.modifier_move_to_index(modifier="D", index=0)
    bpy.ops.object.modifier_apply(modifier="D")
    P.lod = lod
    return body


def add_jaw_key(P, o):
    """Basis + 'jaw' on the (culled) body, from the offsets kept by original vertex index."""
    activate(o)
    o.shape_key_add(name="Basis", from_mix=False)
    k = o.shape_key_add(name="jaw", from_mix=False)
    k.value = 0.0  # closed by default (exported as the mesh's default weight: at 1 every walker went about open-mouthed)
    idx = [0] * len(o.data.vertices)
    o.data.attributes["origidx"].data.foreach_get("value", idx)
    for v, oi in zip(o.data.vertices, idx):
        d = P.jaw.get(oi)
        if d is not None:
            k.data[v.index].co = v.co + d
    o.data.attributes.remove(o.data.attributes["origidx"])


def apply_non_armature(o):
    if any(m.type != "ARMATURE" for m in o.modifiers):
        activate(o)
        for m in list(o.modifiers):
            if m.type != "ARMATURE":
                try:
                    bpy.ops.object.modifier_apply(modifier=m.name)
                except RuntimeError:
                    o.modifiers.remove(m)


def tris(o):
    dg = bpy.context.evaluated_depsgraph_get()
    me = o.evaluated_get(dg).to_mesh()
    me.calc_loop_triangles()
    n = len(me.loop_triangles)
    o.evaluated_get(dg).to_mesh_clear()
    return n


def export(P, out_dir, extras=None):
    os.makedirs(out_dir, exist_ok=True)
    extras = dict(extras or {})
    extras["slots"] = getattr(P, "slot_colors", {})
    for k, v in extras.items():
        P.rig[k] = v
    bpy.ops.object.select_all(action="DESELECT")
    P.rig.select_set(True)
    P.mesh.select_set(True)
    if getattr(P, "lod", None):
        P.lod.select_set(True)
    bpy.context.view_layer.objects.active = P.rig
    path = os.path.join(out_dir, f"{P.name}.glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_image_format="WEBP", export_image_quality=82,
                              export_morph=True, export_morph_normal=False, export_apply=False, export_skins=True, export_attributes=True, export_extras=True,
                              export_animations=True, export_animation_mode="NLA_TRACKS", export_force_sampling=True,
                              export_optimize_animation_size=True, export_def_bones=False)
    n = tris(P.mesh)
    P.meta["lod1_tris"] = tris(P.lod) if getattr(P, "lod", None) else None
    print(f"PEOPLE {P.name} tris={n} lod1={P.meta['lod1_tris']} glb_kb={os.path.getsize(path) // 1024} parts={len(P.parts)} tiles={len(P.tiles)}")
    return path, n


# ------------------------------------------------------------------------------------------------ props (cart, stall)
class Kit:
    """Collects primitive props into one object per tile, weighted to one bone each."""

    def __init__(self, P):
        self.P = P
        self.bm = {}

    def _bm(self, tile, bone):
        k = (tile, bone)
        if k not in self.bm:
            self.bm[k] = bmesh.new()
        return self.bm[k]

    def box(self, tile, a, b, bone="Root", rot=None, pivot=None):
        bm = self._bm(tile, bone)
        a, b = Vector(a), Vector(b)
        c, s = (a + b) / 2, b - a
        r = bmesh.ops.create_cube(bm, size=1.0)
        for v in r["verts"]:
            v.co = Vector((v.co.x * s.x, v.co.y * s.y, v.co.z * s.z)) + c
            if rot is not None:
                v.co = Vector(pivot) + rot @ (v.co - Vector(pivot))

    def tube(self, tile, a, b, r, bone="Root", segs=8, r2=None, cap=True):
        bm = self._bm(tile, bone)
        a, b = Vector(a), Vector(b)
        d = (b - a).normalized()
        u = d.orthogonal().normalized()
        w = d.cross(u)
        rows = []
        for p, rr in ((a, r), (b, r2 if r2 is not None else r)):
            rows.append([bm.verts.new(p + (u * math.cos(2 * math.pi * k / segs) + w * math.sin(2 * math.pi * k / segs)) * rr) for k in range(segs)])
        for k in range(segs):
            bm.faces.new((rows[0][k], rows[0][(k + 1) % segs], rows[1][(k + 1) % segs], rows[1][k]))
        if cap:
            bm.faces.new(rows[0][::-1])
            bm.faces.new(rows[1])

    def ring(self, tile, center, axis, R, r, bone="Root", segs=32, tube=6, arc=(0.0, 2 * math.pi)):
        bm = self._bm(tile, bone)
        c, ax = Vector(center), Vector(axis).normalized()
        u = ax.orthogonal().normalized()
        w = ax.cross(u)
        full = abs(arc[1] - arc[0] - 2 * math.pi) < 1e-6
        n = segs if full else segs + 1
        rows = []
        for k in range(n):
            a = arc[0] + (arc[1] - arc[0]) * k / segs
            radial = u * math.cos(a) + w * math.sin(a)
            p = c + radial * R
            rows.append([bm.verts.new(p + (radial * math.cos(2 * math.pi * j / tube) + ax * math.sin(2 * math.pi * j / tube)) * r) for j in range(tube)])
        for k in range(segs if full else segs):
            k1 = (k + 1) % n
            for j in range(tube):
                bm.faces.new((rows[k][j], rows[k1][j], rows[k1][(j + 1) % tube], rows[k][(j + 1) % tube]))

    def shell(self, tile, center, radii, keep, bone="Root", u_segs=24, v_segs=12):
        bm = self._bm(tile, bone)
        tmp = bmesh.new()
        bmesh.ops.create_uvsphere(tmp, u_segments=u_segs, v_segments=v_segs, radius=1.0)
        for v in tmp.verts:
            v.co = Vector((v.co.x * radii[0], v.co.y * radii[1], v.co.z * radii[2])) + Vector(center)
        bmesh.ops.delete(tmp, geom=[f for f in tmp.faces if not keep(f.calc_center_median())], context="FACES")
        me = bpy.data.meshes.new("tmp")
        tmp.to_mesh(me)
        tmp.free()
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)

    def lump(self, tile, center, radii, bone="Root", segs=8):
        bm = self._bm(tile, bone)
        tmp = bmesh.new()
        bmesh.ops.create_uvsphere(tmp, u_segments=segs, v_segments=max(4, segs // 2), radius=1.0)
        for v in tmp.verts:
            v.co = Vector((v.co.x * radii[0], v.co.y * radii[1], v.co.z * radii[2])) + Vector(center)
        me = bpy.data.meshes.new("tmp")
        tmp.to_mesh(me)
        tmp.free()
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)

    def done(self, name, slots=None, solidify=None):
        out = []
        for (tile, bone), bm in self.bm.items():
            o = new_obj(f"{name}_{tile}_{bone}", bm)
            if solidify and tile in solidify:
                s = o.modifiers.new("S", "SOLIDIFY")
                s.thickness = solidify[tile]
                apply_mods(o)
            activate(o)
            bpy.ops.object.shade_smooth()
            try:
                o.data.set_sharp_from_angle(angle=math.radians(40))
            except Exception:
                pass
            weight_all(o, bone)
            self.P.add(o, tile, uv="cyl", slot=(slots or {}).get(tile, 0))
            out.append(o)
        self.bm = {}
        return out


def add_bones(P, bones):
    """bones: [(name, head, tail, parent)] in armature space."""
    rig = P.rig
    activate(rig)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = rig.data.edit_bones
    for name, h, t, parent in bones:
        b = eb.new(name)
        b.head, b.tail = Vector(h), Vector(t)
        b.parent = eb[parent]
        b.use_deform = True
    bpy.ops.object.mode_set(mode="OBJECT")
    for name, *_ in bones:
        P.bones.add(name)


def section_support(pts, cx, cy, segs):
    dirs = [Vector((math.cos(2 * math.pi * k / segs), math.sin(2 * math.pi * k / segs), 0)) for k in range(segs)]
    q = [Vector((p.x - cx, p.y - cy, 0)) for p in pts]
    return dirs, [max(v.dot(d) for v in q) for d in dirs]


def belt(P, garment, z, tile, height=0.045, slot=4, bone="spine_01", name="Belt", pad=0.005):
    """A band round a garment at height z (support function of its cross-section, so it sits on top)."""
    mw = garment.matrix_world
    pts = [mw @ v.co for v in garment.data.vertices if abs((mw @ v.co).z - z) < height * 0.7 and abs((mw @ v.co).x) < 0.3]
    cx = 0.0
    cy = (min(p.y for p in pts) + max(p.y for p in pts)) / 2
    segs = 32
    dirs, sup = section_support(pts, cx, cy, segs)
    bm = bmesh.new()
    rows = []
    for zz in (z - height / 2, z + height / 2):
        rows.append([bm.verts.new((cx + (sup[k] + pad) * d.x, cy + (sup[k] + pad) * d.y, zz)) for k, d in enumerate(dirs)])
    for k in range(segs):
        bm.faces.new((rows[0][k], rows[0][(k + 1) % segs], rows[1][(k + 1) % segs], rows[1][k]))
    o = new_obj(name, bm)
    s = o.modifiers.new("S", "SOLIDIFY")
    s.thickness = 0.004
    apply_mods(o)
    bpy.ops.object.shade_smooth()
    weight_all(o, bone)
    P.add(o, tile, uv="cyl", slot=slot)
    return o, cy - max(sup[k] for k in range(segs) if dirs[k].y < -0.9) - pad


def buttons(P, garment, n, z_hi, z_lo, tile, x=0.0, r=0.0065, bone="spine_03", name="Buttons"):
    mw = garment.matrix_world
    # on the cloth where a ray from in front meets it (the nearest vertex front could lie behind the surface between
    # samples, and the buttons sank into the cloth), 3 mm proud of it
    bvh = BVHTree.FromObject(garment, bpy.context.evaluated_depsgraph_get())
    inv = mw.inverted()
    for i in range(n):
        z = z_hi - (z_hi - z_lo) * i / max(1, n - 1)
        hit = bvh.ray_cast(inv @ Vector((x, -1.0, z)), (inv.to_3x3() @ Vector((0, 1, 0))).normalized())
        if hit[0] is None:
            continue
        y = (mw @ hit[0]).y
        knob(P, (x, y - 0.003, z), r, tile, slot=0, name=f"{name}{i}", bone=bone if z > P.pelvis_top + 0.12 else "spine_01", scale=(1, 0.5, 1), segs=8)


def puttees(P, tile, z0, z1, slot=2, trousers=None):
    """Wrapped puttees from the boot top to below the knee: a tube per leg around the calf, rigid on the calf bone."""
    mw = P.human.matrix_world
    made = []
    for s in ("l", "r"):
        sgn = 1 if s == "l" else -1
        # the calf's own skin only (with the foot's and the thigh's, the low rows' centres slid forward onto the instep
        # and the rows twisted round each other like a wrung cloth); centres on one straight line up the shin, and
        # each row's outline averaged with its neighbours, so the wrap tapers smoothly
        calf = [mw @ v.co for v in P.human.data.vertices if P.dom[v.index] == f"calf_{s}" and (mw @ v.co).x * sgn > 0.02]
        segs = 20
        zs = [z0 + (z1 - z0) * k / 5 for k in range(6)]
        bands = [[p for p in calf if abs(p.z - z) < 0.02] or [p for p in calf if abs(p.z - z) < 0.05] for z in zs]
        cs = [(sum(p.x for p in b) / len(b), sum(p.y for p in b) / len(b)) for b in bands]
        zm = sum(zs) / 6
        fit = []
        for i in (0, 1):  # least-squares line through the row centres
            m = sum(c[i] for c in cs) / 6
            slope = sum((z - zm) * (c[i] - m) for z, c in zip(zs, cs)) / sum((z - zm) ** 2 for z in zs)
            fit.append((m, slope))
        cen = [(fit[0][0] + fit[0][1] * (z - zm), fit[1][0] + fit[1][1] * (z - zm)) for z in zs]
        sups = []
        for b, (cx, cy) in zip(bands, cen):
            dirs, sup = section_support(b, cx, cy, segs)
            sups.append(sup)
        sm = [[sum(sups[i][j] for i in range(max(0, k - 1), min(6, k + 2))) / (min(6, k + 2) - max(0, k - 1)) for j in range(segs)] for k in range(6)]
        # wool wound in layers over the breeches' ends stands well off the skin and fills out round: hugging the bare
        # calf (+1 cm) the shins read thin from the front under the full breeches. Each row is pushed towards a circle
        # and kept to at least 70% of the knee row's girth, so the wrap narrows only a little to the ankle
        top = sum(sm[5]) / segs
        tr = bpy.data.objects.get(trousers) if isinstance(trousers, str) else trousers
        cap = None
        if tr:
            tw = tr.matrix_world
            hem = [tw @ v.co for v in tr.data.vertices if (tw @ v.co).x * sgn > 0.02 and z1 - 0.06 < (tw @ v.co).z < z1 + 0.02]
            if len(hem) > 8:
                cap = section_support(hem, cen[5][0], cen[5][1], segs)[1]
        bm = bmesh.new()
        rows = []
        for k, z in enumerate(zs):
            cx, cy = cen[k]
            # (Jenny, again: "bhag小腿还是太细了". Thicker: more wool off the skin, rounder, and hardly narrower to the ankle)
            grow = 0.027 + 0.008 * (k / 5)
            mean = max(sum(sm[k]) / segs, 0.86 * top)
            rr = [0.4 * sm[k][j] + 0.6 * mean + grow for j in range(segs)]
            if cap and k >= 4:  # the top tucks up under the breeches' gathered hem, not out past it in a cuff
                rr = [min(r, cap[j] - 0.006) for j, r in enumerate(rr)] if k == 5 else [min(r, cap[j] + 0.004) for j, r in enumerate(rr)]
            rows.append([bm.verts.new((cx + rr[j] * d.x, cy + rr[j] * d.y, z)) for j, d in enumerate(dirs)])
        for a, b in zip(rows, rows[1:]):
            for j in range(segs):
                bm.faces.new((a[j], a[(j + 1) % segs], b[(j + 1) % segs], b[j]))
        o = new_obj(f"Puttee_{s}", bm)
        activate(o)
        bpy.ops.object.shade_smooth()
        weight_all(o, f"calf_{s}")
        P.add(o, tile, uv="cyl", slot=slot)
        made.append(o)
    return made
