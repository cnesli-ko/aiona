import sys, pathlib; sys.path.insert(0,str(pathlib.Path(__file__).parent))
from core import *
import garm, hairs, mats, props
SRC=str(pathlib.Path(__file__).resolve().parents[1])+'/'
FEM='macrodetails/'
def human(kind):
    U='macrodetails/universal-'; H='macrodetails/height/'; P_='macrodetails/proportions/'
    if kind=='AIONA': return mh.Human([(FEM+'caucasian-female-young',1),(U+'female-young-averagemuscle-averageweight',.75),(U+'female-young-averagemuscle-minweight',.25),(P_+'female-young-averagemuscle-averageweight-idealproportions',.7)],1.70)
    if kind=='RUTH_YOUNG': return mh.Human([(FEM+'caucasian-female-young',.85),(FEM+'caucasian-female-child',.15),(U+'female-young-averagemuscle-averageweight',.7),(U+'female-young-minmuscle-minweight',.3),(P_+'female-young-averagemuscle-averageweight-idealproportions',.4)],1.63)
    if kind=='RUTH_OLD': return mh.Human([(FEM+'caucasian-female-old',1),(U+'female-old-averagemuscle-averageweight',.8),(U+'female-old-averagemuscle-maxweight',.2)],1.58)
    if kind=='DANNY': return mh.Human([(FEM+'caucasian-male-young',1),(U+'male-young-averagemuscle-averageweight',.8),(U+'male-young-averagemuscle-minweight',.2),(P_+'male-young-averagemuscle-averageweight-idealproportions',.5)],1.79)
WALL=.45
def settle(p,sd,ank,slack=.997):
    """move the root vertically so that the weight leg is almost straight"""
    h=p.h; l=np.linalg.norm(h.head['lowerleg01'+sd]-h.head['upperleg01'+sd])+np.linalg.norm(h.head['foot'+sd]-h.head['lowerleg01'+sd])
    for _ in range(6):
        p.fk(); d=p.P['upperleg01'+sd]-ank; r=math.sqrt(max(1e-6,(l*slack)**2-d[0]**2-d[1]**2)); p.root[2]+=r-d[2]
    p.fk()
def contact(p,sd,wrist,pole,fingers,palm,gap=.001,gl=0):
    """solve so that the hand touches the plane y=WALL"""
    h=p.h; hv=h.body[sum(h.W[h.body][:,h.bi[b]] for b in h.order if (b.startswith('finger') or b.startswith('wrist')) and b.endswith(sd))>.9]; w=np.array(wrist,float)
    for _ in range(6):
        p.arm(sd,w,pole,fingers,palm); y=p.apply(h.V[hv],h.W[hv])[:,1].max(); w[1]+=WALL-gap-gl-y
    p.arm(sd,w,pole,fingers,palm); return w
# --------------------------------------------------------------- final assembly
FB=['root','spine05','spine04','spine03','spine02','spine01','neck01','neck02','neck03','head']
def fb(b):
    if b in FB: return b
    s=b[-2:]; k=b[:-2]
    if k.startswith('finger') or k=='wrist': return 'hand'+s
    for a,c in(('upperarm','upperarm'),('lowerarm','lowerarm'),('upperleg','upperleg'),('lowerleg','lowerleg')):
        if k.startswith(a): return c+s
    return k+s
