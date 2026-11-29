"""
Stage 1: the body as one continuous, clean mesh.
  1. sample the whole figure's SDF coarsely (2.6 mm) -> watertight voxel mesh
  2. QuadriFlow remesh -> clean all-quad base (~50k faces) with flowing edge loops
  3. sample the detail: head at 0.7 mm, body at 1.4 mm
  4. Multires (2 levels) on the base, reshaped onto the detail (native multires_reshape from a shrinkwrapped copy)
  blender -b --factory-startup --python blender/native/build_body.py -- OUT.blend WORKDIR
"""
import os
import sys
import time

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import anatomy  # noqa: E402
from lib import activate, collection, log, mesh_from_sdf  # noqa: E402

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[0])
WORK = os.path.abspath(argv[1] if len(argv) > 1 else os.path.dirname(OUT))
FACES = int(os.environ.get('FACES', 52000))
os.makedirs(WORK, exist_ok=True)

t0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
root = collection('ChenLiang')
c_body = collection('Body', root)
c_src = collection('Source (sculpt)', root)

parts = anatomy.body_parts()
LO, HI = (-0.74, -0.215, -0.005), (0.74, 0.17, 1.735)

# 1. coarse watertight base
base = mesh_from_sdf(parts, LO, HI, 0.0026, 'Body_voxel', WORK, c_src, band=0.008)

# 2. clean quads: a native voxel remesh first guarantees a manifold, consistently oriented input for QuadriFlow
activate(base)
base.data.remesh_voxel_size = 0.003
base.data.use_remesh_fix_poles = True
bpy.ops.object.voxel_remesh()
log(f'voxel remesh: {len(base.data.polygons)} faces')
n_before = len(base.data.polygons)
bpy.ops.object.quadriflow_remesh(target_faces=FACES, use_mesh_symmetry=False, use_preserve_sharp=False,
                                 use_preserve_boundary=False, smooth_normals=True, seed=7)
if abs(len(base.data.polygons) - FACES) > FACES * 0.3:
    raise SystemExit(f'QuadriFlow failed: {n_before} -> {len(base.data.polygons)} faces')
base.name = 'Body'
base.data.name = 'Body'
from lib import link  # noqa: E402
link(base, c_body)
log(f'quadriflow: {len(base.data.polygons)} faces, {time.time() - t0:.0f}s')

# 3. detail sources
head_parts = [p for p in parts if p.name in ('head', 'neck')]
body_det = [p for p in parts if p.name != 'head']
hd = mesh_from_sdf(head_parts, (-0.105, -0.13, 1.455), (0.105, 0.115, 1.735), 0.0007, 'Detail_head', WORK, c_src, band=0.0042)
bd = mesh_from_sdf(body_det, LO, (0.74, 0.17, 1.50), 0.0014, 'Detail_body', WORK, c_src, band=0.006)
# keep the head detail above the neck and the body detail below it, and join them into one target
import bmesh  # noqa: E402
for ob, keep in ((hd, lambda z: z > 1.462), (bd, lambda z: z < 1.478)):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not keep(v.co.z)], context='VERTS')
    bm.to_mesh(ob.data)
    bm.free()
activate(hd)
bd.select_set(True)
bpy.ops.object.join()
target = bpy.context.active_object
target.name = 'Detail'
log(f'detail target: {len(target.data.vertices)} verts, {time.time() - t0:.0f}s')

# 4. multires reshaped onto the detail
activate(base)
bpy.ops.object.shade_smooth()
mr = base.modifiers.new('Multires', 'MULTIRES')
for _ in range(2):
    bpy.ops.object.multires_subdivide(modifier='Multires', mode='CATMULL_CLARK')
dup = base.copy()
dup.data = base.data.copy()
dup.modifiers.clear()
c_src.objects.link(dup)
sub = dup.modifiers.new('sub', 'SUBSURF')
sub.levels = sub.render_levels = 2
sub.quality = 3
sw = dup.modifiers.new('sw', 'SHRINKWRAP')
sw.target = target
sw.wrap_method = 'NEAREST_SURFACEPOINT'
activate(dup)
bpy.ops.object.modifier_apply(modifier='sub')
bpy.ops.object.modifier_apply(modifier='sw')
activate(base)
dup.select_set(True)
bpy.context.view_layer.objects.active = base
bpy.ops.object.multires_reshape(modifier='Multires')
bpy.data.objects.remove(dup)
mr.levels = 2
mr.render_levels = 2
mr.sculpt_levels = 2
log(f'multires reshaped, {time.time() - t0:.0f}s')

# the sculpt lives in anatomy.py; the dense intermediates are not kept in the .blend
for ob in list(c_src.objects):
    me = ob.data
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
bpy.data.collections.remove(c_src)
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
log(f'saved {OUT} in {time.time() - t0:.0f}s')
