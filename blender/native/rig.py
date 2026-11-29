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


def skin(arm):
    activate(body)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    mod = [m for m in body.modifiers if m.type == 'ARMATURE'][0]
    mod.use_deform_preserve_volume = True
    groups = {g.name for g in body.vertex_groups}
    log(f'weights: {len(groups)} groups; empty for:', [b.name for b in arm.data.bones if b.use_deform and b.name not in groups])
    # eyes, brows, lashes and hair ride on the head bone
    for name in ('Eye_L', 'Eye_R', 'Cornea_L', 'Cornea_R', 'Brows', 'Lashes', 'Hair'):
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


def pose(arm):
    activate(arm)
    bpy.ops.object.mode_set(mode='POSE')
    P = arm.pose.bones
    X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
    # feet: his left (weight-bearing) under the body, the right a little forward and turned out
    P['IK_foot_R'].location = (0, 0, 0)
    rotate(arm, 'IK_foot_R', Z, -9)
    bpy.context.view_layer.update()
    pr = P['IK_foot_R']
    pr.matrix = Matrix.Translation(Vector((-0.012, -0.05, 0.004))) @ pr.matrix
    rotate(arm, 'IK_foot_L', Z, 4)
    # hips: over the left leg, the right hip dropped, turned a touch to his right
    P['pelvis'].matrix = Matrix.Translation(Vector((0.028, 0.004, -0.012))) @ P['pelvis'].matrix
    rotate(arm, 'pelvis', Y, -3.2)
    rotate(arm, 'pelvis', Z, -4.0)
    # spine answers the hips: leans back over the standing leg, chest turns back, shoulders tilt the other way
    rotate(arm, 'spine1', Y, 2.2)
    rotate(arm, 'spine2', Y, 1.4)
    rotate(arm, 'spine2', Z, 2.5)
    rotate(arm, 'chest', Y, 1.2)
    rotate(arm, 'chest', X, -1.5)
    rotate(arm, 'clavicle_L', (0, -1, 0), 3.0)
    rotate(arm, 'clavicle_R', (0, -1, 0), -1.5)
    # head: inclined to his right, turned slightly, chin a little down
    rotate(arm, 'neck', Y, -2.5)
    rotate(arm, 'head', Y, -3.5)
    rotate(arm, 'head', Z, 6.0)
    rotate(arm, 'head', X, 3.0)
    # arms: from the A-pose down to hanging, a little away from the body, elbows soft, palms toward the thighs
    for s, t in ((1, 'L'), (-1, 'R')):
        rotate(arm, f'upperarm_{t}', (0, -s, 0), -(36 if s > 0 else 34))
        rotate(arm, f'upperarm_{t}', X, 4)                                # a little forward
        fa = P[f'forearm_{t}']
        bpy.context.view_layer.update()
        hinge = (fa.matrix.to_3x3() @ Vector((1, 0, 0))).normalized()     # elbow hinge = bone's local x
        rotate(arm, f'forearm_{t}', hinge, -(14 if s > 0 else 18))
        ax = (P[f'forearm_{t}'].tail - P[f'forearm_{t}'].head).normalized()
        rotate(arm, f'forearm_{t}', ax, s * 28)                           # pronation toward the thigh
        rotate(arm, f'hand_{t}', (P[f'hand_{t}'].matrix.to_3x3() @ Vector((1, 0, 0))).normalized(), -8)
        for fname, base_curl in (('index', 10), ('middle', 14), ('ring', 18), ('pinky', 22)):
            for i in (1, 2, 3):
                b = P[f'{fname}{i}_{t}']
                hinge = (b.matrix.to_3x3() @ Vector((1, 0, 0))).normalized()
                rotate(arm, b.name, hinge, -(base_curl + 4 * i) * (1.0 if s > 0 else 1.15))
        for i in (2, 3):
            b = P[f'thumb{i}_{t}']
            hinge = (b.matrix.to_3x3() @ Vector((1, 0, 0))).normalized()
            rotate(arm, b.name, hinge, -10)
    bpy.ops.object.mode_set(mode='OBJECT')
    # keep him on the ground: lowest point of the posed body at z = 0
    dg = bpy.context.evaluated_depsgraph_get()
    me = body.evaluated_get(dg).to_mesh()
    zmin = min((body.matrix_world @ v.co).z for v in me.vertices)
    body.evaluated_get(dg).to_mesh_clear()
    arm.location.z -= zmin
    log(f'posed; lifted by {-zmin * 1000:.1f} mm to stand on the floor')
    arm['face_target'] = list((arm.matrix_world @ arm.pose.bones['head'].head) + Vector((0, -0.05, 0.065)))


a = build_armature()
skin(a)
pose(a)
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
log('saved', OUT)