class Fig:
    def __init__(s,name,h,ps,planted=(),release=None,amp=1.):
        s.name=name; s.h=h; s.ps=ps; old=bpy.data.collections.get(name); 
        s.col=bpy.data.collections.new(name); bpy.context.scene.collection.children.link(s.col)
        s.root=bpy.data.objects.new(name,None); s.root.empty_display_size=.3; s.col.objects.link(s.root)
        for k,v,mx in(('breath',1.,3.),('phase',0.,100.),('release',0.,1.)): 
            s.root[k]=v; s.root.id_properties_ui(k).update(min=0.,max=mx,soft_min=0.,soft_max=mx)
        ad=bpy.data.armatures.new(name+'_RIG'); s.arm=bpy.data.objects.new(name+'_RIG',ad); s.col.objects.link(s.arm); s.arm.parent=s.root; s.arm.hide_render=True; s.arm.display_type='WIRE'
        bpy.context.view_layer.objects.active=s.arm; bpy.ops.object.mode_set(mode='EDIT'); eb=ad.edit_bones; done=[]
        for b in h.order:
            f=fb(b)
            if f in done: continue
            done.append(f); e=eb.new(f); P=ps.P[b]; e.head=P; limb=f[:-2] in('upperarm','lowerarm','upperleg','lowerleg')
            if limb: nx={'upperarm':'lowerarm01','lowerarm':'wrist','upperleg':'lowerleg01','lowerleg':'foot'}[f[:-2]]+f[-2:]; e.tail=ps.P[nx]
            else: e.tail=P+np.array([0,.06,0]); e.roll=0
            par=h.par[b]
            if par and f[:-2]!='foot' and not(f[:-2]=='hand' and f[-2:] in planted): e.parent=eb[fb(par)]
            if limb and f[:-2] in('lowerarm','lowerleg'): e.use_connect=True
        bpy.ops.object.mode_set(mode='OBJECT'); s.names=done; pb=s.arm.pose.bones
        for sd in('.L','.R'):
            for a,t in((('lowerarm','hand') if sd in planted else (None,None)),('lowerleg','foot')):
                if a: c=pb[a+sd].constraints.new('IK'); c.target=s.arm; c.subtarget=t+sd; c.chain_count=2
        for b in pb: b.rotation_mode='XYZ'
        s.M=np.zeros((len(h.order),len(done))); 
        for b,i in h.bi.items(): s.M[i,done.index(fb(b))]=1
        A=amp; br='breath*sin(frame*0.0655+phase)'; br2='breath*sin(frame*0.0655+phase-0.5)'; sw='breath*sin(frame*0.0231+phase*0.7+0.6)'; sw2='breath*sin(frame*0.0314+phase*0.5+2.1)'
        rl=release or {}
        D={('root','location',0):f'{.005*A}*{sw}',('root','location',1):f'{.003*A}*{sw2}',('root','rotation_euler',1):f'{-.006*A}*{sw}',
           ('spine03','rotation_euler',0):f'{.006*A}*{br}+{-.004*A}*{sw2}',('spine02','location',2):f'{.0018*A}*{br}',('spine02','rotation_euler',0):f'{.007*A}*{br}',
           ('spine04','rotation_euler',1):f'{.008*A}*{sw}',('neck01','rotation_euler',0):f'{-.011*A}*{br2}',('head','rotation_euler',0):f'{.010*A}*{sw2}',('head','rotation_euler',2):f'{.014*A}*{sw}',('head','rotation_euler',1):f'{-.006*A}*{sw}',
           ('clavicle.L','location',2):f'{.0032*A}*{br}',('clavicle.R','location',2):f'{.0032*A}*{br}'}
        for sd in('.L','.R'):
            if sd not in planted: D[('upperarm'+sd,'rotation_euler',0)]=f'{.006*A}*{br2}'
        for k,v in rl.items(): D[k]=(D[k]+'+' if k in D else '')+f'{v}*release'
        for (b,pth,i),ex in D.items():
            fc=pb[b].driver_add(pth,i); d=fc.driver; d.type='SCRIPTED'
            for nm in('breath','phase','release'):
                if nm in ex: v=d.variables.new(); v.name=nm; v.targets[0].id=s.root; v.targets[0].data_path='["%s"]'%nm
            d.expression=ex.replace('+-','-')
    def mesh(s,n,V,F,W,mat,sub=0,solid=0,attrs=None,rigid=None):
        o=mkobj(s.name+'_'+n,V,F,s.col,mat); o.parent=s.arm
        if rigid: W=np.zeros((len(V),len(s.names))); W[:,s.names.index(rigid)]=1
        else: W=W@s.M
        for i,b in enumerate(s.names):
            w=np.round(W[:,i],3); idx=np.nonzero(w>.004)[0]
            if len(idx)==0: continue
            g=o.vertex_groups.new(name=b)
            for v in np.unique(w[idx]): g.add(idx[w[idx]==v].tolist(),float(v),'REPLACE')
        if len({tuple(r) for r in np.round(W[:50],3)})>=1: m=o.modifiers.new('Armature','ARMATURE'); m.object=s.arm
        if solid: m=o.modifiers.new('Solid','SOLIDIFY'); m.thickness=solid; m.offset=-1
        if sub: m=o.modifiers.new('Subsurf','SUBSURF'); m.levels=min(sub,1); m.render_levels=sub
        vattr(o,'pos0',V); sd=(attrs or {}).get('seamd'); vattr(o,'seamd',sd if sd is not None else np.ones((len(V),3)))
        return o
    def bone_child(s,o,bone):
        o.parent=s.arm; o.parent_type='BONE'; o.parent_bone=bone
        b=s.arm.data.bones[bone]; M=b.matrix_local@Matrix.Translation((0,b.length,0)); o.matrix_parent_inverse=M.inverted()
    def headx(s,P): sh=P.shape; b='head'; return ((P.reshape(-1,3)-s.h.head[b])@s.ps.R[b].T+s.ps.P[b]).reshape(sh)
    def unp(s,S):
        if not getattr(s,'trees',None): return S
        from chars import unpoke
        k=S[...,2].min(1)<s.trees_z if hasattr(s,'trees_z') else np.ones(len(S),bool); S=S.copy(); S[k]=unpoke(S[k],s.trees,*getattr(s,'upd',(.004,.03))); return S
    def hair(s,n,S,r,mat): o=hairs.curves(s.name+'_'+n,s.unp(s.headx(S).reshape(S.shape)),r,mat,s.col); s.bone_child(o,'head'); return o
