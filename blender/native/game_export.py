"""Game export of a native person: one low-poly skinned mesh (+ LOD1) with baked textures, the street
skeleton's bone names and the street clips retargeted from the MPFB model this person replaces.

  NATIVE_PERSONA=blender/native/crowd/laborer_a.json blender -b --factory-startup --python \
      blender/native/game_export.py -- IN.blend OUT.glb SOURCE.glb VARIANT [--preview DIR] [--tex 2048]

IN.blend     a finished native person (build_crowd.py output)
SOURCE.glb   public/models/people/<variant>.glb: its clips (Idle, IdleB, Walk, WalkB, Run, Sit) are retargeted
VARIANT      the street model name the GLB stands in for (jacket_a, gown_b, ...), written to the extras

What happens:
 1. Every visible part is taken as it is posed in the studio renders (the relaxed stance), decimated
    (the head 1.2M -> ~7k triangles), and a hair shell is grown from the hair curves for longer styles.
 2. Weights: each part takes its own source's weights by proximity; the head's neck blends into the body's;
    the coat's sleeves (which rode the chest for the single pose) take the arm's weights from the body.
 3. One atlas: albedo (an emission bake of every material's base colour, hair from its melanin), a
    tangent-space normal map and roughness, all baked selected-to-active from the full-detail sources.
 4. The posed skeleton becomes the bind pose (so the garments, built for that pose, fit it exactly); the IK
    helpers go; the bones take the street names (thigh_l, calf_l, foot_l, ball_l, head, ...).
 5. Clips: each bone's direction follows the source bone's direction (aligned at the two skeletons' neutral
    rests, so the stance and hip turn of the bind pose do not leak into the walk); the pelvis moves by the
    source's motion scaled by the ratio of the hip heights; walk speeds scale the same way.
"""
import json
import math
import os
import sys
import time

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.kdtree import KDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lib import activate, log  # noqa: E402
from persona import P as PZ  # noqa: E402

argv = sys.argv[sys.argv.index('--') + 1:]
IN, OUT, SRC, VARIANT = os.path.abspath(argv[0]), os.path.abspath(argv[1]), os.path.abspath(argv[2]), argv[3]
PREVIEW = os.path.abspath(argv[argv.index('--preview') + 1]) if '--preview' in argv else None
TEX = int(argv[argv.index('--tex') + 1]) if '--tex' in argv else 2048
T0 = time.time()

bpy.ops.wm.open_mainfile(filepath=IN)
sc = bpy.context.scene
for ob in sc.objects:
    ob.hide_set(False)
    ob.hide_viewport = False
sc.render.fps = 30
arm = bpy.data.objects['Armature']
arm.data.pose_position = 'POSE'
bpy.context.view_layer.update()

# ---------------------------------------------------------------------------------------------- names
NAME = {'root': 'Root', 'pelvis': 'pelvis', 'spine1': 'spine_01', 'spine2': 'spine_02', 'chest': 'spine_03',
        'neck': 'neck_01', 'head': 'head'}
for t, s in (('L', 'l'), ('R', 'r')):
    NAME.update({f'clavicle_{t}': f'clavicle_{s}', f'upperarm_{t}': f'upperarm_{s}', f'forearm_{t}': f'lowerarm_{s}',
                 f'hand_{t}': f'hand_{s}', f'thigh_{t}': f'thigh_{s}', f'shin_{t}': f'calf_{s}',
                 f'foot_{t}': f'foot_{s}', f'toe_{t}': f'ball_{s}'})
    for f in ('thumb', 'index', 'middle', 'ring', 'pinky'):
        for i in (1, 2, 3):
            NAME[f'{f}{i}_{t}'] = f'{f}_0{i}_{s}'
import tailored  # noqa: E402  (the outfit table and the coat's trunk, for this persona)
PANELS = 8 if (PZ['outfit'] == 'gown' or tailored.OUT['lower'] == 'skirt') else 0
PANEL_NAMES = [n for k in range(PANELS) for n in (f'skirt_{k}', f'skirt_{k}_lo')]
DEFORM = [b.name for b in arm.data.bones if b.name in NAME and b.name != 'root'] + PANEL_NAMES
BIDX = {n: i for i, n in enumerate(DEFORM)}
ARM_BONES = {n for n in DEFORM if n.split('_')[0] in ('clavicle', 'upperarm', 'forearm', 'hand') or
             any(n.startswith(f) for f in ('thumb', 'index', 'middle', 'ring', 'pinky'))}


