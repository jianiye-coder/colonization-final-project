"""
Stage 4: clothes, simulated. A dark wool student tunic (stand collar, five brass buttons) and straight trousers,
cut from the body's own surface by anatomical region, eased off the skin and smoothed, then dressed by
Blender's cloth solver while the armature moves from the A-pose into the final pose (gravity, collisions,
self-collision). Cloth shoes with a white sole. Thickness by Solidify; seams and the serge weave in the shader.
  blender -b --factory-startup --python blender/native/cloth.py -- IN.blend OUT.blend
"""
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import anatomy as A  # noqa: E402
from lib import activate, collection, log  # noqa: E402

POSE_F, END_F = 30, 52
J = A.J


# ------------------------------------------------------------------ animate rest -> pose, so the cloth can be dressed
def key_pose():
    activate(arm)
    bpy.ops.object.mode_set(mode='POSE')
    sc.frame_set(POSE_F)
    for pb in arm.pose.bones:
        pb.rotation_mode = 'QUATERNION'
        pb.keyframe_insert('location', frame=POSE_F)
        pb.keyframe_insert('rotation_quaternion', frame=POSE_F)
    saved = {pb.name: (pb.location.copy(), pb.rotation_quaternion.copy()) for pb in arm.pose.bones}
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0)
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.keyframe_insert('location', frame=1)
        pb.keyframe_insert('rotation_quaternion', frame=1)
    for name, (l, q) in saved.items():
        arm.pose.bones[name].location, arm.pose.bones[name].rotation_quaternion = l, q
    arm.keyframe_insert('location', frame=POSE_F)
    z = arm.location.z
    arm.location.z = 0
    arm.keyframe_insert('location', frame=1)
    arm.location.z = z
    bpy.ops.object.mode_set(mode='OBJECT')
    for fc in arm.animation_data.action.fcurves if hasattr(arm.animation_data.action, 'fcurves') else []:
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'
    sc.frame_start, sc.frame_end = 1, END_F


# ------------------------------------------------------------------ garment shells from the body surface
def region_labels(P):
    parts = {p.name: p for p in A.body_parts()}
    names = list(parts)
    D = np.stack([parts[n].fn(P) for n in names], 1)
    return np.array(names)[np.argmin(D, 1)]


def along(P, a, b):
    a, b = np.asarray(a), np.asarray(b)
    return ((P - a) @ (b - a)) / np.dot(b - a, b - a)


def shell(name, select, ease, smooth_iters=24, extra_inflate=None):
    """Copy the body faces chosen by select(face_centres, labels), smooth away anatomy, push out by `ease` (m)."""
    me = body.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    C = np.array([f.calc_center_median() for f in bm.faces])
    lab = region_labels(C)
    keep = select(C, lab)
    bmesh.ops.delete(bm, geom=[f for f, k in zip(bm.faces, keep) if not k], context='FACES')
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context='VERTS')
    gm = bpy.data.meshes.new(name)
    bm.to_mesh(gm)
    bm.free()
    ob = bpy.data.objects.new(name, gm)
    c_cloth.objects.link(ob)
    activate(ob)
    sm = ob.modifiers.new('smooth', 'SMOOTH')
    sm.factor, sm.iterations = 0.8, smooth_iters
    bpy.ops.object.modifier_apply(modifier='smooth')
    # push out along the normals (more where cloth hangs free: a hint of ease below the chest and at the seat)
    bm = bmesh.new()
    bm.from_mesh(gm)
    bm.normal_update()
    for v in bm.verts:
        e = ease + (extra_inflate(v.co) if extra_inflate else 0.0)
        v.co += v.normal * e
    bm.to_mesh(gm)
    bm.free()
    bpy.ops.object.shade_smooth()
    log(f'{name}: {len(gm.vertices)} verts')
    return ob


