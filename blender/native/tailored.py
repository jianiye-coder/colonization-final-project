"""Independent native garment surfaces, not copies of anatomical skin."""
import os
import bmesh,bpy,numpy as np
from mathutils import Vector
import anatomy as A
from sdf import Part,limb,smin
from lib import mesh_from_sdf,activate
from persona import P as PZ

# ---- outfits. Each is the coat's trunk (half-width, half-depth by height), its hem, the sleeve
# (radii at the top, elbow, cuff; how far down the forearm the cuff comes), and what goes below.
_STUDENT=[[.750,.182,.130],[.85,.176,.126],[1.02,.159,.123],[1.25,.166,.128],[1.31,.172,.122],
          [1.35,.184,.114],[1.385,.192,.104],[1.408,.180,.096],[1.428,.146,.088],[1.444,.100,.076],[1.455,.073,.066]]
def _loose(L,f,below=1.30):
    return [[z,w*(f if z<below else 1+(f-1)*.4),d*(f if z<below else 1+(f-1)*.4)] for z,w,d in L]
OUTFITS={
    'student':dict(levels=_STUDENT,hem=.750,sleeve=(.050,.041,.040),cuff=1.0,lower='trousers',vneck=False),
    # short jacket of a working man: loose, to the hip, wide sleeves ending above the wrist
    'duanhe':dict(levels=[[.790,.196,.140]]+_loose(_STUDENT[1:],1.07),hem=.790,sleeve=(.056,.052,.050),cuff=.90,lower='loose',vneck=False),
    # the long gown: to the ankle, a little flared, long sleeves
    'gown':dict(levels=[[.150,.232,.168],[.40,.206,.152],[.62,.190,.140]]+_loose(_STUDENT[1:],1.03),hem=.150,
                sleeve=(.052,.046,.046),cuff=1.0,lower='trousers',vneck=False),
    # a sack suit: hip length, a little squarer at the shoulder, open in a V over shirt and tie
    'western':dict(levels=[[.725,.180,.130]]+[[z,w+(.004 if z>1.33 else 0),d] for z,w,d in _STUDENT[1:]],hem=.725,
                   sleeve=(.050,.042,.040),cuff=1.0,lower='trousers',vneck=True),
    # a woman's short jacket (ao): to the hip, wide three-quarter sleeves flaring to the cuff
    'ao_skirt':dict(levels=[[.800,.180,.132]]+_loose(_STUDENT[1:],.97),hem=.800,sleeve=(.048,.052,.062),cuff=.62,lower='skirt',vneck=False),
    'ao_trousers':dict(levels=[[.800,.180,.132]]+_loose(_STUDENT[1:],.97),hem=.800,sleeve=(.048,.052,.062),cuff=.62,lower='loose',vneck=False),
}
OUT=OUTFITS[PZ['outfit']]

def trunk(P):
    z=P[:,2]
    # half-width, half-depth by height: a straight hem, a little ease at the waist, and shoulders that
    # slope from the collar to the point of the shoulder instead of a square yoke
    levels=np.array(OUT['levels'])
    w=np.interp(z,levels[:,0],levels[:,1]);d=np.interp(z,levels[:,0],levels[:,2])
    x,y=P[:,0],P[:,1]-.006
    rho=np.sqrt(x*x+y*y)+1e-12
    r=((abs(x)/rho/w)**2.7+(abs(y)/rho/d)**2.7)**(-1/2.7)
    radial=rho-r;cap=np.maximum(levels[0,0]-z,z-1.455)
    return np.minimum(np.maximum(radial,cap),0)+np.hypot(np.maximum(radial,0),np.maximum(cap,0))

# Sleeve joints. None: the rest (A-pose) arm. finish_character sets the posed arm expressed in the
# chest bone's rest frame, so the sleeves are cut to hang as the arms hang and ride on the chest bone:
# no shoulder cap rotated 36 degrees out of the A-pose.
ARMS=None

def arm_joints(t):
    if ARMS is not None:return ARMS[t]
    return [A.J[f'{j}_{t}'] for j in ('shoulder','elbow','wrist')]