def smooth01(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------------------------------------- sources
def posed(ob):
    """World positions of a deforming mesh's own vertices (armature only), and its weights (n x bones)."""
    saved = [(m, m.show_viewport) for m in ob.modifiers if m.type != 'ARMATURE']
    for m, _ in saved:
        m.show_viewport = False
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
    mw = np.array(ob.matrix_world)
    co = co @ mw[:3, :3].T + mw[:3, 3]
    ev.to_mesh_clear()
    for m, v in saved:
        m.show_viewport = v
    W = np.zeros((len(ob.data.vertices), len(DEFORM)), np.float32)
    gmap = {g.index: BIDX[g.name] for g in ob.vertex_groups if g.name in BIDX}
    for v in ob.data.vertices:
        for g in v.groups:
            j = gmap.get(g.group)
            if j is not None:
                W[v.index, j] += g.weight
    return co, W


def kd(co):
    t = KDTree(len(co))
    for i, p in enumerate(co):
        t.insert(p, i)
    t.balance()
    return t


def idw(tree, W, pts, k=4, mask=None):
    """Inverse-distance weights of the k nearest source vertices."""
    out = np.zeros((len(pts), W.shape[1]), np.float32)
    for i, p in enumerate(pts):
        hits = tree.find_n(p, k)
        ws = np.array([1 / (h[2] + 1e-4) for h in hits])
        out[i] = (ws[:, None] * W[[h[1] for h in hits]]).sum(0) / ws.sum()
    return out


def eval_world(ob, drop=('SOLIDIFY', 'SUBSURF')):
    """A new standalone mesh object of ob as it is posed (world space), without the given modifiers."""
    saved = [(m, m.show_viewport) for m in ob.modifiers if m.type in drop]
    for m, _ in saved:
        m.show_viewport = False
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=False, depsgraph=dg)
    for m, v in saved:
        m.show_viewport = v
    me.transform(ob.matrix_world)
    me.materials.clear()
    while me.uv_layers:
        me.uv_layers.remove(me.uv_layers[0])
    for name in [a.name for a in me.attributes]:
        a = me.attributes.get(name)
        if a is None or name.startswith('.') or name in ('position', 'sharp_face', 'material_index'):
            continue
        try:
            me.attributes.remove(a)
        except RuntimeError:
            pass
    low = bpy.data.objects.new(ob.name + '_low', me)
    sc.collection.objects.link(low)
    low.vertex_groups.clear()          # new_from_object keeps the source's groups; the weights are rebuilt below
    return low


def decimate(ob, tris):
    me = ob.data
    me.calc_loop_triangles()
    n = len(me.loop_triangles)
    if n > tris:
        m = ob.modifiers.new('dec', 'DECIMATE')
        m.ratio = tris / n
        m.use_collapse_triangulate = True
        activate(ob)
        bpy.ops.object.modifier_apply(modifier=m.name)
    me.calc_loop_triangles()
    return len(me.loop_triangles)


def world_co(ob):
    co = np.empty(len(ob.data.vertices) * 3)
    ob.data.vertices.foreach_get('co', co)
    return co.reshape(-1, 3)


# ---------------------------------------------------------------------------------------------- hair shell
def hair_shell(hair, tris):
    """A closed surface around the hair volume, for styles that stand off the scalp (bob, bun, partings).
    The strands' points are splatted into a 2.5 mm grid, blurred, and the 0.5 level is meshed."""
    import openvdb as vdb
    cu = hair.data
    pos = np.empty(len(cu.points) * 3)
    cu.attributes['position'].data.foreach_get('vector', pos)
    pos = pos.reshape(-1, 3)
    mw = np.array(hair.matrix_world)
    pos = pos @ mw[:3, :3].T + mw[:3, 3]
    # densify along the strands so the grid has no gaps between control points
    off = np.array([c.first_point_index for c in cu.curves] + [len(cu.points)])
    segs = []
    for a, b in zip(off[:-1], off[1:]):
        p = pos[a:b]
        for t in (0.25, 0.5, 0.75):
            segs.append(p[:-1] * (1 - t) + p[1:] * t)
    pts = np.concatenate([pos] + segs)
    vox = 0.0025
    lo = pts.min(0) - 0.012
    ijk = np.floor((pts - lo) / vox).astype(int)
    dims = ijk.max(0) + 6
    G = np.zeros(dims, np.float32)
    np.add.at(G, tuple(ijk.T), 1.0)
    G = np.minimum(G, 3.0) / 3.0
    for _ in range(3):                                   # separable box blur, 3 passes ~ a gaussian of ~4 mm
        for ax in range(3):
            G = (np.roll(G, 1, ax) + G + np.roll(G, -1, ax)) / 3
    grid = vdb.FloatGrid()
    grid.copyFromArray(G)
    grid.name = 'density'
    grid.transform = vdb.createLinearTransform(voxelSize=vox)
    path = os.path.join(bpy.app.tempdir or '/tmp', f'hair_{os.getpid()}.vdb')
    vdb.write(path, grids=[grid])
    bpy.ops.object.volume_import(filepath=path)
    vol = bpy.context.active_object
    vol.location = Vector(lo)
    me = bpy.data.meshes.new('HairShell')
    ob = bpy.data.objects.new('HairShell_low', me)
    sc.collection.objects.link(ob)
    m = ob.modifiers.new('to_mesh', 'VOLUME_TO_MESH')
    m.object = vol
    m.grid_name = 'density'
    m.threshold = 0.12
    m.resolution_mode = 'GRID'
    activate(ob)
    bpy.ops.object.modifier_apply(modifier=m.name)
    vd = vol.data
    bpy.data.objects.remove(vol)
    bpy.data.volumes.remove(vd)
    os.remove(path)
    sm = ob.modifiers.new('smooth', 'SMOOTH')
    sm.factor, sm.iterations = 0.6, 6
    bpy.ops.object.modifier_apply(modifier=sm.name)
    n = decimate(ob, tris)
    log(f'hair shell: {n} tris from {len(cu.curves)} strands')
    return ob


