"""Fit the static student outfit to the posed native rig, refresh the look, and save.
  blender -b --python finish_character.py -- POSED.blend OUT.blend
The final file retains editable geometry, shader nodes, native hair curves and bones.
"""
import os,sys
import bpy,numpy as np
from mathutils import Vector
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
from lib import collection,activate,log
import look as L
import cloth as C
args=sys.argv[sys.argv.index('--')+1:];src,out=map(os.path.abspath,args[:2])
bpy.ops.wm.open_mainfile(filepath=src)
arm=bpy.data.objects['Armature'];body=bpy.data.objects['Body'];head=bpy.data.objects['ChenLiang_HeadClay']
root=bpy.data.collections['ChenLiang'];arm.data.pose_position='REST';bpy.context.view_layer.update()
if '--head' in args:
    path=os.path.abspath(args[args.index('--head')+1])
    with bpy.data.libraries.load(path,link=False) as (data_from,data_to):
        data_to.objects=['ChenLiang_HeadClay']
    rebuilt=data_to.objects[0]
    head.data=rebuilt.data.copy()
    bpy.data.objects.remove(rebuilt,do_unlink=True)
    L.write_masks(head)
    head['head_source']='Rebuilt from identical face.py field with corrected interior signs'

skin=L.skin_material()
for ob in (body,head):ob.data.materials.clear();ob.data.materials.append(skin)
for name in ('Brows','Hair','Eye_L','Eye_R','Cornea_L','Cornea_R'):
    if bpy.data.objects.get(name):bpy.data.objects.remove(bpy.data.objects[name],do_unlink=True)
brows=L.brows(L.surface_bvh(head),collection('Hair',root),L.hair_material('Brows_refined',.97,.4))
WITH_CAP='--no-cap' not in args
if WITH_CAP:
    import cap as CAP
    L.HAIR_SKIP=CAP.under            # the cap covers the top: grow only the hair that shows below it
hair=L.scalp_hair(head,L.surface_bvh(head),collection('Hair',root),L.hair_material('Hair_refined',1.0,.35))
eyes=L.make_eyes(collection('Eyes',root))
brows.matrix_world=head.matrix_world.copy()
hair.matrix_world=head.matrix_world.copy()
for ob in eyes:ob.matrix_world=head.matrix_world @ ob.matrix_world
for ob in [brows,hair]+eyes:
    mw=ob.matrix_world.copy();ob.parent=arm;ob.parent_type='BONE';ob.parent_bone='head';ob.matrix_world=mw
C.sc=bpy.context.scene;C.body=body;C.arm=arm;C.root=root;C.c_cloth=collection('Clothes',root)
import tailored
# Rebuild the coat with its sleeves cut to the posed arms (expressed in the chest bone's rest frame).
arm.data.pose_position='POSE';bpy.context.view_layer.update()
PB=arm.pose.bones;Mc=(PB['chest'].matrix@arm.data.bones['chest'].matrix_local.inverted()).inverted()
def rest_chest(v):return np.array(Mc@v)
tailored.ARMS={t:[rest_chest(PB[f'upperarm_{t}'].head),rest_chest(PB[f'forearm_{t}'].head),rest_chest(PB[f'forearm_{t}'].tail)] for t in ('L','R')}
arm.data.pose_position='REST';bpy.context.view_layer.update()
log('posed sleeves (chest frame)',{t:[tuple(np.round(p,3)) for p in v] for t,v in tailored.ARMS.items()})
old_coat=bpy.data.objects['Tunic'];wool=old_coat.data.materials[0];old_me=old_coat.data
bpy.data.objects.remove(old_coat,do_unlink=True);bpy.data.meshes.remove(old_me)
tunic=tailored.make_coat(os.path.dirname(out),C.c_cloth);tailored.dress(tunic,wool,'coat')
# Rebuild a flared collar foot that overlaps the independent coat neckline.
old=bpy.data.objects['Collar'];material=old.data.materials[0];old_me=old.data
bpy.data.objects.remove(old,do_unlink=True);bpy.data.meshes.remove(old_me)
collar=C.collar(bpy.data.objects['Tunic']);collar.data.materials.append(material)
for poly in collar.data.polygons:poly.use_smooth=True
so=collar.modifiers.new('Fabric thickness','SOLIDIFY');so.thickness=.0022;so.offset=1
sub=collar.modifiers.new('Tailored smooth','SUBSURF');sub.levels=1;sub.render_levels=2
for name,kind in [('Tunic','coat'),('Trousers','pants'),('Collar','collar')]:tailored.bind(bpy.data.objects[name],arm,kind)
shoes=tailored.shoes(C.c_cloth,arm)
arm.data.pose_position='POSE';bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get();ev=shoes.evaluated_get(dg);me=ev.to_mesh()
zmin=min((shoes.matrix_world@v.co).z for v in me.vertices);ev.to_mesh_clear();arm.location.z-=zmin
bpy.context.view_layer.update()
# Locate the front placket in the posed garment using corresponding base vertices.
tunic=bpy.data.objects['Tunic'];mods=[m for m in tunic.modifiers if m.type in ('SOLIDIFY','SUBSURF')]
for m in mods:m.show_viewport=False
bpy.context.view_layer.update();ev=tunic.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
rest=np.array([v.co for v in tunic.data.vertices]);posed=np.array([tunic.matrix_world@v.co for v in me.vertices]);ev.to_mesh_clear()
assert len(rest)==len(posed)
from mathutils.bvhtree import BVHTree
# Re-evaluate the base garment for a world-space front projection.
ev=tunic.evaluated_get(bpy.context.evaluated_depsgraph_get());surface=ev.to_mesh()
bvh=BVHTree.FromPolygons([tunic.matrix_world@v.co for v in surface.vertices],[tuple(p.vertices) for p in surface.polygons])
ev.to_mesh_clear()
def front_at(z):
    anchors=[.99,1.12,1.24,1.37];point=np.zeros(3)
    for i,name in enumerate(['pelvis','spine1','spine2','chest']):
        w=1.0
        if i>0:w*=float(tailored.smooth(z,anchors[i-1],anchors[i]))
        if i<3:w*=1-float(tailored.smooth(z,anchors[i],anchors[i+1]))
        bone=arm.data.bones[name];pose=arm.pose.bones[name]
        M=arm.matrix_world@pose.matrix@bone.matrix_local.inverted()
        point+=w*np.array(M@Vector((0,-.15,z)))
    hit,normal,_,_=bvh.ray_cast(Vector((point[0],-1,point[2])),Vector((0,1,0)))
    if hit is None:raise RuntimeError(f'No coat surface for placket z={z}')
    return np.array(hit)+np.array(normal)*.003
