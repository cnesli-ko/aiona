import sys, pathlib; sys.path.insert(0,str(pathlib.Path(__file__).parent))
import mh, bpy, bmesh, numpy as np, math, time
from mathutils import Matrix, Vector, Quaternion
from mathutils.bvhtree import BVHTree
from collections import defaultdict
rng=np.random.default_rng(7)
def n_(v): v=np.asarray(v,float); return v/np.linalg.norm(v)
def rot(ax,deg):
    return np.array(Matrix.Rotation(math.radians(deg),3,Vector(ax)))
X,Y,Z=(1,0,0),(0,1,0),(0,0,1)
def frame(d,nrm):
    d=n_(d); s=np.cross(nrm,d); s=n_(s); return np.stack([d,s,np.cross(d,s)],1)
def slerp(A,B,t):
    q=Matrix(A.tolist()).to_quaternion().slerp(Matrix(B.tolist()).to_quaternion(),t); return np.array(q.to_matrix())
def smooth(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
# ---------------------------------------------------------------- pose
class Pose:
    """global rotations per bone, positions by chain. IK for arms & legs."""
    def __init__(s,h): s.h=h; s.R={}; s.P={}; s.rel={}; s.root=np.zeros(3); s.set={}
    def fk(s):
        for b in s.h.order:
            p=s.h.par[b]
            Rp=s.R[p] if p else np.eye(3)
            s.R[b]=s.set[b] if b in s.set else s.rel.get(b,np.eye(3))@Rp
            s.P[b]=s.h.head[b]+s.root if p is None else s.P[p]+Rp@(s.h.head[b]-s.h.head[p])
    def tail(s,b): return s.P[b]+s.R[b]@(s.h.tail[b]-s.h.head[b])
    def limb(s,a,m,e,target,pole):
        h=s.h; A,M,E=h.head[a],h.head[m],h.head[e]; p=s.P[a]; l1=np.linalg.norm(M-A); l2=np.linalg.norm(E-M)
        d=np.asarray(target,float)-p; L=min(np.linalg.norm(d),(l1+l2)*.998); d=n_(d)
        c=(l1*l1+L*L-l2*l2)/(2*l1*L); k=n_(np.asarray(pole)-np.dot(pole,d)*d)
        mid=p+d*l1*c+k*l1*math.sqrt(max(0,1-c*c)); end=p+d*L
        nr=n_(np.cross(M-A,E-M)); nt=n_(np.cross(mid-p,end-mid))
        return frame(mid-p,nt)@frame(M-A,nr).T, frame(end-mid,nt)@frame(E-M,nr).T
    def handframe(s,sd):
        H=s.h.head; f=n_(H['finger3-1'+sd]-H['wrist'+sd]); ac=H['finger2-1'+sd]-H['finger5-1'+sd]
        ac=n_(ac-np.dot(ac,f)*f); pal=np.cross(ac,f)*(1 if sd=='.R' else -1); return f,pal,ac
    def arm(s,sd,wrist,pole,fingers=None,palm=None):
        for b in ('shoulder01','upperarm01','upperarm02','lowerarm01','lowerarm02','wrist'): s.set.pop(b+sd,None)
        s.fk(); Ru,Rl=s.limb('upperarm01'+sd,'lowerarm01'+sd,'wrist'+sd,wrist,pole)
        s.set['shoulder01'+sd]=slerp(s.R['clavicle'+sd],Ru,.45); s.fk()
        for _ in range(3):
            Ru,Rl=s.limb('upperarm01'+sd,'lowerarm01'+sd,'wrist'+sd,wrist,pole)
            s.set['shoulder01'+sd]=slerp(s.R['clavicle'+sd],Ru,.45)
            s.set['upperarm01'+sd]=slerp(s.R['clavicle'+sd],Ru,.0) if 0 else Ru; s.set['upperarm02'+sd]=Ru; s.fk()
        s.set['lowerarm01'+sd]=Rl; s.set['lowerarm02'+sd]=Rl
        if fingers is not None:
            f,p,a=s.handframe(sd); Rh=frame(fingers,palm)@frame(f,p).T
            ax=n_(Rl@(s.h.head['wrist'+sd]-s.h.head['lowerarm01'+sd]))
            q=Matrix((Rh@Rl.T).tolist()).to_quaternion(); tw=2*math.atan2(np.dot(np.array(q)[1:],ax),q.w)
            tw=(tw+math.pi)%(2*math.pi)-math.pi; s.twist=math.degrees(tw)
            s.set['lowerarm01'+sd]=rot(ax,math.degrees(tw)*.25)@Rl; s.set['lowerarm02'+sd]=rot(ax,math.degrees(tw)*.7)@Rl
            s.set['wrist'+sd]=Rh
        s.fk()
    def curl(s,sd,ang,thumb=(0,0,0),spread=0):
        """ang: dict finger->(a1,a2,a3) degrees toward palm"""
        f,p,a=s.handframe(sd); ax=np.cross(f,p); 
        for k,(v) in ang.items():
            acc=0
            for j in range(3):
                acc+=v[j]; b='finger%d-%d%s'%(k,j+1,sd)
                s.set.pop(b,None); Rw=s.R['wrist'+sd]
                s.set[b]=Rw@rot(ax,acc)@rot(p,(k-3.3)*spread*(1 if sd=='.R' else -1))
        H=s.h.head; t0=n_(H['finger1-2'+sd]-H['finger1-1'+sd]); tax=n_(np.cross(t0,n_(p*.5-a*.9))); acc=0
        for j in range(3):
            acc+=thumb[j]; s.set['finger1-%d%s'%(j+1,sd)]=s.R['wrist'+sd]@rot(tax,acc)
        s.fk()
    def leg(s,sd,ankle,footyaw=0,pitch=0,pole=(0,1,0)):
        s.set.pop('foot'+sd,None); s.fk()
        pole=rot(Z,footyaw)@np.array(pole,float)
        Ru,Rl=s.limb('upperleg01'+sd,'lowerleg01'+sd,'foot'+sd,ankle,pole)
        for b in('upperleg01','upperleg02'): s.set[b+sd]=Ru
        for b in('lowerleg01','lowerleg02'): s.set[b+sd]=Rl
        ft=s.h.tail['foot'+sd]-s.h.head['foot'+sd]; y0=math.degrees(math.atan2(-ft[0],ft[1]))
        s.set['foot'+sd]=rot(Z,footyaw)@rot(X,-pitch)@rot(Z,-y0); s.fk()
    def apply(s,V,W):
        out=np.zeros_like(V)
        for b,i in s.h.bi.items():
            w=W[:,i:i+1]; m=w[:,0]>0
            if m.any(): out[m]+=w[m]*((V[m]-s.h.head[b])@s.R[b].T+s.P[b])
        return out
# ---------------------------------------------------------------- mesh helpers
def mkobj(name,V,F,col=None,mat=None,smoothf=True):
    me=bpy.data.meshes.new(name); me.from_pydata(np.asarray(V).tolist(),[],[list(map(int,f)) for f in F]); me.update()
    if smoothf: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    o=bpy.data.objects.new(name,me); (col or bpy.context.scene.collection).objects.link(o)
    if mat: me.materials.append(mat)
    return o
def fattr(o,name,vals):
    a=o.data.attributes.new(name,'FLOAT','POINT'); a.data.foreach_set('value',np.asarray(vals,np.float32))
def vattr(o,name,v):
    a=o.data.attributes.new(name,'FLOAT_VECTOR','POINT'); a.data.foreach_set('vector',np.asarray(v,np.float32).ravel())
def sub_faces(V,F,W=None,extra=()):
    """pick used verts"""
    u=np.unique([v for f in F for v in f]); m={a:i for i,a in enumerate(u)}
    return u,[[m[v] for v in f] for f in F]
def edges_of(F):
    c=defaultdict(int)
    for f in F:
        for a,b in zip(f,f[1:]+f[:1]): c[(min(a,b),max(a,b))]+=1
    return c
def boundary_loops(F):
    nxt={}
    cnt=edges_of(F)
    for f in F:
        for a,b in zip(f,f[1:]+f[:1]):
            if cnt[(min(a,b),max(a,b))]==1: nxt[a]=b
    loops=[]; seen=set()
    for s0 in nxt:
        if s0 in seen: continue
        l=[]; v=s0
        while v not in seen and v in nxt: seen.add(v); l.append(v); v=nxt[v]
        loops.append(l)
    return loops
def neigh(n,F):
    import scipy.sparse as sp
    e=np.array(list(edges_of(F).keys())); A=sp.coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(n,n)).tocsr(); A.data[:]=1
    d=np.asarray(A.sum(1)).ravel(); return sp.diags(1/np.maximum(d,1))@A