def hair_stands_off(hair):
    """Does the hair stand far enough off the scalp to need its own surface? (crop / shaved do not)"""
    cu = hair.data
    pos = np.empty(len(cu.points) * 3)
    cu.attributes['position'].data.foreach_get('vector', pos)
    pos = pos.reshape(-1, 3)
    first = np.array([c.first_point_index for c in cu.curves])
    last = np.array([c.first_point_index + c.points_length - 1 for c in cu.curves])
    reach = np.linalg.norm(pos[last] - pos[first], axis=1)
    return float(np.percentile(reach, 75)), np.percentile(reach, 75) > 0.012


# ---------------------------------------------------------------------------------------------- the parts
body = bpy.data.objects['Body']
head = bpy.data.objects['ChenLiang_HeadClay']
skip = {'Body', 'Backdrop', 'Cornea_L', 'Cornea_R'}
BUDGET = {'ChenLiang_HeadClay': 7200, 'Hands': 2600, 'Tunic': 6200, 'Trousers': 3200, 'Collar': 500,
          'Shoes': 900, 'Legs': 900, 'Shirt': 700, 'Tie': 220, 'Eye_L': 320, 'Eye_R': 320,
          'Cap': 900, 'Cap_visor': 200, 'Cap_badge': 60}
if PZ['outfit'] == 'gown':
    BUDGET['Tunic'] = 8000
SLOT = {'Tunic': 1, 'Collar': 1, 'Trousers': 2, 'Cap': 3, 'Cap_visor': 3, 'Tie': 4}

sources = [ob for ob in sc.objects if ob.type in ('MESH', 'CURVES', 'CURVE') and ob.name not in skip
           and not ob.hide_render and (ob.parent is None or ob.parent.name != 'StudioRig') and ob.name != 'Backdrop']
log('sources:', [o.name for o in sources])

PANEL_GEOM = {}


def panel_weights(pts, W):
    """A long gown's or a skirt's hem hangs from eight two-segment panel bones round the waist, as the street
    models' do (people_lib._skirt_panels): skirt_k waist -> knee on the cloth, skirt_k_lo knee -> hem. The
    source clip swings them just clear of the legs; the cloth above the waist keeps its own weights."""
    PB = arm.pose.bones
    mw = arm.matrix_world
    pel = mw @ PB['pelvis'].head
    cx, cy, z0 = pel.x, pel.y, pel.z
    knee = np.mean([(mw @ PB[f'shin_{t}'].head).z for t in 'LR'])
    hem = float(pts[:, 2].min())
    zk = min(knee + 0.03, hem + 0.6 * (z0 - hem))
    band = min(0.06, 0.4 * (zk - hem))
    z = pts[:, 2]
    hi = z >= zk + band
    up = np.where(hi, smooth01((z0 - z) / (z0 - zk - band) * 2.0, 0, 1), 1 - smooth01((zk + band - z) / (2 * band), 0, 1))
    lo = np.where(hi, 0.0, smooth01((zk + band - z) / (2 * band), 0, 1))
    up = np.where(z > z0, 0.0, up)
    ang = np.arctan2(pts[:, 1] - cy, pts[:, 0] - cx) % (2 * np.pi)
    u = ang / (2 * np.pi) * PANELS
    k0 = np.floor(u).astype(int) % PANELS
    w1 = u - np.floor(u)
    w1 = w1 * w1 * (3 - 2 * w1)
    W = W * (1 - up - lo)[:, None]
    for part, amount in (('', up), ('_lo', lo)):
        for k in range(PANELS):
            j = BIDX[f'skirt_{k}{part}']
            W[:, j] += amount * np.where(k0 == k, 1 - w1, 0) + amount * np.where((k0 + 1) % PANELS == k, w1, 0)
    rad = np.hypot(pts[:, 0] - cx, pts[:, 1] - cy)
    radii = []
    for k in range(PANELS):
        a = 2 * np.pi * k / PANELS
        da = np.abs((ang - a + np.pi) % (2 * np.pi) - np.pi)
        rk = [np.median(rad[(np.abs(z - zz) < 0.03) & (da < np.pi / PANELS)]) if ((np.abs(z - zz) < 0.03) & (da < np.pi / PANELS)).any()
              else 0.2 for zz in (zk, hem + 0.01)]
        radii.append(rk)
    PANEL_GEOM.update(cx=cx, cy=cy, z0=z0, zk=zk, hem=hem, radii=radii)
    log(f'skirt panels: waist {z0:.3f}, knee hinge {zk:.3f}, hem {hem:.3f}')
    return W


tree_body = None
lows = []          # (low object, weights (n x bones), slot)
co_body, W_body = posed(body)
tree_body = kd(co_body)
arm_dom = np.isin(np.argmax(W_body, 1), [BIDX[n] for n in ARM_BONES])
tree_armskin = kd(co_body[arm_dom])
W_armskin = W_body[arm_dom]

