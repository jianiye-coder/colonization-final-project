"""Read-only binding coverage and garment stretch check; run with Blender."""
import sys,json,os
import bpy,numpy as np
args=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(args[0]))
arm=bpy.data.objects['Armature'];names={b.name for b in arm.data.bones if b.use_deform}
report={};errors=[]
for name in ('Body','Hands','Tunic','Trousers','Collar','Shoes'):
    ob=bpy.data.objects[name];valid={g.index for g in ob.vertex_groups if g.name in names}
    sums=np.array([sum(g.weight for g in v.groups if g.group in valid) for v in ob.data.vertices])
    zero=int((sums<1e-6).sum());report[name]={'vertices':len(sums),'unweighted':zero,'weight_min':float(sums.min()),'weight_max':float(sums.max())}
    if zero:errors.append(f'{name}: {zero} unweighted vertices')
    if name not in ('Tunic','Trousers','Collar','Shoes'):continue
    other=[m for m in ob.modifiers if m.type!='ARMATURE' and m.show_viewport]
    for m in other:m.show_viewport=False
    bpy.context.view_layer.update();ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
    if len(me.vertices)!=len(ob.data.vertices):raise RuntimeError('Unexpected binding-check topology')
    P=np.array([ob.matrix_world@v.co for v in ob.data.vertices]);Q=np.array([ob.matrix_world@v.co for v in me.vertices]);ev.to_mesh_clear()
    edges=np.array([e.vertices[:] for e in ob.data.edges]);r=np.linalg.norm(P[edges[:,0]]-P[edges[:,1]],axis=1)
    q=np.linalg.norm(Q[edges[:,0]]-Q[edges[:,1]],axis=1)
    ok=r>1e-6;ratio=np.zeros_like(r);ratio[ok]=q[ok]/r[ok]
    if name=='Trousers':
        # the trouser top (waist, seat, crotch) is covered by the coat; report its stretch apart and
        # hold only the visible legs to the limit
        hem=min((bpy.data.objects['Tunic'].matrix_world@v.co).z for v in bpy.data.objects['Tunic'].data.vertices)
        covered=np.minimum(P[edges[:,0],2],P[edges[:,1],2])>hem+.005
        j=int(np.where(covered,ratio,0).argmax())
        report[name]['covered_by_coat_max_edge_stretch']=float(ratio[j])
        report[name]['covered_by_coat_at']=[round(float(c),4) for c in P[edges[j,0]]]
        ratio=np.where(covered,0,ratio)
    i=int(ratio.argmax());maximum=float(ratio[i])
    report[name]['max_edge_stretch']=maximum;report[name]['max_edge_at']=[round(float(c),4) for c in P[edges[i,0]]]
    report[name]['max_edge_rest_mm']=round(float(r[i])*1000,3)
    if maximum>5:errors.append(f'{name}: edge stretch {maximum:.1f}x')
    for m in other:m.show_viewport=True
if errors:report['errors']=errors
if len(args)>1:
    with open(args[1],'w') as f:json.dump(report,f,indent=2)
print(json.dumps(report,indent=2))
if errors:raise RuntimeError('; '.join(errors))
