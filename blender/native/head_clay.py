"""
Head-only clay loop (no materials hiding anything): sculpt -> mesh -> clay renders from the front, 45 degrees,
the side and the back, plus a close look at eyes, nose and mouth. Neutral grey, a soft side key, modest fill,
a 100 mm lens, AgX at normal exposure.
  blender -b --factory-startup --python blender/native/head_clay.py -- OUTDIR [voxel_mm] [eyes:clay|real]
"""
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import face  # noqa: E402
from lib import aim, camera, collection, link, log, mesh_from_sdf, orbit, setup_cycles  # noqa: E402
from sdf import Part  # noqa: E402

argv = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(argv[0])
VOX = float(argv[1]) / 1000 if len(argv) > 1 else 0.0006
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
root = collection('ChenLiang_Clay')
coll = collection('Head', root)

parts = [Part('head', face.head, (0, -0.005, 1.61), 0.155, 0.0), Part('neck', face.neck, (0, 0.012, 1.505), 0.125, 0.016)]
ob = mesh_from_sdf(parts, (-0.1, -0.13, 1.43), (0.1, 0.115, 1.73), VOX, 'Head', OUT, coll, band=0.004)
ob.name = 'ChenLiang_HeadClay'
c_eyes = collection('Eyes', root)

clay = bpy.data.materials.new('Clay')
clay.use_nodes = True
b = clay.node_tree.nodes['Principled BSDF']
b.inputs['Base Color'].default_value = (0.42, 0.40, 0.38, 1)
b.inputs['Roughness'].default_value = 0.62
ob.data.materials.append(clay)
eyem = bpy.data.materials.new('EyeClay')  # greys only: a lighter sclera, a mid-grey iris, a dark pupil (for reading the gaze)
eyem.use_nodes = True
nt = eyem.node_tree
eb = nt.nodes['Principled BSDF']
eb.inputs['Roughness'].default_value = 0.15
tc = nt.nodes.new('ShaderNodeTexCoord')
sep = nt.nodes.new('ShaderNodeSeparateXYZ')
nt.links.new(tc.outputs['Object'], sep.inputs['Vector'])
xz = nt.nodes.new('ShaderNodeCombineXYZ')
nt.links.new(sep.outputs['X'], xz.inputs['X']); nt.links.new(sep.outputs['Z'], xz.inputs['Y'])
ln = nt.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'
nt.links.new(xz.outputs[0], ln.inputs[0])
ramp = nt.nodes.new('ShaderNodeValToRGB')
cr = ramp.color_ramp
cr.elements[0].position = 0.0; cr.elements[0].color = (0.02, 0.02, 0.02, 1)
cr.elements[1].position = 0.0019; cr.elements[1].color = (0.02, 0.02, 0.02, 1)
for pos, col in ((0.0022, (0.12, 0.12, 0.12, 1)), (0.0054, (0.16, 0.16, 0.16, 1)), (0.0060, (0.07, 0.07, 0.07, 1)), (0.0066, (0.55, 0.53, 0.51, 1))):
    e = cr.elements.new(pos); e.color = col
front = nt.nodes.new('ShaderNodeMath'); front.operation = 'LESS_THAN'; front.inputs[1].default_value = 0.0
nt.links.new(sep.outputs['Y'], front.inputs[0])
mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
mix.inputs['A'].default_value = (0.55, 0.53, 0.51, 1)
nt.links.new(front.outputs[0], mix.inputs['Factor']); nt.links.new(ramp.outputs['Color'], mix.inputs['B'])
nt.links.new(ln.outputs['Value'], ramp.inputs['Fac'])
nt.links.new(mix.outputs['Result'], eb.inputs['Base Color'])
for s in (1, -1):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=face.EYE_R, location=face.eye_center(s))
    e = bpy.context.active_object
    e.name = 'Eye_L' if s == 1 else 'Eye_R'
    link(e, c_eyes)
    bpy.ops.object.shade_smooth()
    e.data.materials.append(eyem)

# neutral grey backdrop and photographic light
coll = collection('Studio', root)
bpy.ops.mesh.primitive_plane_add(size=4, location=(0, 0.9, 1.4), rotation=(np.pi / 2, 0, 0))
bd = bpy.context.active_object
link(bd, coll)
bm = bpy.data.materials.new('Grey')
bm.use_nodes = True
bm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.18, 0.18, 0.18, 1)
bm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 1.0
bd.data.materials.append(bm)
rig = bpy.data.objects.new('Rig', None)
coll.objects.link(rig)
bd.parent = rig


def area(name, loc, size, energy, color=(1, 1, 1)):
    l = bpy.data.lights.new(name, 'AREA')
    l.size = size
    l.energy = energy
    l.color = color
    o = bpy.data.objects.new(name, l)
    coll.objects.link(o)
    aim(o, (0, -0.02, 1.6), loc)
    o.parent = rig
    return o


area('Key', (-0.95, -0.75, 1.95), 0.9, 34, (1.0, 0.97, 0.93))      # soft, from his right and above
area('Fill', (0.9, -1.0, 1.55), 1.4, 7, (0.95, 0.97, 1.0))         # about a quarter of the key
area('Rim', (0.55, 0.85, 1.85), 0.5, 16)
w = bpy.data.worlds.new('W')
w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.18, 0.18, 0.18, 1)
w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.3
sc.world = w

cam = camera('Cam', 100, coll)
sc.camera = cam
setup_cycles((1000, 1000), 96)
sc.view_settings.look = 'None'
T = (0, -0.022, 1.598)
shots = [('ref', -24, 0.95, -0.005, T), ('front', 0, 0.95, 0.0, T), ('45', -45, 0.95, 0.0, T), ('side', -90, 0.95, 0.0, T), ('back', 180, 0.95, 0.0, T),
         ('features', -28, 0.42, 0.0, (0, -0.07, 1.585))]
orbit(cam, T, 0, 0.95, 0.0)
for name, yaw, dist, h, t in ([] if '--no-render' in argv else shots):
    orbit(cam, t, yaw, dist, h)
    rig.rotation_euler.z = np.radians(yaw)
    sc.render.filepath = os.path.join(OUT, f'{name}.png')
    bpy.ops.render.render(write_still=True)
    log('rendered', name)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'head_clay.blend'), compress=True)
