"""
Photographic studio and preview renders: a soft key, fill and rim (area lights), a seamless backdrop,
AgX at normal exposure, an 85 mm portrait lens for the face and a 50 mm for the full figure.
  blender -b --factory-startup --python blender/native/studio.py -- IN.blend OUTDIR [views] [samples] [--save OUT.blend]
views: comma list of face_front, face_34, face_side, body_front, body_34, body_side, body_back
"""
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lib import aim, camera, collection, log, orbit, render, setup_cycles  # noqa: E402

argv = sys.argv[sys.argv.index('--') + 1:]
IN, OUTDIR = os.path.abspath(argv[0]), os.path.abspath(argv[1])
VIEWS = (argv[2] if len(argv) > 2 and not argv[2].startswith('--') else 'face_front,face_34,body_front,body_34,body_side,body_back').split(',')
SAMPLES = int(argv[3]) if len(argv) > 3 and not argv[3].startswith('--') else 160
SAVE = argv[argv.index('--save') + 1] if '--save' in argv else None
os.makedirs(OUTDIR, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=IN)
root = bpy.data.collections.get('ChenLiang')
st = collection('Studio')

if not bpy.data.objects.get('Backdrop'):
    # seamless backdrop: floor curving up into a wall behind
    import bmesh
    bm = bmesh.new()
    prof = [(y, 0.0) for y in np.linspace(-3.0, 1.2, 8)] + [(1.2 + 0.6 * np.sin(a), 0.6 - 0.6 * np.cos(a)) for a in np.linspace(0.2, np.pi / 2, 8)] + [(1.8, z) for z in np.linspace(0.8, 3.5, 4)]
    rows = []
    for x in np.linspace(-4, 4, 3):
        rows.append([bm.verts.new((x, y, z)) for y, z in prof])
    for r0, r1 in zip(rows, rows[1:]):
        for i in range(len(prof) - 1):
            bm.faces.new((r0[i], r0[i + 1], r1[i + 1], r1[i]))
    me = bpy.data.meshes.new('Backdrop')
    bm.to_mesh(me)
    bd = bpy.data.objects.new('Backdrop', me)
    st.objects.link(bd)
    sub = bd.modifiers.new('s', 'SUBSURF'); sub.levels = sub.render_levels = 2
    m = bpy.data.materials.new('Backdrop'); m.use_nodes = True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.32, 0.31, 0.30, 1)
    m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.9
    me.materials.append(m)

    def area(name, loc, target, size, energy, color, shape='RECTANGLE', size_y=None):
        l = bpy.data.lights.new(name, 'AREA')
        l.shape = shape
        l.size = size
        if size_y:
            l.size_y = size_y
        l.energy = energy
        l.color = color
        o = bpy.data.objects.new(name, l)
        st.objects.link(o)
        aim(o, target, loc)
        return o
    area('Key', (-1.6, -2.0, 2.4), (0, 0, 1.25), 1.6, 130, (1.0, 0.96, 0.91), 'RECTANGLE', 1.2)
    area('Fill', (2.2, -1.6, 1.5), (0, 0, 1.2), 2.4, 40, (0.93, 0.96, 1.0))
    rim = area('Rim', (0.9, 1.6, 2.3), (0, 0, 1.4), 0.9, 80, (1.0, 0.98, 0.95))
    rim.data.spread = np.radians(50)          # a rim on the figure, not a wash across the backdrop
    area('Top', (0, 0, 3.4), (0, 0, 1.0), 2.0, 25, (1.0, 1.0, 1.0))
    # backdrop and lights turn with the camera (a turntable in reverse), so every view is lit and backed alike
    rig = bpy.data.objects.new('StudioRig', None)
    st.objects.link(rig)
    for o in list(st.objects):
        if o.type in ('LIGHT', 'MESH'):
            o.parent = rig
    w = bpy.data.worlds.new('World'); w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.2, 0.2, 0.21, 1)
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.25
    bpy.context.scene.world = w

cam_face = bpy.data.objects.get('Cam_portrait') or camera('Cam_portrait', 85, st)
cam_body = bpy.data.objects.get('Cam_full') or camera('Cam_full', 50, st)
cam_face.data.dof.use_dof = True
cam_face.data.dof.aperture_fstop = 5.6
head = bpy.data.objects.get('Armature')
FACE_T = (0.0, -0.035, 1.598)
BODY_T = (0.0, -0.02, 0.88)
if bpy.data.objects.get('Armature') and bpy.data.objects['Armature'].get('face_target'):
    FACE_T = tuple(bpy.data.objects['Armature']['face_target'])

shots = {
    'face_front': (cam_face, FACE_T, 0, 0.70, 0.01),
    'face_34': (cam_face, FACE_T, -38, 0.70, 0.02),
    'face_side': (cam_face, FACE_T, -90, 0.70, 0.0),
    'body_front': (cam_body, BODY_T, 0, 3.1, 0.15),
    'body_34': (cam_body, BODY_T, -40, 3.1, 0.18),
    'body_side': (cam_body, BODY_T, -90, 3.1, 0.15),
    'body_back': (cam_body, BODY_T, 180, 3.1, 0.15),
}
setup_cycles((1000, 1000), SAMPLES)
for v in VIEWS:
    cam, t, yaw, dist, h = shots[v]
    bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y = (1000, 1000) if v.startswith('face') else (800, 1200)
    cam_face.data.dof.focus_distance = dist
    orbit(cam, t, yaw, dist, h)
    sr = bpy.data.objects.get('StudioRig')
    if sr:
        sr.rotation_euler.z = np.radians(yaw)
    bpy.context.scene.camera = cam
    render(os.path.join(OUTDIR, f'{v}.png'))
if SAVE:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(SAVE), compress=True)
