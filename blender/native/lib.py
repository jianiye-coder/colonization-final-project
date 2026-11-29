"""Blender helpers for the native human: SDF -> mesh, collections, render setup, cameras, contact sheets."""
import os
import time

import bpy
import numpy as np
from mathutils import Vector

import sdf


def log(*a):
    print('[native]', *a, flush=True)


def collection(name, parent=None):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in [x.name for x in (parent or bpy.context.scene.collection).children]:
        (parent or bpy.context.scene.collection).children.link(c)
    return c


def link(ob, coll):
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    coll.objects.link(ob)


def activate(ob):
    for o in bpy.context.selected_objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)


def mesh_from_sdf(parts, lo, hi, vox, name, workdir, coll, band=0.005):
    t = time.time()
    path = os.path.join(workdir, f'{name}.vdb')
    sdf.sample_to_vdb(parts, lo, hi, vox, path, band=band, block=16, log=log)
    bpy.ops.object.volume_import(filepath=path)
    vol = bpy.context.active_object
    me = bpy.data.meshes.new(name)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    m = ob.modifiers.new('to_mesh', 'VOLUME_TO_MESH')
    m.object = vol
    m.grid_name = 'density'
    m.threshold = 0.0
    m.resolution_mode = 'GRID'
    m.use_smooth_shade = True
    activate(ob)
    bpy.ops.object.modifier_apply(modifier=m.name)
    vd = vol.data
    bpy.data.objects.remove(vol)
    bpy.data.volumes.remove(vd)
    os.remove(path)
    log(f'{name}: {len(ob.data.vertices)} verts, {time.time() - t:.0f}s')
    return ob


def setup_cycles(res=(1100, 1100), samples=128):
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
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium Low Contrast'
    sc.view_settings.exposure = 0.0
    sc.render.film_transparent = False


def aim(ob, target, loc):
    ob.location = loc
    ob.rotation_mode = 'QUATERNION'
    ob.rotation_quaternion = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y')


def camera(name, lens, coll):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.sensor_width = 36
    cam = bpy.data.objects.new(name, cd)
    coll.objects.link(cam)
    return cam


def orbit(cam, target, yaw_deg, dist, height=0.0):
    yaw = np.radians(yaw_deg)
    t = np.array(target)
    p = t + np.array([np.sin(yaw) * dist, -np.cos(yaw) * dist, height])
    aim(cam, t, p)


def render(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    log('rendered', os.path.basename(path))


def sheet(paths, out, cols=2, size=600):
    from PIL import Image  # noqa: only when Pillow is in Blender's Python; otherwise skipped
    ims = [Image.open(p).convert('RGB') for p in paths]
    ims = [im.resize((size, int(size * im.height / im.width))) for im in ims]
    h = max(im.height for im in ims)
    rows = (len(ims) + cols - 1) // cols
    c = Image.new('RGB', (cols * size, rows * h), (30, 30, 32))
    for i, im in enumerate(ims):
        c.paste(im, ((i % cols) * size, (i // cols) * h))
    c.save(out, quality=88)
