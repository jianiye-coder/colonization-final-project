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
from persona import P as PZ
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
for name in ('Brows','Hair','Lashes','Eye_L','Eye_R','Cornea_L','Cornea_R'):
    if bpy.data.objects.get(name):bpy.data.objects.remove(bpy.data.objects[name],do_unlink=True)
brow_mat=L.hair_material('Brows_refined',PZ['brow_melanin'],.4)
brows=L.brows(L.surface_bvh(head),collection('Hair',root),brow_mat)
lashes=L.lashes(collection('Hair',root),brow_mat)
WITH_CAP='--no-cap' not in args and PZ['hat']=='cap'
if WITH_CAP:
    import cap as CAP
    L.HAIR_SKIP=CAP.under            # the cap covers the top: grow only the hair that shows below it
hair=L.scalp_hair(head,L.surface_bvh(head),collection('Hair',root),L.hair_material('Hair_refined',PZ['hair_melanin'],.35))
eyes=L.make_eyes(collection('Eyes',root))
brows.matrix_world=head.matrix_world.copy()
lashes.matrix_world=head.matrix_world.copy()
hair.matrix_world=head.matrix_world.copy()
for ob in eyes:ob.matrix_world=head.matrix_world @ ob.matrix_world
for ob in [brows,hair,lashes]+eyes:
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
def recolor(mat,rgb,rough=None):
    """Set a cloth material's colour: the wear mix feeding Base Color, dark and light ends."""
    nt=mat.node_tree;b=nt.nodes['Principled BSDF']
    for l in b.inputs['Base Color'].links:
        n=l.from_node
        if n.type=='MIX':
            for i in n.inputs:
                if i.identifier=='A_Color':i.default_value=(*[c*.35 for c in rgb],1)
                if i.identifier=='B_Color':i.default_value=(*[c*.70 for c in rgb],1)
    if rough is not None:b.inputs['Roughness'].default_value=rough
CUSTOM=PZ['id']!='chen'
if CUSTOM:recolor(wool,PZ['cloth'])
tunic=tailored.make_coat(os.path.dirname(out),C.c_cloth);tailored.dress(tunic,wool,'coat')
if CUSTOM:
    lower=wool.copy();lower.name='Cloth_lower';recolor(lower,PZ['cloth2'] or PZ['cloth'])
    tr=bpy.data.objects['Trousers'];tr.data.materials.clear();tr.data.materials.append(lower)
if tailored.OUT['vneck']:
    shirt,tie=tailored.make_shirt_and_tie(os.path.dirname(out),C.c_cloth)
# Rebuild a flared collar foot that overlaps the independent coat neckline.
old=bpy.data.objects['Collar'];material=old.data.materials[0];old_me=old.data
bpy.data.objects.remove(old,do_unlink=True);bpy.data.meshes.remove(old_me)
collar=C.collar(bpy.data.objects['Tunic']);collar.data.materials.append(material)
for poly in collar.data.polygons:poly.use_smooth=True
so=collar.modifiers.new('Fabric thickness','SOLIDIFY');so.thickness=.0022;so.offset=1
sub=collar.modifiers.new('Tailored smooth','SUBSURF');sub.levels=1;sub.render_levels=2
if tailored.OUT['vneck']:
    white=bpy.data.materials.new('Shirt_cotton');white.use_nodes=True;wb=white.node_tree.nodes['Principled BSDF']
    wb.inputs['Base Color'].default_value=(.62,.60,.56,1);wb.inputs['Roughness'].default_value=.75
    for ob in (shirt,collar):ob.data.materials.clear();ob.data.materials.append(white)
    silk=bpy.data.materials.new('Tie_silk');silk.use_nodes=True;tb=silk.node_tree.nodes['Principled BSDF']
    tb.inputs['Base Color'].default_value=(*(PZ.get('accent') or (.16,.03,.035)),1);tb.inputs['Roughness'].default_value=.45
    tie.data.materials.append(silk)
    tailored.bind(shirt,arm,'coat');tailored.bind(tie,arm,'coat')
for name,kind in [('Tunic','coat'),('Trousers','pants'),('Collar','collar')]:tailored.bind(bpy.data.objects[name],arm,kind)
shoes=tailored.shoes(C.c_cloth,arm)
if PZ['shoes']=='leather':
    for mat,col,r in ((shoes.data.materials[0],(.030,.017,.011),.32),(shoes.data.materials[1],(.020,.016,.013),.6)):
        mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(*col,1)
        mat.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=r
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
def front_at(z,x=0.0):
    anchors=[.99,1.12,1.24,1.37];point=np.zeros(3)
    for i,name in enumerate(['pelvis','spine1','spine2','chest']):
        w=1.0
        if i>0:w*=float(tailored.smooth(z,anchors[i-1],anchors[i]))
        if i<3:w*=1-float(tailored.smooth(z,anchors[i],anchors[i+1]))
        bone=arm.data.bones[name];pose=arm.pose.bones[name]
        M=arm.matrix_world@pose.matrix@bone.matrix_local.inverted()
        point+=w*np.array(M@Vector((x,-.15,z)))
    hit,normal,_,_=bvh.ray_cast(Vector((point[0],-1,point[2])),Vector((0,1,0)))
    if hit is None:raise RuntimeError(f'No coat surface for placket z={z}')
    return np.array(hit)+np.array(normal)*.003