for m in mods:m.show_viewport=True
brass=bpy.data.materials.new('Aged_brass');brass.use_nodes=True;b=brass.node_tree.nodes['Principled BSDF']
b.inputs['Base Color'].default_value=(.34,.22,.085,1);b.inputs['Metallic'].default_value=1;b.inputs['Roughness'].default_value=.43
for i,z in enumerate(np.linspace(1.415,.995,5)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,radius=.0062,location=front_at(z))
    ob=bpy.context.object;ob.name=f'Button_{i+1}';ob.scale=(1,.32,1);ob.data.materials.append(brass)
    for p in ob.data.polygons:p.use_smooth=True
    for c in list(ob.users_collection):c.objects.unlink(ob)
    C.c_cloth.objects.link(ob)
    mw=ob.matrix_world.copy();ob.parent=arm;ob.parent_type='BONE';ob.parent_bone='chest';ob.matrix_world=mw
thread=bpy.data.materials.new('Placket_seam');thread.use_nodes=True
thread.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.008,.009,.013,1)
cv=bpy.data.curves.new('Front_placket','CURVE');cv.dimensions='3D';cv.bevel_depth=.00065;cv.bevel_resolution=2
sp=cv.splines.new('POLY');sp.points.add(32)
for p,z in zip(sp.points,np.linspace(.772,1.423,33)):
    v=front_at(z);v[0]+=.006;p.co=(*v,1)
ob=bpy.data.objects.new('Front_placket_seam',cv);C.c_cloth.objects.link(ob);cv.materials.append(thread)
mw=ob.matrix_world.copy();ob.parent=arm;ob.parent_type='BONE';ob.parent_bone='chest';ob.matrix_world=mw
# The student cap, fitted to the head and riding the head bone.
if WITH_CAP:
    parts=CAP.make(collection('Cap',root),wool,brass)
    for ob in parts:
        ob.matrix_world=head.matrix_world@ob.matrix_world       # cap parts are modelled in head space (the badge has its own placement)
        mw=ob.matrix_world.copy();ob.parent=arm;ob.parent_type='BONE';ob.parent_bone='head';ob.matrix_world=mw
# The portrait studio is replaced by the full-height studio on render, without
# touching character geometry or parents.
for coll in list(bpy.data.collections):
    if coll.name=='Studio':
        for ob in list(coll.objects):bpy.data.objects.remove(ob,do_unlink=True)
        bpy.data.collections.remove(coll)
# Retain a skinned hand display mesh, hide the covered anatomical source.
import bmesh
hands=body.copy();hands.data=body.data.copy();hands.name='Hands';collection('Body',root).objects.link(hands)
bm=bmesh.new();bm.from_mesh(hands.data);remove=[]
import anatomy as A
for v in bm.verts:
    p=np.array(v.co);keep=False
    for side in (1,-1):
        wr,axis,_,_=A.hand_frame(side)
        keep |= bool(np.linalg.norm(p-wr)<.19 and (p-wr)@axis>-.035)
    if not keep:remove.append(v)
bmesh.ops.delete(bm,geom=remove,context='VERTS');bm.to_mesh(hands.data);bm.free()
body.hide_render=True
body.hide_set(True)
# Compact, standalone procedural source: no external image textures.
bpy.context.scene['stage']='Student outfit look development; not a game-ready animated GLB'
bpy.context.scene['head_source']='clay_membrane; preserved dense sculpt'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=out,compress=True)
log('character look saved',out)
