"""Render a dressed head in the clay checkpoint's calibrated studio."""
import os
import sys
import bpy
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lib import orbit, setup_cycles
args = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(args[0]))
out = os.path.abspath(args[1]); os.makedirs(out, exist_ok=True)
sc = bpy.context.scene
setup_cycles((1000, 1000), 96)
sc.view_settings.look = 'None'
for name, yaw, dist, target in [('front', 0, .95, (0,-.022,1.598)), ('45', -45, .95, (0,-.022,1.598)),
                                ('side', -90, .95, (0,-.022,1.598)), ('back',180,.95,(0,-.022,1.598))]:
    orbit(sc.camera, target, yaw, dist, 0)
    bpy.data.objects['Rig'].rotation_euler.z = np.radians(yaw)
    sc.render.filepath = os.path.join(out, name+'.png')
    bpy.ops.render.render(write_still=True)
