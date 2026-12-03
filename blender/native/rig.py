"""
Stage 3: armature (from the same joints the body was sculpted around), automatic weights, and a relaxed pose:
weight on his left leg, hips tilted and turned a little, shoulders uneven, head inclined, arms hanging with the
elbows soft and the fingers curled as hands rest. Feet are held by IK so they stay planted.
  blender -b --factory-startup --python blender/native/rig.py -- IN.blend OUT.blend
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import anatomy as A  # noqa: E402
from lib import activate, collection, log  # noqa: E402

argv = sys.argv[sys.argv.index('--') + 1:]
IN, OUT = os.path.abspath(argv[0]), os.path.abspath(argv[1])
bpy.ops.wm.open_mainfile(filepath=IN)
body = bpy.data.objects['Body']
root = bpy.data.collections['ChenLiang']
J = A.J


def build_armature():
    arm = bpy.data.armatures.new('Armature')
    ob = bpy.data.objects.new('Armature', arm)
    collection('Rig', root).objects.link(ob)
    activate(ob)
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm.edit_bones

    def bone(name, h, t, parent=None, roll_up=(0, -1, 0), connect=False):
        b = eb.new(name)
        b.head, b.tail = Vector(h), Vector(t)
        b.align_roll(Vector(roll_up))
        if parent:
            b.parent = eb[parent]
            b.use_connect = connect
        return b
    bone('root', (0, 0, 0), (0, 0.25, 0), roll_up=(0, 0, 1))
    bone('pelvis', J['pelvis'], J['spine1'], 'root')
    bone('spine1', J['spine1'], J['spine2'], 'pelvis', connect=True)
    bone('spine2', J['spine2'], J['chest'], 'spine1', connect=True)
    bone('chest', J['chest'], J['neck'], 'spine2', connect=True)
    bone('neck', J['neck'], J['head'], 'chest', connect=True)
    bone('head', J['head'], J['head_top'], 'neck', connect=True)
    for s, t in ((1, 'L'), (-1, 'R')):
        bone(f'clavicle_{t}', J[f'clavicle_{t}'], J[f'shoulder_{t}'], 'chest')
        bone(f'upperarm_{t}', J[f'shoulder_{t}'], J[f'elbow_{t}'], f'clavicle_{t}', connect=True)
        bone(f'forearm_{t}', J[f'elbow_{t}'], J[f'wrist_{t}'], f'upperarm_{t}', connect=True)
        wr, a, n, w = A.hand_frame(s)
        bone(f'hand_{t}', wr, wr + a * 0.095, f'forearm_{t}', roll_up=tuple(-n), connect=True)
        for fname, ch in A.finger_chains(s).items():
            prev = f'hand_{t}'
            for i in range(len(ch) - 1):
                nm = f'{fname}{i + 1}_{t}'
                bone(nm, ch[i], ch[i + 1], prev, roll_up=tuple(-n), connect=i > 0)
                prev = nm
        bone(f'thigh_{t}', J[f'hip_{t}'], J[f'knee_{t}'], 'pelvis', roll_up=(0, -1, 0))
        bone(f'shin_{t}', J[f'knee_{t}'], J[f'ankle_{t}'], f'thigh_{t}', roll_up=(0, -1, 0), connect=True)
        bone(f'foot_{t}', J[f'ankle_{t}'], J[f'ball_{t}'], f'shin_{t}', roll_up=(0, 0, 1), connect=True)
        bone(f'toe_{t}', J[f'ball_{t}'], J[f'toe_{t}'], f'foot_{t}', roll_up=(0, 0, 1), connect=True)
        # IK controls (not deforming): foot targets and knee poles
        bone(f'IK_foot_{t}', J[f'ankle_{t}'], J[f'ball_{t}'], 'root', roll_up=(0, 0, 1))  # same axes as the foot, so its rotation can be copied
        bone(f'pole_knee_{t}', J[f'knee_{t}'] + (0, -0.45, 0), J[f'knee_{t}'] + (0, -0.53, 0), 'root', roll_up=(0, 0, 1))
    for b in eb:
        b.use_deform = not (b.name.startswith('IK_') or b.name.startswith('pole_') or b.name == 'root')
    bpy.ops.object.mode_set(mode='POSE')
    for t in ('L', 'R'):
        c = ob.pose.bones[f'shin_{t}'].constraints.new('IK')
        c.target, c.subtarget = ob, f'IK_foot_{t}'
        c.pole_target, c.pole_subtarget = ob, f'pole_knee_{t}'
        c.pole_angle = math.radians(-90)
        c.chain_count = 2
        cr = ob.pose.bones[f'foot_{t}'].constraints.new('COPY_ROTATION')
        cr.target, cr.subtarget = ob, f'IK_foot_{t}'
        cr.mix_mode = 'REPLACE'
        cr.target_space = cr.owner_space = 'WORLD'
    bpy.ops.object.mode_set(mode='OBJECT')
    ob.show_in_front = True
    log(f'armature: {len(arm.bones)} bones')
    return ob


def fill_unweighted(arm):
    """Deterministic rest-space segment weights for open-neck native body meshes.

    Heat diffusion can reject the cropped neck boundary. Fill only unweighted
    vertices, with four closest deform segments and tighter support at fingers.
    Quantised weights sum to 255 exactly; batch assignment keeps this practical.
    """
    bones = [b for b in arm.data.bones if b.use_deform]
    valid = {body.vertex_groups[b.name].index for b in bones}
    ids = [v.index for v in body.data.vertices if sum(g.weight for g in v.groups if g.group in valid) < 1e-6]
    if not ids:
        return
    P = np.array([body.data.vertices[i].co for i in ids])
    M = np.array(arm.matrix_world.inverted() @ body.matrix_world)
    P = P @ M[:3, :3].T + M[:3, 3]
    D = np.empty((len(P), len(bones)), dtype=np.float32)
    for i, b in enumerate(bones):
        a, d = np.array(b.head_local), np.array(b.tail_local - b.head_local)
        t = np.clip(((P - a) @ d) / np.dot(d, d), 0, 1)
        D[:, i] = np.sum((P - a - t[:, None] * d) ** 2, axis=1)
    nearest = np.argpartition(D, 3, axis=1)[:, :4]
    ds = np.take_along_axis(D, nearest, axis=1)
    sigma = np.full(len(P), .022)
    for side in (1, -1):
        wr, axis, _, _ = A.hand_frame(side)
        rel = P - wr
        hand = (rel @ axis > -.012) & (np.linalg.norm(rel, axis=1) < .19)
        sigma[hand] = .006
    w = np.exp(-(ds - ds.min(axis=1)[:, None]) / (2 * sigma[:, None] ** 2))
    w /= w.sum(axis=1)[:, None]
    q = np.rint(w * 255).astype(int)
    rows = np.arange(len(q)); q[rows, np.argmax(w, axis=1)] += 255 - q.sum(axis=1)
    original_ids = np.asarray(ids)
    for i, b in enumerate(bones):
        vals = np.sum(np.where(nearest == i, q, 0), axis=1)
        vg = body.vertex_groups[b.name]
        for value in np.unique(vals[vals > 0]):
            vg.add(original_ids[vals == value].tolist(), float(value) / 255, 'REPLACE')
    missing = sum(not any(g.weight > 1e-6 and g.group in valid for g in v.groups) for v in body.data.vertices)
    if missing:
        raise RuntimeError(f'{missing} body vertices remain unweighted')
    log(f'filled rest-segment weights for {len(ids)} vertices; unweighted={missing}')


def skin(arm):
    activate(body)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    fill_unweighted(arm)
    mod = [m for m in body.modifiers if m.type == 'ARMATURE'][0]
    mod.use_deform_preserve_volume = True
    groups = {g.name for g in body.vertex_groups}
    log(f'weights: {len(groups)} groups; empty for:', [b.name for b in arm.data.bones if b.use_deform and b.name not in groups])
    # eyes, brows, lashes and hair ride on the head bone
    for name in ('ChenLiang_HeadClay', 'Eye_L', 'Eye_R', 'Cornea_L', 'Cornea_R', 'Brows', 'Lashes', 'Hair'):
        o = bpy.data.objects.get(name)
        if not o:
            continue
        mw = o.matrix_world.copy()
        o.parent = arm
        o.parent_type = 'BONE'
        o.parent_bone = 'head'
        o.matrix_world = mw


def rotate(arm, name, axis, deg, pivot=None):
    """Rotate a pose bone about a world axis through its head (or a pivot), in armature space."""
    pb = arm.pose.bones[name]
    bpy.context.view_layer.update()
    M = pb.matrix.copy()
    p = Vector(pivot) if pivot is not None else M.to_translation()
    R = Matrix.Translation(p) @ Matrix.Rotation(math.radians(deg), 4, Vector(axis).normalized()) @ Matrix.Translation(-p)
    pb.matrix = R @ M
    bpy.context.view_layer.update()


def aim(arm, name, target):
    """Rotate a pose bone about its head so its tail points at target (armature space)."""
    bpy.context.view_layer.update()
    pb = arm.pose.bones[name]
    cur = (pb.tail - pb.head).normalized(); want = (target - pb.head).normalized()
    ax = cur.cross(want)
    if ax.length > 1e-7:
        rotate(arm, name, ax, math.degrees(cur.angle(want)))


def pose(arm):
    activate(arm)
    bpy.ops.object.mode_set(mode='POSE')
    P = arm.pose.bones
    X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
    # the stance is written for his left leg bearing the weight; m = -1 mirrors it for the right
    from persona import P as PZ
    m = 1 if PZ['stand'] == 'L' else -1
    S, F = ('L', 'R') if m == 1 else ('R', 'L')
    # feet: the standing foot under the body, the free one a little forward and turned out
    P[f'IK_foot_{F}'].location = (0, 0, 0)
    rotate(arm, f'IK_foot_{F}', Z, -9 * m)
    bpy.context.view_layer.update()
    pr = P[f'IK_foot_{F}']
    pr.matrix = Matrix.Translation(Vector((-0.012 * m, -0.05, 0.004))) @ pr.matrix
    rotate(arm, f'IK_foot_{S}', Z, 4 * m)
    # hips: over the standing leg, the other hip dropped, turned a touch away
    P['pelvis'].matrix = Matrix.Translation(Vector((0.046 * m, 0.004, -0.017))) @ P['pelvis'].matrix
    rotate(arm, 'pelvis', Y, -6.0 * m)
    rotate(arm, 'pelvis', Z, -4.0 * m)
    # spine answers the hips: leans back over the standing leg, chest turns back, shoulders tilt the other way
    rotate(arm, 'spine1', Y, 2.8 * m)
    rotate(arm, 'spine2', Y, 1.4 * m)
    rotate(arm, 'spine2', Z, 2.5 * m)
    rotate(arm, 'chest', Y, 3.6 * m)
    rotate(arm, 'chest', X, -1.5)
    rotate(arm, f'clavicle_{S}', (0, -1, 0), 3.0 * m)
    rotate(arm, f'clavicle_{F}', (0, -1, 0), -1.5 * m)
    # head: inclined toward the free side, turned slightly, chin a little down
    rotate(arm, 'neck', Y, -2.5 * m)
    rotate(arm, 'head', Y, -3.5 * m)
    rotate(arm, 'head', Z, 6.0 * m)
    rotate(arm, 'head', X, 3.0)
    # arms: aimed at targets, not stepped by angles. A relaxed arm hangs at the side: the elbow close to
    # the waist, the wrist beside the thigh (just clear of the coat), palm toward the thigh, thumb forward.
    # A little asymmetry: his right arm (the free-leg side) hangs a touch further forward and more bent.
    targets = {'L': ((0.192, 0.006, 1.118), (0.232, -0.012, 0.862), -0.30),
               'R': ((-0.190, -0.004, 1.120), (-0.228, -0.060, 0.874), -0.20)}
    if m == -1:                                       # mirrored stance: the arms swap roles
        mir = lambda v: (-v[0], v[1], v[2])
        targets = {'L': (mir(targets['R'][0]), mir(targets['R'][1]), targets['R'][2]),
                   'R': (mir(targets['L'][0]), mir(targets['L'][1]), targets['L'][2])}
    for s, t in ((1, 'L'), (-1, 'R')):
        el_t, wr_t, thumb_in = targets[t]
        # the targets are relative to the shoulder, which the hips and spine have already moved
        bpy.context.view_layer.update()
        d_sh = P[f'upperarm_{t}'].head - arm.data.bones[f'upperarm_{t}'].head_local
        d_sh.x = 0.0                                  # sideways the hands stay clear of the coat, wherever the shoulder went
        if PZ['id'] != 'chen' and t == S:
            d_sh.x = 0.046 * m                        # ...but the coat moves with the hips toward the standing leg,
                                                      # so that hand goes with it (the other has room already)
        aim(arm, f'upperarm_{t}', Vector(el_t) + d_sh)
        # the forearm is aimed straight at the wrist target. (Bending only about the elbow hinge cannot
        # reach a wrist beside the thigh from this upper-arm direction; the bends here are 5-12 degrees,
        # so the small off-hinge part does not show.)
        aim(arm, f'forearm_{t}', Vector(wr_t) + d_sh)
        # twist the forearm about its own axis until the thumb side of the hand points forward
        bpy.context.view_layer.update()
        fa = P[f'forearm_{t}']; ax = (fa.tail - fa.head).normalized()
        w = (P[f'index1_{t}'].head - P[f'pinky1_{t}'].head)
        want = Vector((s * thumb_in * 0.25, -1.0, 0.0))
        def flat(v):
            v = v - ax * v.dot(ax); return v.normalized()
        wf, tf = flat(w), flat(want)
        ang = math.degrees(math.atan2(wf.cross(tf).dot(ax), wf.dot(tf)))
        rotate(arm, f'forearm_{t}', ax, ang)
        rotate(arm, f'hand_{t}', (P[f'hand_{t}'].matrix.to_3x3() @ Vector((1, 0, 0))).normalized(), -6)
        # fingers drawn in together (the A-pose hand is splayed), about halfway toward the middle finger
        bpy.context.view_layer.update()
        dm = (P[f'middle1_{t}'].tail - P[f'middle1_{t}'].head).normalized()
        for fname, k in (('index', .55), ('ring', .55), ('pinky', .5)):
            b = P[f'{fname}1_{t}']
            df = (b.tail - b.head).normalized()
            ax = df.cross(dm)
            if ax.length > 1e-6:
                rotate(arm, b.name, ax, k * math.degrees(df.angle(dm)))
        # a hand at rest: each finger a little more curled than the one before, most at the middle joint
        for fname, curl in (('index', (10, 16, 8)), ('middle', (12, 19, 9)), ('ring', (14, 21, 10)), ('pinky', (17, 23, 11))):
            for i in (1, 2, 3):
                b = P[f'{fname}{i}_{t}']
                # flex every finger about the middle finger's hinge (the index bones' roll differs, so
                # their own x axis bent the index sideways and left it pointing)
                mb = P[f'middle{i}_{t}']                  # (not m: m is the stance mirror)
                hinge = (mb.matrix.to_3x3() @ Vector((1, 0, 0))).normalized()
                rotate(arm, b.name, hinge, -curl[i - 1] * (1.0 if s > 0 else 1.1))
        # the thumb keeps the relaxed set it was sculpted with (rotating its base folds the web of the
        # hand); only its joints soften a little. Flexing them more swings the tip across the palm.
        # the sculpted thumb curls across the palm; with the palm toward the thigh that points it at the
        # body. Turn it about the hand's long axis toward the front (opposition, not adduction, so the web
        # of the hand is not folded) and straighten its joints a little.
        bpy.context.view_layer.update()
        hb = P[f'hand_{t}']; ha = (hb.tail - hb.head).normalized()
        tip = P[f'thumb3_{t}'].tail - P[f'thumb1_{t}'].head
        tf = (tip - ha * tip.dot(ha)).normalized()
        fw = Vector((s * 0.15, -1.0, 0.0)); fw = (fw - ha * fw.dot(ha)).normalized()
        ang = math.degrees(math.atan2(tf.cross(fw).dot(ha), tf.dot(fw)))
        rotate(arm, f'thumb1_{t}', ha, 0.6 * ang)
        # then let it hang: swing it down toward the line of the hand (it jutted forward almost level)
        bpy.context.view_layer.update()
        th = P[f'thumb1_{t}']; dt = (th.tail - th.head).normalized()
        side = dt.cross(ha)
        if side.length > 1e-6:
            rotate(arm, th.name, side, 0.30 * math.degrees(dt.angle(ha)))
        for i, c in ((2, 5), (3, 7)):                 # a slight bend at each joint
            b = P[f'thumb{i}_{t}']
            hinge = (b.matrix.to_3x3() @ Vector((1, 0, 0))).normalized()
            rotate(arm, b.name, hinge, -c)
    bpy.ops.object.mode_set(mode='OBJECT')
    # keep him on the ground: lowest point of the posed body at z = 0
    dg = bpy.context.evaluated_depsgraph_get()
    me = body.evaluated_get(dg).to_mesh()
    zmin = min((body.matrix_world @ v.co).z for v in me.vertices)
    body.evaluated_get(dg).to_mesh_clear()
    arm.location.z -= zmin
    log(f'posed; lifted by {-zmin * 1000:.1f} mm to stand on the floor')
    arm['face_target'] = list((arm.matrix_world @ arm.pose.bones['head'].head) + Vector((0, -0.05, 0.065)))


def soften_thumb_web(arm, radius=0.035, iters=10):
    """Smooth the weights where the thumb meets the hand (a steep hand/thumb1 boundary folds the web of
    the hand into a crease when the thumb is drawn down). Local Laplacian smoothing over the mesh, only
    near each thumb root, keeping every vertex's total weight for these groups unchanged."""
    me = body.data
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    E = np.empty(len(me.edges) * 2, dtype=np.int64); me.edges.foreach_get('vertices', E); E = E.reshape(-1, 2)
    for t in ('L', 'R'):
        names = [n for n in (f'thumb1_{t}', f'thumb2_{t}', f'hand_{t}', f'index1_{t}') if body.vertex_groups.get(n)]
        root = np.array(arm.data.bones[f'thumb1_{t}'].head_local)
        region = np.flatnonzero(np.linalg.norm(co - root, axis=1) < radius)
        if not len(region):
            continue
        pos = -np.ones(len(co), dtype=np.int64); pos[region] = np.arange(len(region))
        e = E[(pos[E[:, 0]] >= 0) & (pos[E[:, 1]] >= 0)]
        i0, i1 = pos[e[:, 0]], pos[e[:, 1]]
        W = np.zeros((len(region), len(names)))
        gidx = {body.vertex_groups[n].index: k for k, n in enumerate(names)}
        for r, vi in enumerate(region):
            for g in me.vertices[vi].groups:
                if g.group in gidx:
                    W[r, gidx[g.group]] = g.weight
        total = W.sum(1, keepdims=True)
        deg = np.bincount(i0, minlength=len(region)) + np.bincount(i1, minlength=len(region))
        # fade the smoothing out toward the edge of the region so it blends into the untouched weights
        fade = 1 - np.clip(np.linalg.norm(co[region] - root, axis=1) / radius, 0, 1) ** 2
        for _ in range(iters):
            acc = np.zeros_like(W)
            np.add.at(acc, i0, W[i1]); np.add.at(acc, i1, W[i0])
            avg = acc / np.maximum(deg, 1)[:, None]
            W = W + (0.5 * fade)[:, None] * (avg - W)
        W = W / np.maximum(W.sum(1, keepdims=True), 1e-9) * total
        for k, n in enumerate(names):
            vg = body.vertex_groups[n]
            for r, vi in enumerate(region):
                if W[r, k] > 1e-4:
                    vg.add([int(vi)], float(W[r, k]), 'REPLACE')
                else:
                    vg.remove([int(vi)])
    log('thumb web weights smoothed')


a = build_armature()
skin(a)
soften_thumb_web(a)
pose(a)
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
log('saved', OUT)