for ob in sources:
    if ob.type != 'MESH':
        continue
    budget = BUDGET.get(ob.name, 60 if ob.name.startswith('Button') else 400)
    low = eval_world(ob)
    if ob.name in ('Tunic', 'Trousers', 'Shirt'):
        # the SDF shells carry faint ripples that decimation sharpens into streaks: relax them first
        ls = low.modifiers.new('relax', 'LAPLACIANSMOOTH')
        ls.lambda_factor, ls.lambda_border, ls.iterations = 0.6, 0.0, 4
        ls.use_volume_preserve = True
        activate(low)
        bpy.ops.object.modifier_apply(modifier=ls.name)
    n = decimate(low, budget)
    pts = world_co(low)
    if ob.parent_type == 'BONE' and ob.parent_bone and ob.name != head.name:
        W = np.zeros((len(pts), len(DEFORM)), np.float32)
        W[:, BIDX[ob.parent_bone]] = 1
    elif ob.name == head.name:
        # the head rides the head bone; its neck blends into the body's own weights below the skull
        W = np.zeros((len(pts), len(DEFORM)), np.float32)
        W[:, BIDX['head']] = 1
        neck_z = (arm.matrix_world @ arm.pose.bones['head'].head).z
        neck_y = (arm.matrix_world @ arm.pose.bones['head'].head).y
        # below the skull the neck blends into the body; the face in front (chin, lips) stays on the head
        t = np.maximum(smooth01(pts[:, 2], neck_z - 0.035, neck_z + 0.01),
                       smooth01(neck_y - pts[:, 1], 0.035, 0.065))[:, None]
        W = t * W + (1 - t) * idw(tree_body, W_body, pts)
    else:
        co, Ws = posed(ob)
        tr = kd(co)
        W = idw(tr, Ws, pts)
        if ob.name == 'Tunic' and ob.get('sleeve_blend') is None:
            # the sleeves were cut to the posed arm and rode the chest: give them the arm's own weights
            PB = arm.pose.bones
            Mc = (PB['chest'].matrix @ arm.data.bones['chest'].matrix_local.inverted()).inverted()
            tailored.ARMS = {t_: [np.array(Mc @ PB[f'upperarm_{t_}'].head), np.array(Mc @ PB[f'forearm_{t_}'].head),
                                  np.array(Mc @ PB[f'forearm_{t_}'].tail)] for t_ in ('L', 'R')}
            rest = world_co(ob)          # the tunic's own coordinates are the armature's rest space
            idx = np.array([tr.find(p)[1] for p in pts])
            P = rest[idx]
            blend = np.zeros(len(P))
            for sign, tag in ((1, 'L'), (-1, 'R')):
                sh, el, wr = tailored.ARMS[tag]
                dist = np.full(len(P), np.inf)
                for a, b in ((sh, el), (el, wr)):
                    d = b - a
                    tt = np.clip((P - a) @ d / np.dot(d, d), 0, 1)
                    dist = np.minimum(dist, np.linalg.norm(P - a - tt[:, None] * d, axis=1))
                blend = np.maximum(blend, tailored.smooth(sign * P[:, 0], .10, .17) * (1 - tailored.smooth(dist, .060, .10))
                                   * tailored.smooth(tailored.trunk(P), .002, .012))
            Warm = idw(tree_armskin, W_armskin, pts, k=6)
            W = (1 - blend[:, None]) * W + blend[:, None] * Warm
            log(f'tunic sleeves: {int((blend > .5).sum())} of {len(P)} vertices follow the arms')
    if PANELS and ((ob.name == 'Tunic' and PZ['outfit'] == 'gown') or (ob.name == 'Trousers' and tailored.OUT['lower'] == 'skirt')):
        keep = blend if ob.name == 'Tunic' else np.zeros(len(pts))     # the sleeves (and cuffs) stay on the arms
        W = (1 - keep[:, None]) * panel_weights(pts, W) + keep[:, None] * W
    lows.append((low, W, SLOT.get(ob.name, 0)))
    log(f'{ob.name}: {n} tris')

hair = bpy.data.objects.get('Hair')
if hair is not None:
    reach, standoff = hair_stands_off(hair)
    log(f'hair reach p75 {reach * 1000:.0f} mm, shell: {standoff}')
    if standoff:
        hs = hair_shell(hair, 4200 if PZ['hair'] in ('bob', 'bun') else 2600)
        W = np.zeros((len(hs.data.vertices), len(DEFORM)), np.float32)
        W[:, BIDX['head']] = 1
        lows.append((hs, W, 0))

# ---------------------------------------------------------------------------------------------- join
PART = []
for i, (low, W, slot) in enumerate(lows):
    me = low.data
    at = me.attributes.new('_slot', 'FLOAT', 'POINT')
    at.data.foreach_set('value', np.full(len(me.vertices), float(slot)))
    pa = me.attributes.new('part', 'INT', 'FACE')
    pa.data.foreach_set('value', np.full(len(me.polygons), i))
    # weights: at most 4 bones, normalised
    W = W.copy()
    if W.shape[1] > 4:
        drop = np.argsort(-W, 1)[:, 4:]
        np.put_along_axis(W, drop, 0.0, 1)
    W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
    for j, name in enumerate(DEFORM):
        nz = np.flatnonzero(W[:, j] > 0.003)
        if len(nz):
            vg = low.vertex_groups.get(name) or low.vertex_groups.new(name=name)
            for v in nz:
                vg.add([int(v)], float(W[v, j]), 'REPLACE')
    PART.append(low.name)
bpy.ops.object.select_all(action='DESELECT')
for low, _, _ in lows:
    low.select_set(True)
