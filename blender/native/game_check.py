"""Look at exported street GLBs as the game will play them: import each, render a strip of frames
(Idle at the start, then the Walk cycle at quarters) from a three-quarter view, side by side.
  blender -b --factory-startup --python blender/native/game_check.py -- OUT.png A.glb [B.glb ...] [--clip Walk]
"""
import os
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
CLIP = argv[argv.index('--clip') + 1] if '--clip' in argv else 'Walk'
args = [a for i, a in enumerate(argv) if a != '--clip' and (i == 0 or argv[i - 1] != '--clip')]
OUT, GLBS = os.path.abspath(args[0]), [os.path.abspath(a) for a in args[1:]]

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = 30
sc.render.engine = 'BLENDER_EEVEE'
sc.render.resolution_x, sc.render.resolution_y = 420, 760
sc.render.film_transparent = False
sc.view_settings.view_transform = 'AgX'
w = bpy.data.worlds.new('w')
w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.42, 0.42, 0.44, 1)
w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.7
sc.world = w
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
sun.data.energy = 3.2
sun.rotation_euler = (0.85, 0.15, -0.6)
sc.collection.objects.link(sun)
floor = bpy.data.meshes.new('floor')
floor.from_pydata([(-3, -3, 0), (3, -3, 0), (3, 3, 0), (-3, 3, 0)], [], [(0, 1, 2, 3)])
sc.collection.objects.link(bpy.data.objects.new('floor', floor))
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
cam.data.lens = 60
sc.collection.objects.link(cam)
sc.camera = cam


def look(target, frm):
    cam.location = Vector(frm)
    cam.rotation_euler = (Vector(target) - Vector(frm)).to_track_quat('-Z', 'Y').to_euler()


frames_out = []
for gi, path in enumerate(GLBS):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = set(bpy.data.objects) - before
    rig = next(o for o in new if o.type == 'ARMATURE')
    lod = [o for o in new if o.name.endswith('_lod1')]
    for o in lod:
        o.hide_render = True
    tracks = {t.name: t for t in rig.animation_data.nla_tracks} if rig.animation_data else {}
    for t in tracks.values():
        t.mute = True
    shots = []
    for clip, fracs in (('Idle', (0.0,)), (CLIP, (0.0, 0.25, 0.5, 0.75))):
        act = bpy.data.actions.get(clip) or next((a for a in bpy.data.actions if a.name.startswith(clip)), None)
        if act is None or clip not in tracks:
            continue
        rig.animation_data.action = act
        if act.slots:
            rig.animation_data.action_slot = act.slots[0]
        f0, f1 = act.frame_range
        for fr in fracs:
            shots.append((clip, int(f0 + fr * (f1 - f0))))
    for clip, f in shots:
        act = bpy.data.actions.get(clip) or next(a for a in bpy.data.actions if a.name.startswith(clip))
        rig.animation_data.action = act
        if act.slots:
            rig.animation_data.action_slot = act.slots[0]
        sc.frame_set(f)
        look((0, 0, 0.9), (2.3, -3.3, 1.35))
        p = os.path.join(os.path.dirname(OUT), f'_shot_{gi}_{clip}_{f}.png')
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        frames_out.append((gi, p))
    for o in new:
        bpy.data.objects.remove(o, do_unlink=True)
    for a_ in list(bpy.data.actions):      # the next GLB's clips must not come back as "Walk.001"
        bpy.data.actions.remove(a_)

# contact sheet: one row per GLB
import numpy as np  # noqa: E402
rows = {}
for gi, p in frames_out:
    im = bpy.data.images.load(p)
    a = np.array(im.pixels[:]).reshape(im.size[1], im.size[0], 4)
    rows.setdefault(gi, []).append(a)
    bpy.data.images.remove(im)
    os.remove(p)
W = max(sum(x.shape[1] for x in r) for r in rows.values())
H = sum(r[0].shape[0] for r in rows.values())
sheet = np.ones((H, W, 4), np.float32)
y = H                                          # image rows run bottom-up: the first GLB on top
for gi in sorted(rows):
    r = rows[gi]
    h = r[0].shape[0]
    y -= h
    x = 0
    for a in r:
        sheet[y:y + h, x:x + a.shape[1]] = a
        x += a.shape[1]
img = bpy.data.images.new('sheet', W, H, alpha=True)
img.pixels = sheet.ravel()
img.filepath_raw = OUT
img.file_format = 'PNG'
img.save()
print('SHEET', OUT)