def tunic_select(C, lab):
    keep = np.zeros(len(C), bool)
    keep |= (lab == 'torso') & (C[:, 2] > 0.79)
    keep |= (lab == 'neck') & (C[:, 2] < 1.452)
    for t in ('L', 'R'):
        u = along(C, J[f'shoulder_{t}'], J[f'wrist_{t}'])
        keep |= (lab == f'arm_{t}') & (u < 0.955)
    return keep


def trouser_select(C, lab):
    keep = np.zeros(len(C), bool)
    keep |= (lab == 'torso') & (C[:, 2] < 1.0)
    for t in ('L', 'R'):
        u = along(C, J[f'hip_{t}'], J[f'ankle_{t}'])
        keep |= (lab == f'leg_{t}') & (u < 0.93)
    return keep


def collar(tunic):
    """A stand collar: a band around the base of the neck, open a finger's width at the front."""
    bm = bmesh.new()
    rings = []
    for k, (z, grow) in enumerate(((1.446, 0.016), (1.468, 0.002), (1.488, -0.0030))):   # flared foot overlaps the coat
        ring = []
        for i in range(56):
            a = np.radians(8 + i * (344 / 55))                         # gap at the front (angle 0 = front)
            rx, ry = 0.0605 + grow, 0.0575 + grow                   # neck + ~5 mm ease
            x, y = np.sin(a) * rx, -np.cos(a) * ry + 0.006
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(55):
            bm.faces.new((r0[i], r0[i + 1], r1[i + 1], r1[i]))
    me = bpy.data.meshes.new('Collar')
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new('Collar', me)
    c_cloth.objects.link(ob)
    return ob


def transfer_weights(ob):
    activate(ob)
    for vg in body.vertex_groups:
        ob.vertex_groups.new(name=vg.name)
    dt = ob.modifiers.new('weights', 'DATA_TRANSFER')
    dt.object = body
    dt.use_vert_data = True
    dt.data_types_verts = {'VGROUP_WEIGHTS'}
    dt.vert_mapping = 'POLYINTERP_NEAREST'
    bpy.ops.object.modifier_move_to_index(modifier=dt.name, index=0)
    bpy.ops.object.datalayout_transfer(modifier='weights')
    bpy.ops.object.modifier_apply(modifier='weights')
    am = ob.modifiers.new('Armature', 'ARMATURE')
    am.object = arm
    am.use_deform_preserve_volume = True
    bpy.ops.object.modifier_move_to_index(modifier=am.name, index=0)
    ob.parent = arm


def pin_group(ob, name, test):
    vg = ob.vertex_groups.new(name=name)
    ids = [v.index for v in ob.data.vertices if test(v.co)]
    vg.add(ids, 1.0, 'REPLACE')
    return vg


def add_cloth(ob, pin, mass=0.35, bend=3.0, tension=18.0):
    c = ob.modifiers.new('Cloth', 'CLOTH')
    s = c.settings
    s.quality = 7
    s.mass = mass
    s.tension_stiffness = s.compression_stiffness = tension
    s.shear_stiffness = 6.0
    s.bending_stiffness = bend
    s.air_damping = 2.0
    s.vertex_group_mass = pin
    s.pin_stiffness = 1.0
    cs = c.collision_settings
    cs.collision_quality = 4
    cs.distance_min = 0.0035
    cs.use_self_collision = True
    cs.self_distance_min = 0.003
    c.point_cache.frame_start, c.point_cache.frame_end = 1, END_F
    return c


