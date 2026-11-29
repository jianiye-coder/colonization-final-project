"""
Head iteration loop: sculpt (SDF) -> level set -> Blender Volume to Mesh -> provisional skin, eyes, light -> Cycles renders.
  blender -b --factory-startup --python blender/native/head_test.py -- OUT_DIR [voxel_mm]
"""
import os
import sys
import time

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import anatomy  # noqa: E402
import sdf  # noqa: E402

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[0] if argv else os.path.join(HERE, '../../docs/screens/native/head'))
VOX = float(argv[1]) / 1000 if len(argv) > 1 else 0.0008
os.makedirs(OUT, exist_ok=True)


def log(*a):
    print('[head]', *a, flush=True)


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def mesh_from_sdf(parts, lo, hi, vox, name):
    t = time.time()
    path = os.path.join(OUT, f'{name}.vdb')
    sdf.sample_to_vdb(parts, lo, hi, vox, path, band=0.0045, block=16, log=log)
    log(f'sampled in {time.time() - t:.1f}s')
    bpy.ops.object.volume_import(filepath=path)
    vol = bpy.context.active_object
    me = bpy.data.meshes.new(name)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    m = ob.modifiers.new('to_mesh', 'VOLUME_TO_MESH')
    m.object = vol
    m.grid_name = 'density'
    m.threshold = 0.0
    m.resolution_mode = 'GRID'
    m.use_smooth_shade = True
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.data.objects.remove(vol)
    log(f'mesh {name}: {len(ob.data.vertices)} verts in {time.time() - t:.1f}s')
    return ob


def skin_material():
    m = bpy.data.materials.new('Skin_test')
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    b = N['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.43, 0.29, 0.205, 1)
    b.inputs['Subsurface Weight'].default_value = 1.0
    b.inputs['Subsurface Radius'].default_value = (1.0, 0.36, 0.2)
    b.inputs['Subsurface Scale'].default_value = 0.0035
    b.inputs['Roughness'].default_value = 0.46
    b.inputs['Specular IOR Level'].default_value = 0.45
    noise = N.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 900
    noise.inputs['Detail'].default_value = 4
    bump = N.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.08
    bump.inputs['Distance'].default_value = 0.0002
    L.new(noise.outputs['Fac'], bump.inputs['Height'])
    L.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m


def eye_objects():
    obs = []
    for s in (1, -1):
        c = anatomy.eye_center(s)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=anatomy.EYE_R, location=c)
        e = bpy.context.active_object
        e.name = f'Eye_{"L" if s > 0 else "R"}'
        bpy.ops.object.shade_smooth()
        m = bpy.data.materials.new(f'Eye_{s}')
        m.use_nodes = True
        nt = m.node_tree
        N, L = nt.nodes, nt.links
        b = N['Principled BSDF']
        tc = N.new('ShaderNodeTexCoord')
        sep = N.new('ShaderNodeSeparateXYZ')
        L.new(tc.outputs['Object'], sep.inputs['Vector'])
        # angle from the eye's forward axis (-Y): front = -y / r
        mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = -1 / anatomy.EYE_R
        L.new(sep.outputs['Y'], mul.inputs[0])
        ramp = N.new('ShaderNodeValToRGB')
        cr = ramp.color_ramp
        cr.elements[0].position = 0.0; cr.elements[0].color = (0.85, 0.82, 0.78, 1)
        cr.elements[1].position = 0.905; cr.elements[1].color = (0.80, 0.77, 0.73, 1)
        for pos, col in ((0.912, (0.05, 0.03, 0.02, 1)), (0.93, (0.16, 0.08, 0.035, 1)), (0.975, (0.11, 0.055, 0.025, 1)), (0.982, (0.01, 0.01, 0.01, 1))):
            el = cr.elements.new(pos); el.color = col
        L.new(mul.outputs[0], ramp.inputs['Fac'])
        L.new(ramp.outputs['Color'], b.inputs['Base Color'])
        b.inputs['Roughness'].default_value = 0.25
        e.data.materials.append(m)
        # cornea: a clear shell over the eye
        bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=anatomy.EYE_R + 0.0004, location=c)
        co = bpy.context.active_object
        co.name = e.name + '_cornea'
        bpy.ops.object.shade_smooth()
        cm = bpy.data.materials.new('Cornea')
        cm.use_nodes = True
        cb = cm.node_tree.nodes['Principled BSDF']
        cb.inputs['Transmission Weight'].default_value = 1.0
        cb.inputs['Roughness'].default_value = 0.0
        cb.inputs['IOR'].default_value = 1.376
        co.data.materials.append(cm)
        obs += [e, co]
    return obs


def light_and_camera():
    sc = bpy.context.scene
    world = bpy.data.worlds.new('World')
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.16, 0.16, 0.17, 1)
    world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.35
    sc.world = world

    def area(name, loc, size, energy, color=(1, 1, 1)):
        l = bpy.data.lights.new(name, 'AREA')
        l.size = size
        l.energy = energy
        l.color = color
        o = bpy.data.objects.new(name, l)
        sc.collection.objects.link(o)
        o.location = loc
        d = np.array((0, 0, 1.60)) - np.array(loc)
        o.rotation_euler = (np.array([0, 0, 0]) + 0)  # placeholder
        o.rotation_mode = 'QUATERNION'
        from mathutils import Vector
        o.rotation_quaternion = Vector(d).to_track_quat('-Z', 'Y')
        return o
    area('Key', (-0.9, -1.1, 2.1), 1.2, 160, (1.0, 0.96, 0.9))
    area('Fill', (1.2, -0.9, 1.7), 1.6, 45, (0.92, 0.95, 1.0))
    area('Rim', (0.4, 1.2, 1.95), 0.8, 90)
    cam_d = bpy.data.cameras.new('Cam')
    cam_d.lens = 85
    cam = bpy.data.objects.new('Cam', cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    return cam


def aim(cam, yaw_deg, dist=0.72, target=(0, -0.02, 1.598), height=0.0):
    from mathutils import Vector
    yaw = np.radians(yaw_deg)
    t = np.array(target)
    p = t + np.array([np.sin(yaw) * dist, -np.cos(yaw) * dist, height])
    cam.location = p
    cam.rotation_mode = 'QUATERNION'
    cam.rotation_quaternion = Vector(t - p).to_track_quat('-Z', 'Y')


def setup_render(res=900, samples=96):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'METAL'
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == 'METAL'
    sc.cycles.device = 'GPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x = sc.render.resolution_y = res
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'None'
    sc.render.film_transparent = False


def main():
    clear()
    parts = anatomy.head_parts()
    ob = mesh_from_sdf(parts, (-0.105, -0.135, 1.43), (0.105, 0.115, 1.735), VOX, 'Head_sdf')
    ob.data.materials.append(skin_material())
    eye_objects()
    cam = light_and_camera()
    setup_render()
    for name, yaw, h in (('front', 0, 0.01), ('three', -35, 0.015), ('side', -90, 0.0), ('three_l', 40, 0.0)):
        aim(cam, yaw, height=h)
        bpy.context.scene.render.filepath = os.path.join(OUT, f'head_{name}.png')
        bpy.ops.render.render(write_still=True)
        log('rendered', name)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'head_test.blend'))


main()