def coat(P):
    d=trunk(P)
    for t in ('L','R'):
        sh,el,wr=arm_joints(t)
        # the sleeve hangs from just below and outside the shoulder joint, so the shoulder line stays
        # a slope; modest ease over the arm, no extra volume at the elbow
        # start the sleeve tube a little way down the arm so its rounded end sits inside the shoulder
        # slope; the smooth union then makes one line from collar to sleeve
        u=(el-sh)/np.linalg.norm(el-sh)
        top=sh+u*.070+np.array([np.sign(sh[0])*.008,0,0])
        r0,r1,r2=OUT['sleeve']
        sleeve=limb(P,top,el,r0,r1,up=(0,-1,0))
        sleeve=smin(sleeve,limb(P,el,wr+(wr-el)*.04,r1,r2,up=(0,-1,0)),.020)
        # blend sleeve and body only at the shoulder and armpit; lower down they stay two layers of
        # cloth that touch, never one mass (a smooth union there welds the cuff to the coat side)
        k=.026*smooth(P[:,2],1.24,1.34)+1e-6
        h=np.clip(.5+.5*(sleeve-d)/k,0,1)
        d=sleeve*(1-h)+d*h-k*h*(1-h)
    if OUT['vneck']:
        # the jacket opens in a V from the collar to the top button: carved out of the front only, so the
        # opening's sides keep the cloth's depth (they read as the edges of the lapels); the shirt fills it
        g=((P[:,2]-1.205)*.30-np.abs(P[:,0]))/np.hypot(1,.30)
        d=np.maximum(d,np.minimum(g,-(P[:,1]+.02)))
    return d

def pants(P):
    from sdf import ellipsoid
    if OUT['lower']=='skirt':
        # an A-line skirt from the waist to mid-calf (the SDF runs on to .17; the hem is cut at .26)
        z=P[:,2];x,y=P[:,0],P[:,1]-.006
        t=np.clip((1.00-z)/(1.00-.17),0,1)
        w=.150+(.285-.150)*t**1.2;dp=.120+(.225-.120)*t**1.2
        rho=np.sqrt(x*x+y*y)+1e-12
        r=((abs(x)/rho/w)**2.4+(abs(y)/rho/dp)**2.4)**(-1/2.4)
        radial=rho-r;cap=np.maximum(.17-z,z-1.00)
        return np.minimum(np.maximum(radial,cap),0)+np.hypot(np.maximum(radial,0),np.maximum(cap,0))
    loose=OUT['lower']=='loose'
    d=ellipsoid(P,(0,.007,.926),(.165,.132,.150))
    for t in ('L','R'):
        hip,knee,ankle=[A.J[f'{j}_{t}'] for j in ('hip','knee','ankle')]
        r=(.084,.070,.066) if loose else (.076,.064,.052)
        leg=limb(P,hip,knee,r[0],.061 if not loose else .068,flat=(1,1.12),up=(0,-1,0))
        leg=smin(leg,limb(P,knee,ankle+np.array([0,0,-.035]),r[1],r[2],flat=(1,1.1),up=(0,-1,0)),.035)
        d=smin(d,leg,.04)
    return d

def cut(bm,co,no,near=None):
    """Planar cut: bisect, then drop the side the normal points to. `near` limits it to the vertices
    for which near(v.co) is true (a sleeve, not the coat body beside it)."""
    co=Vector(co);no=Vector(no)
    if near is None:pool=set(bm.verts)
    else:pool={v for v in bm.verts if near(v.co)}
    geom=list(pool)+[e for e in bm.edges if all(v in pool for v in e.verts)]+[f for f in bm.faces if all(v in pool for v in f.verts)]
    bmesh.ops.bisect_plane(bm,geom=geom,plane_co=co,plane_no=no,dist=1e-6)
    pool=bm.verts if near is None else [v for v in bm.verts if near(v.co)]
    bmesh.ops.delete(bm,geom=[v for v in pool if (v.co-co).dot(no)>1e-6],context='VERTS')

def shell(ob,cuts,faces=7500):
    """Fair the dense voxel surface, reduce it to a tailoring mesh, then cut hems and openings.
    Cutting after the reduction keeps the cut edges straight (decimating a cut edge zig-zags it)."""
    activate(ob);sm=ob.modifiers.new('Cloth surface fairing','SMOOTH');sm.factor=.7;sm.iterations=8
    bpy.ops.object.modifier_apply(modifier=sm.name)
    dec=ob.modifiers.new('Tailoring topology','DECIMATE');dec.ratio=min(1,faces/max(len(ob.data.polygons),1))
    bpy.ops.object.modifier_apply(modifier=dec.name)
    bm=bmesh.new();bm.from_mesh(ob.data);cuts(bm)
    # a cut through a reduced mesh leaves slivers along the new edge (edges down to 0 mm); merge them,
    # or subdivision and thickness turn the hem into a fringe
    bmesh.ops.remove_doubles(bm,verts=[v for v in bm.verts if v.is_boundary],dist=.004)
    bmesh.ops.dissolve_degenerate(bm,dist=.0008,edges=bm.edges[:])
    bm.normal_update();bm.to_mesh(ob.data);bm.free();ob.data.update()