person = lows[0][0]
bpy.context.view_layer.objects.active = person
bpy.ops.object.join()
person.name = VARIANT
person.data.name = VARIANT
for p in person.data.polygons:
    p.use_smooth = True
person.data.calc_loop_triangles()
log(f'person: {len(person.data.loop_triangles)} tris, {len(person.data.vertices)} verts')

# ---------------------------------------------------------------------------------------------- UVs
DENSITY = {'ChenLiang_HeadClay_low': 3.2, 'Hands_low': 1.6, 'Eye_L_low': 2.5, 'Eye_R_low': 2.5, 'HairShell_low': 1.4}
activate(person)
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(72), island_margin=0.0, area_weight=0.0, scale_to_bounds=False)
bpy.ops.object.mode_set(mode='OBJECT')
me = person.data
uv = np.empty(len(me.loops) * 2)
me.uv_layers.active.data.foreach_get('uv', uv)
uv = uv.reshape(-1, 2)
part = np.empty(len(me.polygons), int)
me.attributes['part'].data.foreach_get('value', part)
loop_part = np.repeat(part, [p.loop_total for p in me.polygons])
for i, name in enumerate(PART):
    k = math.sqrt(DENSITY.get(name, 1.0))
    sel = loop_part == i
    if k != 1.0 and sel.any():
        c = uv[sel].mean(0)
        uv[sel] = c + (uv[sel] - c) * k
me.uv_layers.active.data.foreach_set('uv', uv.ravel())
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.select_all(action='SELECT')
bpy.ops.uv.pack_islands(rotate=True, margin=0.0025)
bpy.ops.object.mode_set(mode='OBJECT')

# ---------------------------------------------------------------------------------------------- bake
sc.render.engine = 'CYCLES'
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'METAL'
    prefs.get_devices()
    for d in prefs.devices:
        d.use = True
    sc.cycles.device = 'GPU'
except Exception as e:  # noqa: BLE001
    log('cpu bake', e)
sc.cycles.samples = 8
bk = sc.render.bake
bk.use_selected_to_active = True
bk.use_cage = False
bk.cage_extrusion = 0.006
bk.max_ray_distance = 0.014
bk.margin = 6
bk.margin_type = 'EXTEND'

bake_mat = bpy.data.materials.new('Person_' + VARIANT)
bake_mat.use_nodes = True
bake_mat.use_backface_culling = False
nt = bake_mat.node_tree
bsdf = nt.nodes['Principled BSDF']
imgs = {}
for key, cs in (('albedo', 'sRGB'),):
    im = bpy.data.images.new(f'{VARIANT}_{key}', TEX, TEX, alpha=False, float_buffer=False)
    im.colorspace_settings.name = cs
    n = nt.nodes.new('ShaderNodeTexImage')
    n.image = im
    n.name = key
    imgs[key] = (im, n)
person.data.materials.clear()
person.data.materials.append(bake_mat)


def hair_rgb(mat):
    """Albedo standing in for a Principled Hair BSDF (melanin model): eumelanin darkens, redness warms."""
    m, red = 0.9, 0.02
    for n in mat.node_tree.nodes:
        if n.type == 'BSDF_HAIR_PRINCIPLED':
            m = n.inputs['Melanin'].default_value
            red = n.inputs['Melanin Redness'].default_value
    # linear albedo by melanin, read off the studio renders: black ~#1b1714, mid brown, dark blond
    table = np.array([[0.0, 0.40, 0.31, 0.19], [0.28, 0.22, 0.15, 0.075], [0.55, 0.075, 0.048, 0.026],
                      [0.8, 0.022, 0.016, 0.011], [1.0, 0.011, 0.0085, 0.0066]])
    rgb = np.array([np.interp(m, table[:, 0], table[:, c]) for c in (1, 2, 3)])
    warm = np.array([1.0 + red * 0.5, 1.0, 1.0 - red * 0.5])
    return tuple(rgb * warm)


def emission_copy(mat, channel):
    """A copy of a source material that emits its base colour (or roughness) for baking."""
    m = mat.copy()
    nt = m.node_tree
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output) \
        if any(n.type == 'OUTPUT_MATERIAL' for n in nt.nodes) else nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Strength'].default_value = 1.0
    p = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    hairn = next((n for n in nt.nodes if n.type == 'BSDF_HAIR_PRINCIPLED'), None)
    if channel == 'albedo':
        if hairn is not None:
            rgb = hair_rgb(mat)
            grey = nt.nodes.new('ShaderNodeAttribute')
            grey.attribute_name = 'grey'
            mix = nt.nodes.new('ShaderNodeMix')
            mix.data_type = 'RGBA'
            mix.inputs['A'].default_value = (*rgb, 1)
            mix.inputs['B'].default_value = (0.50, 0.49, 0.47, 1)
            nt.links.new(grey.outputs['Fac'], mix.inputs['Factor'])
            nt.links.new(mix.outputs['Result'], em.inputs['Color'])
        elif p is not None:
            src = p.inputs['Base Color']
            if src.links:
                nt.links.new(src.links[0].from_socket, em.inputs['Color'])
            else:
                em.inputs['Color'].default_value = src.default_value
    else:
        if hairn is not None:
            v = 0.45
            em.inputs['Color'].default_value = (v, v, v, 1)
        elif p is not None:
            src = p.inputs['Roughness']
            if src.links:
                nt.links.new(src.links[0].from_socket, em.inputs['Color'])
            else:
                v = src.default_value
                em.inputs['Color'].default_value = (v, v, v, 1)
    for l in list(out.inputs['Surface'].links):
        nt.links.remove(l)
    nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
    if out.inputs.get('Displacement') is not None:
        for l in list(out.inputs['Displacement'].links):
            nt.links.remove(l)
    return m