def normals(V,F):
    N=np.zeros_like(V)
    for f in F:
        p=V[f]; nn=np.cross(p[2]-p[0],p[-1]-p[1]) if len(f)==4 else np.cross(p[1]-p[0],p[2]-p[0])
        for v in f: N[v]+=nn
    return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12)
def subdivide(V,F,W,smoothit=True,tags=None):
    """one Catmull-Clark via blender modifier, returns arrays (weights carried through attributes by linear subdivision map)"""
    E=list(edges_of(F).keys()); ei={e:i+len(V) for i,e in enumerate(E)}; fo=len(V)+len(E)
    E_=np.array(E); 
    lin=lambda A: np.concatenate([A,(A[E_[:,0]]+A[E_[:,1]])/2,np.array([A[f].mean(0) for f in F])])
    nF=[]
    for i,f in enumerate(F):
        for k in range(len(f)):
            a,b,c=f[k-1],f[k],f[(k+1)%len(f)]
            nF.append([b,ei[(min(b,c),max(b,c))],fo+i,ei[(min(a,b),max(a,b))]])
    V2=lin(V); W2=lin(W)
    if smoothit:
        A=neigh(len(V2),nF); bd={v for l in boundary_loops(nF) for v in l}; m=np.ones(len(V2),bool); m[list(bd)]=False
        S=.5*V2+.5*(A@V2); V2[m]=S[m]
    return V2,nF,W2