for m in mods:m.show_viewport=True
brass=bpy.data.materials.new('Aged_brass');brass.use_nodes=True;b=brass.node_tree.nodes['Principled BSDF']
b.inputs['Base Color'].default_value=(.34,.22,.085,1);b.inputs['Metallic'].default_value=1;b.inputs['Roughness'].default_value=.43
hem=tailored.OUT['hem'];oid=PZ['outfit']
if oid in ('gown','ao_skirt','ao_trousers'):
    # the side-fastening front (da jin): from the collar across to under his right arm
    path=[(0,1.425),(-.035,1.412),(-.068,1.388),(-.098,1.356),(-.122,1.318),(-.138,1.278)]
    knots=[0,2,4,5]
elif oid=='western':
    path=[(0,z) for z in np.linspace(1.205,hem+.022,24)];knots=None
else:
    path=[(0,z) for z in np.linspace(1.423,hem+.022,33)];knots=None
if oid=='student':
    btn=[(0,z) for z in np.linspace(1.415,.995,5)];bmat=brass;kind='button'
elif oid=='western':
    btn=[(0,1.170),(0,1.090)];kind='button'
    bmat=bpy.data.materials.new('Horn_button');bmat.use_nodes=True;hb=bmat.node_tree.nodes['Principled BSDF']
    hb.inputs['Base Color'].default_value=(.025,.016,.010,1);hb.inputs['Roughness'].default_value=.35
else:
    btn=[(0,z) for z in np.linspace(1.405,hem+.07,7)] if knots is None else [path[k] for k in knots];kind='knot'
    bmat=bpy.data.materials.new('Knot_cord');bmat.use_nodes=True;kb=bmat.node_tree.nodes['Principled BSDF']
    kc=PZ['cloth'];kb.inputs['Base Color'].default_value=(kc[0]*.45,kc[1]*.45,kc[2]*.45,1);kb.inputs['Roughness'].default_value=.7
for i,(x,z) in enumerate(btn):
    loc=front_at(z,x)
    if kind=='button':
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,radius=.0062 if oid=='student' else .0075,location=loc)
        ob=bpy.context.object;ob.scale=(1,.32,1)
    else:
        # a frog knot: a small ball on a short cord bar across the opening
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=.0042,location=loc)
        ob=bpy.context.object
        bpy.ops.mesh.primitive_cylinder_add(vertices=10,radius=.0016,depth=.022,location=loc,rotation=(0,np.pi/2,0))
        bar=bpy.context.object;bar.select_set(True);ob.select_set(True);bpy.context.view_layer.objects.active=ob;bpy.ops.object.join()
        ob=bpy.context.object
    ob.name=f'Button_{i+1}';ob.data.materials.append(bmat)
    for p in ob.data.polygons:p.use_smooth=True
    for c in list(ob.users_collection):c.objects.unlink(ob)
    C.c_cloth.objects.link(ob)
    mw=ob.matrix_world.copy();ob.parent=arm;ob.parent_type='BONE';ob.parent_bone='chest';ob.matrix_world=mw
thread=bpy.data.materials.new('Placket_seam');thread.use_nodes=True
thread.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.008,.009,.013,1)
cv=bpy.data.curves.new('Front_placket','CURVE');cv.dimensions='3D';cv.bevel_depth=.00065;cv.bevel_resolution=2
sp=cv.splines.new('POLY');sp.points.add(len(path)-1)
for p,(x,z) in zip(sp.points,path):
    v=front_at(z,x);v[0]+=.006 if x==0 else 0;p.co=(*v,1)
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
        keep |= bool(np.linalg.norm(p-wr)<.19+(1-tailored.OUT['cuff'])*.26 and (p-wr)@axis>-.035-(1-tailored.OUT['cuff'])*.26)
    if not keep:remove.append(v)
bmesh.ops.delete(bm,geom=remove,context='VERTS');bm.to_mesh(hands.data);bm.free()
if PZ['scale']!=1.0:
    T0=arm.matrix_world.copy();ft=Vector(arm['face_target'])
    arm.scale=(PZ['scale'],)*3;bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get();ev=shoes.evaluated_get(dg);me=ev.to_mesh()
    zmin=min((shoes.matrix_world@v.co).z for v in me.vertices);ev.to_mesh_clear();arm.location.z-=zmin
    bpy.context.view_layer.update()
    arm['face_target']=list(arm.matrix_world@(T0.inverted()@ft))
if tailored.OUT['lower']=='skirt':
    # below a mid-calf skirt the legs show, in white cotton stockings
    legs=body.copy();legs.data=body.data.copy();legs.name='Legs';collection('Body',root).objects.link(legs)
    bm=bmesh.new();bm.from_mesh(legs.data)
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if not (.085<v.co.z<.34 and abs(v.co.x)<.2)],context='VERTS')
    bm.to_mesh(legs.data);bm.free()
    st=bpy.data.materials.new('Cotton_stockings');st.use_nodes=True;sb=st.node_tree.nodes['Principled BSDF']
    sb.inputs['Base Color'].default_value=(.42,.40,.37,1);sb.inputs['Roughness'].default_value=.85
    legs.data.materials.clear();legs.data.materials.append(st)
body.hide_render=True
body.hide_set(True)
# Compact, standalone procedural source: no external image textures.
bpy.context.scene['stage']='Student outfit look development; not a game-ready animated GLB'
bpy.context.scene['head_source']='clay_membrane; preserved dense sculpt'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=out,compress=True)
log('character look saved',out)