def curves_proxy(ob):
    """Cycles bakes from meshes only: a mesh object whose geometry nodes turn the strands into thin tubes
    (3-sided, the strand's own radius), carrying the strands' attributes (grey) and material."""
    ng = bpy.data.node_groups.new(f'tubes_{ob.name}', 'GeometryNodeTree')
    ng.interface.new_socket(name='Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, Lk = ng.nodes, ng.links
    info = N.new('GeometryNodeObjectInfo')
    info.transform_space = 'RELATIVE'
    info.inputs['Object'].default_value = ob
    circ = N.new('GeometryNodeCurvePrimitiveCircle')
    circ.inputs['Resolution'].default_value = 3
    circ.inputs['Radius'].default_value = 1.0
    rad = N.new('GeometryNodeInputRadius')
    c2m = N.new('GeometryNodeCurveToMesh')
    Lk.new(info.outputs['Geometry'], c2m.inputs['Curve'])
    Lk.new(circ.outputs['Curve'], c2m.inputs['Profile Curve'])
    Lk.new(rad.outputs['Radius'], c2m.inputs['Scale'])
    sm = N.new('GeometryNodeSetMaterial')
    sm.inputs['Material'].default_value = ob.data.materials[0] if ob.data.materials else None
    Lk.new(c2m.outputs['Mesh'], sm.inputs['Geometry'])
    out = N.new('NodeGroupOutput')
    Lk.new(sm.outputs['Geometry'], out.inputs['Geometry'])
    me = bpy.data.meshes.new(ob.name + '_tubes')
    if ob.data.materials:
        me.materials.append(ob.data.materials[0])
    px = bpy.data.objects.new(ob.name + '_tubes', me)
    sc.collection.objects.link(px)
    md = px.modifiers.new('tubes', 'NODES')
    md.node_group = ng
    return px


bake_sources = [ob for ob in sources if ob.type in ('MESH', 'CURVE')] + \
               [curves_proxy(ob) for ob in sources if ob.type == 'CURVES']


def swap_materials(channel):
    saved = {}
    for ob in bake_sources:
        slots = ob.material_slots
        saved[ob.name] = [s.material for s in slots]
        for s in slots:
            if s.material is not None:
                s.material = emission_copy(s.material, channel)
    return saved


def restore_materials(saved):
    for ob in bake_sources:
        for s, m in zip(ob.material_slots, saved[ob.name]):
            tmp = s.material
            s.material = m
            if tmp is not None and tmp is not m:
                bpy.data.materials.remove(tmp)


def bake(kind, channel):
    im, node = imgs[channel]
    for n in nt.nodes:
        n.select = False
    node.select = True
    nt.nodes.active = node
    bpy.ops.object.select_all(action='DESELECT')
    for ob in bake_sources:
        ob.hide_set(False)
        ob.select_set(True)
    person.select_set(True)
    bpy.context.view_layer.objects.active = person
    t = time.time()
    bpy.ops.object.bake(type=kind, normal_space='TANGENT', use_clear=True)
    log(f'baked {channel} in {time.time() - t:.0f}s')


saved = swap_materials('albedo')
bake('EMIT', 'albedo')
restore_materials(saved)

# the shader the GLB carries: the albedo atlas, matte. (A baked tangent normal map was tried: at street
# distance the pores and weave only alias into moire, and thin shells flip patches; roughness differences
# between wool and skin are not worth a second texture either.)
nt.links.new(imgs['albedo'][1].outputs['Color'], bsdf.inputs['Base Color'])
bsdf.inputs['Roughness'].default_value = 0.78
bsdf.inputs['Metallic'].default_value = 0.0
for key, (im, _) in imgs.items():
    im.pack()

# slot base colours (sRGB hex): the mean baked albedo where the slot is, as Population.tsx expects
alb = np.array(imgs['albedo'][0].pixels[:]).reshape(TEX, TEX, 4)[..., :3]
slot_v = np.empty(len(me.vertices))
me.attributes['_slot'].data.foreach_get('value', slot_v)
slots = {}
for s in (1, 2, 3, 4):
    loops = [l for p in me.polygons for l in p.loop_indices if slot_v[me.loops[l].vertex_index] == s]
    if not loops:
        continue
    uvs = np.array([me.uv_layers.active.data[l].uv for l in loops[::7]])
    px = alb[np.clip((uvs[:, 1] * TEX).astype(int), 0, TEX - 1), np.clip((uvs[:, 0] * TEX).astype(int), 0, TEX - 1)]
    c = np.median(px, 0)                       # stored sRGB already (8-bit image in sRGB space)
    slots[str(s)] = '#' + ''.join(f'{int(round(v * 255)):02x}' for v in np.clip(c, 0, 1))
log('slots', slots)

# ---------------------------------------------------------------------------------------------- skeleton
# neutral rest frames (world), before the posed stance becomes the bind pose
MW = arm.matrix_world.copy()
NEUTRAL = {b.name: (MW @ b.matrix_local) for b in arm.data.bones}
for ob in list(sc.objects):
    if ob not in (arm, person) and ob.type != 'CAMERA' and ob.type != 'LIGHT':
        bpy.data.objects.remove(ob, do_unlink=True)
activate(arm)
bpy.ops.object.mode_set(mode='POSE')
bpy.ops.pose.select_all(action='SELECT')
bpy.ops.pose.visual_transform_apply()
for pb in arm.pose.bones:
    for c in list(pb.constraints):
        pb.constraints.remove(c)
bpy.ops.pose.armature_apply(selected=False)
bpy.ops.object.mode_set(mode='EDIT')
for eb in list(arm.data.edit_bones):
    if eb.name not in NAME:
        arm.data.edit_bones.remove(eb)
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for old, new in NAME.items():
    if arm.data.bones.get(old):
        arm.data.bones[old].name = new
    g = person.vertex_groups.get(old)
    if g:
        g.name = new
NEUTRAL = {NAME[k]: v for k, v in NEUTRAL.items() if k in NAME}
if PANELS:
    g = PANEL_GEOM
    activate(arm)
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm.data.edit_bones
    for k in range(PANELS):
        a = 2 * math.pi * k / PANELS
        d = Vector((math.cos(a), math.sin(a), 0))
        rh, rm = g['radii'][k]
        hinge = Vector((g['cx'], g['cy'], g['zk'])) + d * rh
        up = eb.new(f'skirt_{k}')
        up.head, up.tail = Vector((g['cx'], g['cy'], g['z0'])), hinge
        up.parent = eb['pelvis']
        lo = eb.new(f'skirt_{k}_lo')
        lo.head, lo.tail = hinge, Vector((g['cx'], g['cy'], g['hem'])) + d * rm
        lo.parent = up
        lo.use_connect = True
        for b_ in (up, lo):
            b_.align_roll(d)
    bpy.ops.object.mode_set(mode='OBJECT')
    # their neutral frames: carried with the pelvis from the bind pose back to the neutral rest
    Pb = arm.data.bones['pelvis'].matrix_local
    for n in PANEL_NAMES:
        NEUTRAL[n] = NEUTRAL['pelvis'] @ Pb.inverted() @ arm.data.bones[n].matrix_local
arm.name = 'Human.rig'
arm.data.name = 'Human.rig'
person.parent = arm
mod = person.modifiers.new('Armature', 'ARMATURE')
mod.object = arm
for pb in arm.pose.bones:
    pb.rotation_mode = 'QUATERNION'
log('bind pose set; bones:', len(arm.data.bones))

# ---------------------------------------------------------------------------------------------- retarget
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=SRC)
src = next(o for o in set(bpy.data.objects) - before if o.type == 'ARMATURE')
src_extras = {k: src[k] for k in src.keys() if not k.startswith('_')}
for o in set(bpy.data.objects) - before:
    if o is not src:
        bpy.data.objects.remove(o, do_unlink=True)