def make_coat(out,coll):
    ob=mesh_from_sdf([Part('coat',coat,(0,0,1.0),.85,0)],(-.65,-.21,OUT['levels'][0][0]-.03),(.65,.22,1.49),.003,'Tunic',out,coll,band=.008)
    ob.name='Tunic';ob.data.name='Tunic'
    def cuts(bm):
        cut(bm,(0,0,OUT['hem']+.015),(0,0,-1))
        for t in ('L','R'):
            _,el,wr=arm_joints(t);axis=(wr-el)/np.linalg.norm(wr-el)
            wr=el+(wr-el)*OUT['cuff']                        # three-quarter sleeves end up the forearm
            def in_sleeve(c,el=el,wr=wr,axis=axis):
                q=np.array(c)-el;along=q@axis
                # the sleeve only: near its axis and outside the coat body (which hangs right beside it)
                return (along>.10 and np.linalg.norm(q-along*axis)<.056 and np.linalg.norm(np.array(c)-wr)<.13
                        and float(trunk(np.array([c]))[0])>.004)
            cut(bm,tuple(wr-axis*.007),tuple(axis),near=in_sleeve)
        bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.z>1.425 and (v.co.x/.077)**2+((v.co.y-.006)/.067)**2<1],context='VERTS')
    shell(ob,cuts)
    return ob

def make_pants(out,coll):
    ob=mesh_from_sdf([Part('pants',pants,(0,0,.55),.65,0)],(-.30,-.22,.025),(.30,.24,1.10),.003,'Trousers',out,coll,band=.008)
    ob.name='Trousers'
    # The tunic covers the trouser waist. Keep that hidden waist envelope
    # inside the coat even after smooth unions enlarge the hip volume.
    for v in ob.data.vertices:
        scale=1-.18*float(smooth(v.co.z,.76,.90))
        v.co.x*=scale;v.co.y=.007+(v.co.y-.007)*scale
    lo=.26 if OUT['lower']=='skirt' else (.085 if OUT['lower']=='loose' else .062)
    shell(ob,lambda bm:(cut(bm,(0,0,lo),(0,0,-1)),cut(bm,(0,0,.998),(0,0,1))))
    return ob

def shirt(P):
    """The shirt inside a jacket: the coat's trunk a little smaller, from the chest up to the collar."""
    z=P[:,2];L=np.array(OUT['levels'])
    w=np.interp(z,L[:,0],L[:,1])*.965;d=np.interp(z,L[:,0],L[:,2])*.955
    x,y=P[:,0],P[:,1]-.006
    rho=np.sqrt(x*x+y*y)+1e-12
    r=((abs(x)/rho/w)**2.7+(abs(y)/rho/d)**2.7)**(-1/2.7)
    radial=rho-r;cap=np.maximum(1.12-z,z-1.455)
    return np.minimum(np.maximum(radial,cap),0)+np.hypot(np.maximum(radial,0),np.maximum(cap,0))