def bvh(V,F): return BVHTree.FromPolygons([tuple(v) for v in V],F)
def push_out(P,tree,d,maxd=.08):
    P=P.copy()
    for i,p in enumerate(P):
        q,nr,_,dist=tree.find_nearest(Vector(p),maxd)
        if q is None: continue
        s=(Vector(p)-q).dot(nr)
        if s<d: P[i]=np.array(q+nr*d) if s<=0 or dist<1e-6 else np.array(Vector(p)+nr*(d-s))
    return P
# ---------------------------------------------------------------- sim
def armature(h,name='tmp_arm'):
    ad=bpy.data.armatures.new(name); ao=bpy.data.objects.new(name,ad); bpy.context.scene.collection.objects.link(ao)
    bpy.context.view_layer.objects.active=ao; bpy.ops.object.mode_set(mode='EDIT')
    for b in h.order:
        e=ad.edit_bones.new(b); e.head=h.head[b]; e.tail=h.tail[b]
        if (e.tail-e.head).length<.004: e.tail=e.head+Vector((0,0,.02))
        if h.par[b]: e.parent=ad.edit_bones[h.par[b]]
    bpy.ops.object.mode_set(mode='OBJECT'); return ao
def skin(o,h,W,ao,names=None):
    for b,i in h.bi.items():
        w=W[:,i]; idx=np.nonzero(w>1e-3)[0]
        if len(idx)==0: continue
        g=o.vertex_groups.new(name=b)
        r=np.round(w[idx],3)
        for v in np.unique(r): g.add(idx[r==v].tolist(),float(v),'REPLACE')
    if ao: m=o.modifiers.new('arm','ARMATURE'); m.object=ao