src.name = 'SRC'
clips = [t.name for t in src.animation_data.nla_tracks]
acts = {n: bpy.data.actions[n] for n in clips}
for n, a in acts.items():
    a.name = 'SRC_' + n                    # the retargeted clips take the plain names
for t in list(src.animation_data.nla_tracks):
    src.animation_data.nla_tracks.remove(t)

SB = src.data.bones
TB = arm.data.bones


def rot3(M):
    return M.to_3x3().normalized()


order = []
stack = [b for b in TB if b.parent is None]
while stack:
    b = stack.pop(0)
    order.append(b.name)
    stack.extend(b.children)

REST = {n: TB[n].matrix_local.copy() for n in order}            # bind (posed) rest, armature = world now
SREST = {n: src.matrix_world @ SB[n].matrix_local for n in order if SB.get(n)}
ALIGN = {}
for n in order:
    if n not in SREST:
        continue
    dt = rot3(NEUTRAL[n]).col[1]
    ds = rot3(SREST[n]).col[1]
    ALIGN[n] = dt.rotation_difference(ds).to_matrix() @ rot3(NEUTRAL[n])   # the target bone at the source's rest
hip_t = np.mean([NEUTRAL[f'thigh_{s}'].translation.z for s in 'lr'])
hip_s = np.mean([SREST[f'thigh_{s}'].translation.z for s in 'lr'])
K = hip_t / hip_s
HIP_T = (NEUTRAL['thigh_l'].translation + NEUTRAL['thigh_r'].translation) / 2
HIP_S = (SREST['thigh_l'].translation + SREST['thigh_r'].translation) / 2
log(f'hip height {hip_t:.3f} vs source {hip_s:.3f}: scale {K:.3f}')

def FINGER(n):
    """Fingers keep the bind pose's relaxed curl (the source's own hand shape spread them like claws)."""
    return n.split('_')[0] in ('thumb', 'index', 'middle', 'ring', 'pinky')