def make_shirt_and_tie(out,coll):
    from mathutils.bvhtree import BVHTree
    sh=mesh_from_sdf([Part('shirt',shirt,(0,0,1.3),.4,0)],(-.3,-.2,1.10),(.3,.21,1.48),.003,'Shirt',out,coll,band=.008)
    sh.name='Shirt'
    def cuts(bm):
        cut(bm,(0,0,1.135),(0,0,-1))
        bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.z>1.425 and (v.co.x/.074)**2+((v.co.y-.006)/.064)**2<1],context='VERTS')
    shell(sh,cuts,faces=3000)
    for p in sh.data.polygons:p.use_smooth=True
    so=sh.modifiers.new('Fabric thickness','SOLIDIFY');so.thickness=.0012;so.offset=1
    # the tie, lying on the shirt front: a knot under the collar, then widening to a point above the button
    bvh=BVHTree.FromPolygons([v.co for v in sh.data.vertices],[tuple(p.vertices) for p in sh.data.polygons])
    rows=[]
    for z in np.linspace(1.212,1.432,14):
        t=(z-1.212)/(1.432-1.212)
        half=.016-.010*t if t<.88 else .009
        row=[]
        for x in (-half,0.0,half):
            hit,nrm,_,_=bvh.ray_cast(Vector((x,-.5,z)),Vector((0,1,0)))
            if hit is None:hit,nrm=Vector((x,-.09,z)),Vector((0,-1,0))
            row.append(hit+nrm*(.0035 if x==0 else .0022))
        rows.append(row)
    bm=bmesh.new()
    tip=bm.verts.new(rows[0][1]-Vector((0,0,.012)))
    V=[[bm.verts.new(p) for p in r] for r in rows]
    bm.faces.new((tip,V[0][2],V[0][1]));bm.faces.new((tip,V[0][1],V[0][0]))
    for r0,r1 in zip(V,V[1:]):
        for k in range(2):bm.faces.new((r0[k],r0[k+1],r1[k+1],r1[k]))
    me=bpy.data.meshes.new('Tie');bm.to_mesh(me);bm.free()
    tie=bpy.data.objects.new('Tie',me);coll.objects.link(tie)
    for p in me.polygons:p.use_smooth=True
    so=tie.modifiers.new('Tie thickness','SOLIDIFY');so.thickness=.0016;so.offset=0
    return sh,tie

def make(out,coll):
    return make_coat(out,coll),make_pants(out,coll)

def dress(ob,material,kind):
    """Broad hem/knee folds in the editable mesh, wool, thickness and smoothing."""
    for v in ob.data.vertices:
        p=v.co
        if kind=='coat':f=.0015*np.exp(-((p.z-.80)/.028)**2)*np.sin(21*p.x+2.1)
        else:f=.0018*np.exp(-((p.z-.48)/.04)**2)*(np.sin(37*p.z+11*p.x)+.4*np.sin(71*p.z-17*p.x))
        v.co+=v.normal*float(f)
    ob.data.materials.clear();ob.data.materials.append(material)
    so=ob.modifiers.new('Fabric thickness','SOLIDIFY');so.thickness=.0022;so.offset=1
    sub=ob.modifiers.new('Tailored smooth','SUBSURF');sub.levels=1;sub.render_levels=2
    for poly in ob.data.polygons:poly.use_smooth=True

def shoes(coll,arm):
    verts=[];faces=[];mats=[];groups=[]
    rows=[(0,.042,-.200,.094),(.003,.045,-.204,.097),(.012,.046,-.205,.098),
          (.027,.045,-.199,.093),(.047,.039,-.177,.083),(.066,.031,-.055,.067),(.081,.030,-.027,.057)]
    count=64
    for tag in ('L','R'):
        start=len(verts);cx=A.J['ankle_'+tag][0]
        for z,w,yf,yb in rows:
            for i in range(count):
                a=2*np.pi*i/count;verts.append((cx+w*np.cos(a),(yf+yb)/2+(yb-yf)/2*np.sin(a),z));groups.append(tag)
        faces.append(tuple(start+i for i in range(count-1,-1,-1)));mats.append(1)
        for r in range(len(rows)-1):
            for i in range(count):
                j=(i+1)%count;faces.append((start+r*count+i,start+r*count+j,start+(r+1)*count+j,start+(r+1)*count+i));mats.append(1 if r<2 else 0)
    me=bpy.data.meshes.new('Cloth_shoes');me.from_pydata(verts,[],faces);me.update()
    ob=bpy.data.objects.new('Shoes',me);coll.objects.link(ob)
    for name,col in [('Black_cotton',(.008,.009,.012,1)),('Layered_cloth_soles',(.32,.30,.25,1))]:
        m=bpy.data.materials.new(name);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=col;b.inputs['Roughness'].default_value=.85;me.materials.append(m)
    for p,mi in zip(me.polygons,mats):p.material_index=mi;p.use_smooth=True
    for tag in ('L','R'):
        vg=ob.vertex_groups.new(name='foot_'+tag);vg.add([i for i,g in enumerate(groups) if g==tag],1,'REPLACE')
    am=ob.modifiers.new('Armature','ARMATURE');am.object=arm;ob.parent=arm
    sub=ob.modifiers.new('Shoe smooth','SUBSURF');sub.levels=sub.render_levels=1
    return ob

def smooth(x,a,b):
    t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)