def wool_material():
    m = bpy.data.materials.new('Wool_serge')
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    b = N['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.019, 0.021, 0.030, 1)
    b.inputs['Roughness'].default_value = 0.82
    b.inputs['Sheen Weight'].default_value = 0.18
    b.inputs['Sheen Roughness'].default_value = 0.4
    b.inputs['Sheen Tint'].default_value = (0.10, 0.11, 0.14, 1)
    tc = N.new('ShaderNodeTexCoord')
    # twill: fine diagonal ribs, plus fibre noise
    mp = N.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, math.radians(45))
    L.new(tc.outputs['Object'], mp.inputs['Vector'])
    wave = N.new('ShaderNodeTexWave'); wave.wave_type = 'BANDS'; wave.inputs['Scale'].default_value = 900
    wave.inputs['Distortion'].default_value = 2.0; wave.inputs['Detail'].default_value = 2
    L.new(mp.outputs['Vector'], wave.inputs['Vector'])
    fib = N.new('ShaderNodeTexNoise'); fib.inputs['Scale'].default_value = 2500; fib.inputs['Detail'].default_value = 4
    L.new(tc.outputs['Object'], fib.inputs['Vector'])
    mix = N.new('ShaderNodeMath'); mix.operation = 'MULTIPLY_ADD'; mix.inputs[1].default_value = 0.5
    L.new(fib.outputs['Fac'], mix.inputs[0]); L.new(wave.outputs['Fac'], mix.inputs[2])
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.25; bump.inputs['Distance'].default_value = 0.0004
    L.new(mix.outputs[0], bump.inputs['Height']); L.new(bump.outputs['Normal'], b.inputs['Normal'])
    # wear: slightly greyer where cloth rubs (a colour variation by large noise)
    big = N.new('ShaderNodeTexNoise'); big.inputs['Scale'].default_value = 6
    L.new(tc.outputs['Object'], big.inputs['Vector'])
    cm = N.new('ShaderNodeMix'); cm.data_type = 'RGBA'
    cm.inputs['A'].default_value = (0.006, 0.008, 0.012, 1); cm.inputs['B'].default_value = (0.012, 0.014, 0.020, 1)
    L.new(big.outputs['Fac'], cm.inputs['Factor']); L.new(cm.outputs['Result'], b.inputs['Base Color'])
    return m


def seam_lines(ob, lines):
    """Stitched seams as a colour attribute (1 near a seam), read by the shader as slightly darker, recessed lines."""
    me = ob.data
    P = np.array([v.co for v in me.vertices])
    w = np.zeros(len(P))
    for test in lines:
        w = np.maximum(w, test(P))
    at = me.attributes.new('seam', 'FLOAT', 'POINT')
    at.data.foreach_set('value', w.astype(np.float32))


def buttons(tunic_ob, n=5):
    m = bpy.data.materials.new('Brass')
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.62, 0.46, 0.22, 1)
    b.inputs['Metallic'].default_value = 1.0
    b.inputs['Roughness'].default_value = 0.32
    obs = []
    for i in range(n):
        z = 1.415 - i * 0.105
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.0072, location=(0, -0.2, z))
        o = bpy.context.active_object
        o.name = f'Button_{i + 1}'
        o.scale = (1, 0.45, 1)
        bpy.ops.object.shade_smooth()
        o.data.materials.append(m)
        for c in list(o.users_collection):
            c.objects.unlink(o)
        c_cloth.objects.link(o)
        sw = o.constraints.new('SHRINKWRAP')
        sw.target = tunic_ob
        sw.shrinkwrap_type = 'PROJECT'
        sw.project_axis = 'POS_Y'
        sw.use_track_normal = True
        sw.track_axis = 'TRACK_NEGATIVE_Y'
        sw.distance = 0.002
        obs.append(o)
    return obs


def shoes():
    """Cloth shoes: the foot's surface eased out, a black cotton upper and a white layered sole."""
    sel = lambda C, lab: np.isin(lab, ['foot_L', 'foot_R']) | (np.isin(lab, ['leg_L', 'leg_R']) & (C[:, 2] < 0.06))
    up = shell('Shoes', sel, 0.0032, smooth_iters=8)
    me = up.data
    m = bpy.data.materials.new('Shoe_cotton'); m.use_nodes = True
    mb = m.node_tree.nodes['Principled BSDF']
    mb.inputs['Base Color'].default_value = (0.012, 0.012, 0.014, 1); mb.inputs['Roughness'].default_value = 0.9
    mb.inputs['Sheen Weight'].default_value = 0.4
    me.materials.append(m)
    so = bpy.data.materials.new('Sole'); so.use_nodes = True
    so.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.75, 0.72, 0.66, 1)
    so.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.85
    me.materials.append(so)
    for p in me.polygons:
        if p.center.z < 0.014:
            p.material_index = 1
    sol = up.modifiers.new('thick', 'SOLIDIFY'); sol.thickness = 0.0022; sol.offset = 1
    transfer_weights(up)
    return up