made = []
for clip in clips:
    act = acts[clip]
    src.animation_data.action = act
    if hasattr(src.animation_data, 'action_slot') and act.slots:
        src.animation_data.action_slot = act.slots[0]
    f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
    frames = []
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        frames.append({n: src.matrix_world @ src.pose.bones[n].matrix for n in SREST})
    # keep the feet on the ground: the lowest ankle over the clip sits where the bind pose's does
    new = bpy.data.actions.new(clip)
    arm.animation_data_create()
    arm.animation_data.action = new
    poses = []
    for fr in frames:
        M = {}
        for n in order:
            b = TB[n]
            if n in fr and not FINGER(n):
                R = rot3(fr[n]) @ rot3(SREST[n]).inverted() @ ALIGN[n]
            elif b.parent is not None:          # keeps its bind-pose rotation relative to the parent
                R = rot3(M[b.parent.name]) @ rot3(REST[b.parent.name]).inverted() @ rot3(REST[n])
            else:
                R = rot3(REST[n])
            if n == 'pelvis' and clip == 'Sit':
                # seated: the hip joints sit where the source's do (the seat height is the cart's, not scaled)
                tr = fr[n].translation + (NEUTRAL[n].translation - HIP_T) - (SREST[n].translation - HIP_S)
            elif b.parent is None or n == 'pelvis':
                d = (fr[n].translation - SREST[n].translation) * K if n in fr else Vector()
                base = NEUTRAL[n].translation if n == 'pelvis' else REST[n].translation
                tr = base + d
            else:
                pm = M[b.parent.name]
                tr = (pm @ (REST[b.parent.name].inverted() @ REST[n])).translation
            M[n] = Matrix.Translation(tr) @ R.to_4x4()
        poses.append(M)
    if clip != 'Sit':
        ank = min(min(P[f'foot_{s}'].translation.z for s in 'lr') for P in poses)
        dz = min(REST[f'foot_{s}'].translation.z for s in 'lr') - ank
    else:
        dz = 0.0
    for i, M in enumerate(poses):
        f = f0 + i
        M['pelvis'].translation.z += dz          # rotations below do not depend on it
        for n in order:
            b = TB[n]
            pb = arm.pose.bones[n]
            if b.parent is None:
                basis = REST[n].inverted() @ M[n]
            else:
                basis = (M[b.parent.name] @ (REST[b.parent.name].inverted() @ REST[n])).inverted() @ M[n]
            pb.rotation_quaternion = basis.to_quaternion()
            pb.keyframe_insert('rotation_quaternion', frame=f, group=n)
            if b.parent is None or n == 'pelvis':
                pb.location = basis.translation
                pb.keyframe_insert('location', frame=f, group=n)
    log(f'retargeted {clip}: frames {f0}-{f1}, foot dz {dz * 1000:.0f} mm')
    made.append((new, f1))

arm.animation_data.action = None
for pb in arm.pose.bones:
    pb.matrix_basis = Matrix()
for act, n in made:
    tr = arm.animation_data.nla_tracks.new()
    tr.name = act.name
    st = tr.strips.new(act.name, 0, act)
    st.frame_end = n
bpy.data.objects.remove(src, do_unlink=True)

# ---------------------------------------------------------------------------------------------- extras, LOD1, export
walks = json.loads(src_extras.get('walks', '{}')) if isinstance(src_extras.get('walks'), str) else {}
for k in walks:
    walks[k]['v'] = round(walks[k]['v'] * K, 3)
for k in [k for k in arm.keys() if k not in ('_RNA_UI',)]:
    del arm[k]                      # stale studio extras (face_target, ...)
arm['variant'] = VARIANT
arm['native'] = PZ['id']
arm['walk_speed'] = round(float(src_extras.get('walk_speed', 1.0)) * K, 3)
if walks:
    arm['walks'] = json.dumps(walks)
arm['slots'] = slots

lod = person.copy()
lod.data = person.data.copy()
lod.name = f'{VARIANT}_lod1'
lod.data.name = lod.name
sc.collection.objects.link(lod)
for m in list(lod.modifiers):
    if m.type != 'ARMATURE':
        lod.modifiers.remove(m)
dm = lod.modifiers.new('dec', 'DECIMATE')
dm.ratio = 0.2
activate(lod)
bpy.ops.object.modifier_move_to_index(modifier='dec', index=0)
bpy.ops.object.modifier_apply(modifier='dec')
lod.data.calc_loop_triangles()

bpy.ops.object.select_all(action='DESELECT')
for o in (arm, person, lod):
    o.select_set(True)
bpy.context.view_layer.objects.active = arm
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_image_format='WEBP',
                          export_image_quality=82, export_morph=False, export_apply=False, export_skins=True,
                          export_attributes=True, export_extras=True, export_animations=True,
                          export_animation_mode='NLA_TRACKS', export_force_sampling=True,
                          export_optimize_animation_size=True, export_def_bones=False)
person.data.calc_loop_triangles()
log(f'GLB {OUT}: {os.path.getsize(OUT) // 1024} KB, {len(person.data.loop_triangles)} tris, '
    f'lod1 {len(lod.data.loop_triangles)}, clips {[a.name for a, _ in made]}, {time.time() - T0:.0f}s')
if PREVIEW:
    os.makedirs(PREVIEW, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(PREVIEW, f'{VARIANT}_game.blend'), compress=True)