def bodypart(h,ps,sel_names=None,facesel=None,V=None):
    """faces of the body mesh where all verts satisfy facesel(rest V, W)"""
    V=h.V if V is None else V; F=[h.F[f] for f in h.G['body']]; ok=facesel; F=[f for f in F if all(ok[v] for v in f)]; u,F=sub_faces(V,F); return u,ps.apply(V[u],h.W[u]),F,h.W[u]
def grp(h,names): return sum(h.W[:,h.bi[n]] for n in names)
def handsel(h,sd,fore=.0):
    w=h.head['wrist'+sd]; d=n_(w-h.head['lowerarm01'+sd]); t=(h.V-w)@d; lat=np.linalg.norm(h.V-w-np.outer(t,d),axis=1); return (t>-fore)&(h.V[:,0]*(1 if sd=='.R' else -1)>.15)&(lat<.25)
def seamlines(V0,lines):
    """groove attr: lines=list of fn(V0)->distance(m)"""
    d=np.min([l(V0) for l in lines],0); return np.exp(-(d/.0035)**2)
def skin_mats():
    return dict(AIONA=mats.skin('SkinAiona','#D9A988'),RUTH_OLD=mats.skin('SkinRuthOld','#D8B09A',.35),RUTH_YOUNG=mats.skin('SkinRuthYoung','#E3B79C'),DANNY=mats.skin('SkinDanny','#D2A07E'))
def eyes_closed(h,amt=1):
    for sd in('left','right'):
        try: i,x=mh.target('expression/units/caucasian/eye-%s-closure'%sd); h.V[i]+=mh.conv(x)*h.k*amt
        except Exception as e: print('eye',e)
def head_obj(fg,skinmat,brow,neckcut=-.10,ztop=9):
    h=fg.h; z=h.head['neck01'][2]; w=grp(h,FB[6:]); sel=((h.V[:,2]>z+neckcut)&(np.abs(h.V[:,0])<.16)&(h.V[:,2]<ztop))
    u,P,F,W=bodypart(h,fg.ps,facesel=sel); fg.mesh('Head',P,F,W,skinmat,sub=1)
    for e in('helper-l-eye','helper-r-eye'):
        u=h.verts(e); m={a:i for i,a in enumerate(u)}; fg.mesh(e[7:],fg.ps.apply(h.V[u],h.W[u]),[[m[v] for v in h.F[f]] for f in h.G[e]],h.W[u],mats.plain('Eye','#E8E4DC',.25))
def shoes(fg,sh,mu,ms,sub=1):
    for sd in('.L','.R'):
        (V,F),(SV,SF)=sh.parts[sd]; W=sh.W(len(V),sd); fg.mesh('Shoe'+sd,fg.ps.apply(V,W),F,None,mu,sub=sub,solid=.003,rigid='foot'+sd)
        W=sh.W(len(SV),sd); o=fg.mesh('Sole'+sd,fg.ps.apply(SV,W),SF,None,ms,rigid='foot'+sd); 
        b=o.modifiers.new('Bevel','BEVEL'); b.width=.0015; b.segments=2; b.limit_method='ANGLE'
def wallish(): pass