def bind(ob,arm,kind):
    """Continuous garment-specific weights; do not inherit skin Voronoi seams."""
    P=np.array([v.co for v in ob.data.vertices]);x,y,z=P.T;n=len(P);weights={}
    def add(name,w):weights[name]=weights.get(name,np.zeros(n))+w
    if kind=='collar':add('neck',np.ones(n))
    elif kind=='pants' and OUT['lower']=='skirt':
        add('pelvis',np.ones(n))                           # the skirt hangs from the waist, whole (see the gown)
    elif kind=='pants':
        left=smooth(x,-.045,.045)
        leg=smooth(.98-z,0,.30)
        # the crotch follows the pelvis, so the inseam does not tear when the legs move apart
        wide=.10 if OUT['lower']=='loose' else .075
        leg=leg*(1-.85*(1-smooth(abs(x),0,wide))*smooth(z,.66 if OUT['lower']=='loose' else .71,.80))
        # the seat, above the fold of the buttocks, rides the pelvis too
        leg=leg*(1-.85*smooth(y,.01,.08)*smooth(z,.70,.84))
        shin=smooth(.58-z,0,.15);foot=np.zeros(n)
        add('pelvis',1-leg)
        for tag,side in [('L',left),('R',1-left)]:
            add('thigh_'+tag,leg*side*(1-shin))
            add('shin_'+tag,leg*side*shin*(1-foot))
            add('foot_'+tag,leg*side*shin*foot)
    else:
        # Smooth spine chain support, independent of the thigh proximity at hem.
        anchors=[.99,1.12,1.24,1.37]
        for i,name in enumerate(['pelvis','spine1','spine2','chest']):
            w=np.ones(n)
            if i>0:w*=smooth(z,anchors[i-1],anchors[i])
            if i<3:w*=1-smooth(z,anchors[i],anchors[i+1])
            add(name,w)
        for sign,tag in [(1,'L'),(-1,'R')]:
            if ARMS is not None:
                # sleeves cut to the posed arm in the chest frame: they follow the chest bone
                sh,el,wr=ARMS[tag];dist=np.full(n,np.inf)
                for a,b in ((sh,el),(el,wr)):
                    d=b-a;t=np.clip((P-a)@d/np.dot(d,d),0,1);dist=np.minimum(dist,np.linalg.norm(P-a-t[:,None]*d,axis=1))
                # a sleeve vertex is near the sleeve axis and outside the coat body; the coat's own side
                # panel beside the arm keeps the spine weights (else it shears and crumples)
                blend=smooth(sign*x,.10,.17)*(1-smooth(dist,.060,.10))*smooth(trunk(P),.002,.012)
                for key in list(weights):weights[key]*=(1-blend)
                add('chest',blend)
                continue
            names=['clavicle_'+tag,'upperarm_'+tag,'forearm_'+tag,'hand_'+tag]
            ds=[]
            for name in names:
                b=arm.data.bones[name];a=np.array(b.head_local);d=np.array(b.tail_local-b.head_local)
                t=np.clip((P-a)@d/np.dot(d,d),0,1);ds.append(np.sum((P-a-t[:,None]*d)**2,axis=1))
            ds=np.stack(ds,1);distance=np.sqrt(ds[:,1:3].min(axis=1))
            blend=smooth(sign*x,.13,.23)*(1-smooth(distance,.08,.15))
            w=np.exp(-(ds-ds.min(axis=1)[:,None])/(2*.020**2));w/=w.sum(axis=1)[:,None]
            for key in list(weights):weights[key]*=(1-blend)
            for i,name in enumerate(names):add(name,blend*w[:,i])
        # (a gown's skirt rides the pelvis whole: blending it between the two legs wrung it into a twist)
    names=list(weights);W=np.stack([weights[k] for k in names],1);W/=W.sum(axis=1)[:,None]
    q=np.rint(W*255).astype(int);q[np.arange(n),np.argmax(W,axis=1)]+=255-q.sum(axis=1)
    ob.vertex_groups.clear()
    for i,name in enumerate(names):
        vg=ob.vertex_groups.new(name=name)
        for value in np.unique(q[:,i]):
            if value>0:vg.add(np.flatnonzero(q[:,i]==value).tolist(),float(value)/255,'REPLACE')
    am=ob.modifiers.new('Armature','ARMATURE');am.object=arm;am.use_deform_preserve_volume=True
    activate(ob);bpy.ops.object.modifier_move_to_index(modifier=am.name,index=0);ob.parent=arm
