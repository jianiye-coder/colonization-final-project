"""Remove spurious deep internal sheets from an older narrow-band head checkpoint.
Preserves every retained vertex coordinate; does not resculpt the face.
New meshes generated with the repaired sdf.py do not need this migration.
  blender -b --python clean_head.py -- OLD.blend CLEAN.blend
"""
import os,sys
import bpy,bmesh,numpy as np
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
import face
from sdf import smin
args=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(args[0]))
ob=bpy.data.objects['ChenLiang_HeadClay'];P=np.empty(len(ob.data.vertices)*3)
ob.data.vertices.foreach_get('co',P);P=P.reshape(-1,3);d=np.empty(len(P))
for start in range(0,len(P),16384):
    q=P[start:start+16384];d[start:start+len(q)]=smin(face.head(q),face.neck(q),.024)
remove=np.flatnonzero(d<-.0012)
bm=bmesh.new();bm.from_mesh(ob.data);bm.verts.ensure_lookup_table()
bmesh.ops.delete(bm,geom=[bm.verts[int(i)] for i in remove],context='VERTS')
bm.to_mesh(ob.data);bm.free();ob.data.update()
ob['migration']='Removed old narrow-band interior sheets; true exterior vertex positions preserved'
print('CLEAN_HEAD removed',len(remove),'of',len(P),'deep vertices; kept',len(ob.data.vertices),flush=True)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args[1]),compress=True)