def main():
    global sc, body, arm, root, c_cloth
    argv = sys.argv[sys.argv.index('--') + 1:]
    IN, OUT = os.path.abspath(argv[0]), os.path.abspath(argv[1])
    bpy.ops.wm.open_mainfile(filepath=IN)
    sc = bpy.context.scene
    body = bpy.data.objects['Body']
    arm = bpy.data.objects['Armature']
    root = bpy.data.collections['ChenLiang']
    c_cloth = collection('Clothes', root)
    key_pose()
    sc.frame_set(1)
    bpy.context.view_layer.update()
    wool = wool_material()
    belly = lambda co: 0.006 * max(0.0, min(1.0, (1.25 - co.z) / 0.25)) * (co.y < 0.03)
    tunic = shell('Tunic', tunic_select, 0.0085, extra_inflate=belly)
    trousers = shell('Trousers', trouser_select, 0.0055)
    col = collar(tunic)
    for ob in (tunic, trousers, col):
        ob.data.materials.append(wool)
        transfer_weights(ob)
    # pins: the collar entirely; the tunic at the yoke (shoulder line); the trousers at the waistband
    pin_t = pin_group(tunic, 'pin', lambda co: co.z > 1.41 and abs(co.x) < 0.16)
    pin_c = pin_group(col, 'pin', lambda co: True)
    pin_p = pin_group(trousers, 'pin', lambda co: co.z > 0.955)
    activate(body)
    coll = body.modifiers.new('Collision', 'COLLISION')
    body.collision.thickness_outer = 0.003
    body.collision.thickness_inner = 0.004
    body.collision.cloth_friction = 6.0
    add_cloth(trousers, 'pin', mass=0.3, bend=1.5)
    add_cloth(tunic, 'pin', mass=0.4, bend=3.0)
    for ob in (tunic, trousers):
        so = ob.modifiers.new('Thickness', 'SOLIDIFY')
        so.thickness = 0.0022
        so.offset = 1.0
        so.use_rim = True
        sub = ob.modifiers.new('Smooth', 'SUBSURF'); sub.levels = 1; sub.render_levels = 2
    so = col.modifiers.new('Thickness', 'SOLIDIFY'); so.thickness = 0.003; so.offset = 1.0
    sub = col.modifiers.new('Smooth', 'SUBSURF'); sub.levels = sub.render_levels = 2
    seam_lines(tunic, [lambda P: (np.abs(P[:, 0]) < 0.004).astype(float),          # front opening
                       lambda P: np.exp(-((P[:, 2] - 0.80) / 0.004) ** 2)])        # hem stitch
    shoe = shoes()
    buttons(tunic)
    # the shoes add a sole: lift him so the soles, not his feet, stand on the floor (before simulating)
    sc.frame_set(POSE_F)
    dg = bpy.context.evaluated_depsgraph_get()
    m = shoe.evaluated_get(dg).to_mesh()
    zmin = min((shoe.matrix_world @ v.co).z for v in m.vertices)
    shoe.evaluated_get(dg).to_mesh_clear()
    arm.location.z -= zmin
    arm.keyframe_insert('location', frame=POSE_F)
    log(f'lifted {-zmin * 1000:.1f} mm onto the soles')
    sc.frame_set(1)
    # trousers go on before the tunic in the stack of collisions: the tunic collides with the trousers too
    tc = trousers.modifiers.new('Collision', 'COLLISION')
    trousers.collision.thickness_outer = 0.002
    # simulate
    log('simulating cloth...')
    for f in range(1, END_F + 1):
        sc.frame_set(f)
        if f % 10 == 0:
            log(f'frame {f}')
    sc.frame_set(END_F)
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
    log('saved', OUT)


if __name__ == '__main__':
    main()