def key_pose(ao,poses):
    """poses: list of (frame,Pose or None)"""
    for fr,ps in poses:
        for b in ps.h.order:
            pb=ao.pose.bones[b]; L=np.array(pb.bone.matrix_local); 
            def G(b):
                M=np.eye(4); M[:3,:3]=ps.R[b]@np.array(ao.data.bones[b].matrix_local)[:3,:3]; M[:3,3]=ps.P[b]; return M
            par=ps.h.par[b]
            if par: Lp=np.array(ao.data.bones[par].matrix_local); B=np.linalg.inv(np.linalg.inv(Lp)@L)@np.linalg.inv(G(par))@G(b)
            else: B=np.linalg.inv(L)@G(b)
            pb.rotation_mode='QUATERNION'; M=Matrix(B.tolist())
            q=M.to_quaternion(); 
            if q.w<0: q.negate()
            pb.rotation_quaternion=q; pb.location=M.to_translation()
            pb.keyframe_insert('rotation_quaternion',frame=fr); pb.keyframe_insert('location',frame=fr)
def simulate(coats,h,ps,bodyV,bodyF,bodyW,frames=70,move=40,selfcol=True,extra_col=(),quality=7,ps0=None):
    """coats: list of dict(V,F,W,pin,params). returns posed verts"""
    sc=bpy.context.scene; ao=armature(h)
    rest=Pose(h); rest.fk()
    for sd in('.L','.R'): a_=rest.P['foot'+sd].copy(); hp=rest.P['upperleg01'+sd]; rest.leg(sd,[hp[0]*1.05,hp[1]-.01,a_[2]-.02],0)
    keys=[(1,rest)]
    if ps0: keys.append((int(move*.5),ps0))
    key_pose(ao,keys+[(move,ps)])
    bo=mkobj('tmp_body',bodyV,bodyF); skin(bo,h,bodyW,ao)
    cm=bo.modifiers.new('col','COLLISION'); bo.collision.thickness_outer=.003; bo.collision.thickness_inner=.02; bo.collision.cloth_friction=8
    obs=[]
    for c in coats:
        o=mkobj('tmp_cloth',c['V'],c['F']); skin(o,h,c['W'],ao)
        g=o.vertex_groups.new(name='pin'); pin=c['pin']
        for v in np.unique(np.round(pin,2)):
            if v>0: g.add(np.nonzero(np.round(pin,2)==v)[0].tolist(),float(v),'REPLACE')
        m=o.modifiers.new('cloth','CLOTH'); s=m.settings; p=c.get('p',{})
        s.quality=quality; s.mass=p.get('mass',.45); s.air_damping=p.get('air',2)
        s.tension_stiffness=p.get('tens',25); s.compression_stiffness=p.get('comp',25); s.shear_stiffness=p.get('shear',12); s.bending_stiffness=p.get('bend',3)
        s.tension_damping=s.compression_damping=10; s.shear_damping=8; s.bending_damping=2
        s.vertex_group_mass='pin'; s.pin_stiffness=p.get('pins',1)
        cs=m.collision_settings; cs.collision_quality=3; cs.distance_min=.004; cs.use_self_collision=selfcol; cs.self_distance_min=.004
        m.point_cache.frame_start=1; m.point_cache.frame_end=frames+1
        obs.append(o)
    sc.frame_start=1; sc.frame_end=frames; t=time.time()
    for f in range(1,frames+1): sc.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get(); out=[]
    for o in obs:
        me=o.evaluated_get(dg).data; a=np.zeros(len(me.vertices)*3); me.vertices.foreach_get('co',a); out.append(a.reshape(-1,3))
    print('sim %.0fs'%(time.time()-t),[len(o.data.vertices) for o in obs],flush=True)
    for o in obs+[bo,ao]: bpy.data.objects.remove(o)
    return out
