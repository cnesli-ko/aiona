from core import *
class Skull:
    def __init__(s,h):
        s.h=h; idx=[f for f in h.G['body'] if max(h.V[v,2] for v in h.F[f])>h.head['head'][2]-.10]
        s.t=bvh(h.V,[h.F[f] for f in idx]); top=h.V[h.body,2].max(); ty=h.V[h.body][h.V[h.body,2]>top-.01][:,1].mean()
        hd=h.V[h.body]; hd=hd[hd[:,2]>top-.10]; s.top=top; s.C=np.array([0,(hd[:,1].min()+hd[:,1].max())/2,top-.095]) # widest level
        ears=h.V[h.body]; e=ears[(ears[:,2]>top-.18)]; s.ear=e[np.argmax(e[:,0])]
    def r(s,d):
        q=s.t.ray_cast(Vector(s.C+np.array(d)*.35),Vector(-np.array(d))); return .35-q[3] if q[0] else .09
    def pol(s,th,ph): return np.array([math.cos(ph)*math.cos(th),math.cos(ph)*math.sin(th),math.sin(ph)])
    def rz(s,th,z):
        d=np.array([math.cos(th),math.sin(th),0]); q=s.t.ray_cast(Vector((s.C[0]+d[0]*.3,s.C[1]+d[1]*.3,z)),Vector(-d)); return .3-q[3] if q[0] else .07
def table(sk):
    """smoothed skull radius table over th,phi (no ears) and nape radius"""
    T=np.linspace(-np.pi,np.pi,73); Ph=np.linspace(0,np.pi/2,19); R=np.array([[sk.r(sk.pol(t,p)) for p in Ph] for t in T])
    for _ in range(3): R[1:-1]=.5*R[1:-1]+.25*(R[2:]+R[:-2]); R[0]=R[-1]=.5*R[0]+.25*(R[1]+R[-2])
    from scipy.interpolate import RegularGridInterpolator as I
    f=I((T,Ph),R,bounds_error=False,fill_value=None); 
    Zs=np.linspace(-.12,0,13); Rz=np.array([[sk.rz(t,sk.C[2]+z) for z in Zs] for t in T]); g=I((T,Zs),Rz,bounds_error=False,fill_value=None)
    return (lambda th,ph:f(np.stack([(th+np.pi)%(2*np.pi)-np.pi,ph],-1))),(lambda th,z:g(np.stack([(th+np.pi)%(2*np.pi)-np.pi,z],-1)))
def vnoise(x,seed=0):
    r=np.random.default_rng(seed).normal(size=4096); i=np.floor(x).astype(int); f=x-i; f=f*f*(3-2*f); return r[i%4096]*(1-f)+r[(i+1)%4096]*f
def bob(sk,length,N=15000,thick=.018,face=62,tuck=.012,flip=0,npts=16,jit=.006,volume=0,bulge=.010,seed=1,front_len=0,wave=.0012,layer_min=.25,crown=0.):
    """returns strands (N,npts,3) rest space and inner volume mesh. length = distance below widest head level"""
    f,g=table(sk); r=np.random.default_rng(seed); C=sk.C; fa=math.radians(face)
    # roots
    u=r.uniform(-1,1,N*4); sp=r.uniform(-.55,1,N*4); th=u*np.pi; ph=np.arcsin(np.clip(sp,-1,1)); z=sp
    df=np.abs((th-np.pi/2+np.pi)%(2*np.pi)-np.pi) # angle from front
    hair=(df>math.radians(80))|(ph>np.radians(42)-df*.25)
    ok=hair&~((sp<0)&(df<math.radians(95))); th,ph,sp,df=[a[ok][:N] for a in(th,ph,sp,df)]; n=len(th)
    sgn=np.sign((th-np.pi/2+np.pi)%(2*np.pi)-np.pi); sgn[sgn==0]=1
    dend=np.maximum(df,fa+ (df/np.pi)*.35+r.uniform(0,.12,n)) # opened face
    lay=np.clip(layer_min+(1-layer_min)*(np.clip((sp+.5)/1.3,0,1)**.8)+r.normal(0,.06,n),.1,1.02)
    # clumps
    cl=vnoise(dend*sgn*22+50,3)*.5+.6*vnoise(dend*sgn*60+90,4)
    lay=lay+.09*cl*lay
    ph0=np.maximum(ph,0); zroot=np.minimum(sp,0)*.11
    Ls=(ph0*.1)+ (length+zroot)+front_len*np.clip(np.cos(dend),0,1)
    t=np.linspace(0,1,npts); out=np.zeros((n,npts,3)); L0=ph0*.1; endj=r.normal(0,jit,n)+.004*vnoise(dend*sgn*14+20,8)
    for k,tt in enumerate(t):
        s=tt*(Ls+endj); up=s<L0; p=np.where(up,ph0-s/.1,0); zz=np.where(up,0,-(s-L0)+zroot)
        q=smooth(0,1,np.clip(s/np.maximum(.085,L0*.9),0,1)); d=df+(dend-df)*q; tht=np.pi/2+sgn*d
        rs=f(tht,p); below=-zz
        env=f(tht,p*0)  # outer envelope below the widest level hangs from widest radius
        blend=smooth(0,.06,s); hang=g(tht,np.clip(zz,-.12,0)); outer=np.where(up,rs,np.maximum(env*1.0,hang)); inner=np.where(up,rs,np.minimum(hang+.012,env+.02))
        base=inner+(outer-inner)*np.clip(lay*1.15,0,1)*blend
        e=np.clip(below/max(length,1e-3),0,1); bz=bulge*np.sin(np.clip(e*1.05,0,1)*np.pi)*lay-tuck*e**3+flip*smooth(.62,1.0,e)**1.5*(.6+.4*lay)
        rad=base+.003+thick*lay*(1-blend)*smooth(.5,1.35,ph0)+(thick*lay+volume*np.sin(np.minimum(p,1.3)*1.6+.35)*lay)*blend+crown*smooth(.2,.9,p)*np.where(df>1.6,1,.4)*blend*lay+bz*blend
        w=wave*np.sin(s*40+vnoise(dend*sgn*9+60,11)*6)*tt
        tht=tht+w/np.maximum(rad,.02); 
        if flip: zz=zz+flip*.9*smooth(.80,1.0,e)**1.5*0
        out[:,k]=C+np.stack([rad*np.cos(p)*np.cos(tht),rad*np.cos(p)*np.sin(tht),rad*np.sin(p)+zz],-1)
    # inner volume
    tg=np.pi/2+np.linspace(fa+.12,2*np.pi-fa-.12,60); sg=np.linspace(0,1,24); G=[]
    for s_ in sg:
        s1=s_*(np.pi/2*.1+length-.02); p=np.full(60,max(np.pi/2-s1/.1,0)); zz=-max(0,s1-np.pi/2*.1); o=f(tg,p) if zz==0 else np.maximum(f(tg,p*0),0)
        e=-zz/length; rad=o+thick*(.45 if p[0]<1.2 else .12)+bulge*.45*math.sin(e*np.pi)-tuck*e**3+crown*.6*smooth(.2,.9,p)+flip*.6*smooth(.62,1,e)**1.5
        G.append(C+np.stack([rad*np.cos(p)*np.cos(tg),rad*np.cos(p)*np.sin(tg),rad*np.sin(p)+zz],-1))
    G=np.array(G); F=[[i*60+j,(i+1)*60+j,(i+1)*60+j+1,i*60+j+1] for i in range(23) for j in range(59)]
    return out,(G.reshape(-1,3),F)
def cap(sk,off=.0025,front=42,nape=-.55,sel=None,margin=0,top=9):
    """scalp-hugging base (painted hairline): offset patch of the head sphere"""
    f,g=table(sk); th=np.linspace(-np.pi,np.pi,73); P=[];ids={};F=[]
    phs=np.linspace(-.6,np.pi/2,26)
    G=np.zeros((26,73,3))
    for i,p in enumerate(phs):
        r=f(th,np.full(73,max(p,0))) if p>=0 else g(th,np.full(73,p*.16)); G[i]=sk.C+(np.stack([(r+off)*np.cos(max(p,0))*np.cos(th),(r+off)*np.cos(max(p,0))*np.sin(th),(r+off)*np.sin(max(p,0))+min(p,0)*.16],-1))
    for i in range(25):
        for j in range(72):
            t=(th[j]+th[j+1])/2; p=(phs[i]+phs[i+1])/2; df=abs((t-np.pi/2+np.pi)%(2*np.pi)-np.pi)
            if haired(df,p-margin) and p<top: F.append([i*73+j,i*73+j+1,(i+1)*73+j+1,(i+1)*73+j])
    u,F=sub_faces(G.reshape(-1,3),F); return G.reshape(-1,3)[u],F
NAPE=[-.62]
def haired(df,p):
    lim=np.radians(48)-df*.22; lim=np.where(df>math.radians(68),np.radians(12),lim); lim=np.where(df>math.radians(84),-.12,lim); lim=np.where(df>math.radians(104),-.30,lim); lim=np.where(df>math.radians(120),NAPE[0],lim); return p>lim
def pulled(sk,bun,N=11000,off=.006,npts=14,seed=2,loose=.0025,sag=.006):
    """strands swept over the skull to a bun point (rest space)"""
    f,g=table(sk); r=np.random.default_rng(seed); th=r.uniform(-np.pi,np.pi,N*3); sp=r.uniform(-.6,1,N*3); ph=np.where(sp>0,np.arcsin(np.clip(sp,0,1)),sp)
    df=np.abs((th-np.pi/2+np.pi)%(2*np.pi)-np.pi); ok=haired(df,ph); th,ph=th[ok][:N],ph[ok][:N]; n=len(th)
    def surf(d): # direction from C -> radius
        t=np.arctan2(d[:,1],d[:,0]); p=np.arcsin(np.clip(d[:,2]/np.linalg.norm(d,axis=1),-1,1)); rr=f(t,np.maximum(p,0)); return rr
    p0=np.stack([np.cos(np.maximum(ph,0))*np.cos(th),np.cos(np.maximum(ph,0))*np.sin(th),np.sin(np.maximum(ph,0))+np.minimum(ph,0)*1.2],-1)
    d0=p0/np.linalg.norm(p0,axis=1,keepdims=True); R=f(th,np.maximum(ph,0)); zn=np.minimum(ph,0)*.16; Rn=np.where(ph<0,g(th,zn),R)
    P0=sk.C+np.where((ph<0)[:,None],np.stack([Rn*np.cos(th),Rn*np.sin(th),zn],-1),d0*R[:,None])
    out=np.zeros((n,npts,3)); lay=r.uniform(.3,1,n); cl=vnoise(th*16+40,5); jb=r.normal(0,1,(n,3)); jb/=np.linalg.norm(jb,axis=1,keepdims=True)
    B=bun+jb*np.array([.02,.008,.014]); dB=B-sk.C; rB=np.linalg.norm(dB,axis=1); dB/=rB[:,None]; d1=(P0-sk.C); r1=np.linalg.norm(d1,axis=1); d1/=r1[:,None]
    om=np.arccos(np.clip((d1*dB).sum(1),-1,1))
    for k,t in enumerate(np.linspace(0,1,npts)):
        d=(np.sin((1-t)*om)[:,None]*d1+np.sin(t*om)[:,None]*dB)/np.maximum(np.sin(om),1e-3)[:,None]; d/=np.linalg.norm(d,axis=1,keepdims=True)
        d[:,2]-=.05*np.sin(np.pi*t)*(np.abs(d1[:,0]))   # sweep slightly low over the ears
        d/=np.linalg.norm(d,axis=1,keepdims=True)
        el=np.arcsin(d[:,2]); tt=np.arctan2(d[:,1],d[:,0]); rs=np.where(el>0,f(tt,np.maximum(el,0)),1); zz=np.minimum(d[:,2],0)/np.maximum(np.sqrt(1-d[:,2]**2),.2)*.085
        rl=g(tt,np.maximum(zz,-.12))/np.maximum(np.cos(el),.3); rs=np.where(el>0,rs,rl)
        rr=np.where(t<1,rs,rs)+off*smooth(0,.25,t)*lay*(1+.35*cl)+loose*np.sin(t*np.pi)*lay
        w=smooth(.8,1,t); out[:,k]=sk.C+d*(rr*(1-w)+np.maximum(rB,rr*0)*w)[:,None]
    return out
def bun_coil(c,nrm,R=.03,r=.017,N=3500,npts=22,turns=1.1,seed=3):
    r_=np.random.default_rng(seed); nrm=n_(nrm); a=n_(np.cross(nrm,(0,0,1))); b=np.cross(nrm,a); out=np.zeros((N,npts,3)); t0=r_.uniform(0,2*np.pi,N); u=r_.uniform(0,2*np.pi,N); q=np.sqrt(r_.uniform(.72,1,N)); tw=1.6
    for k,t in enumerate(np.linspace(0,1,npts)):
        an=t0+t*turns*2*np.pi*.55; uu=u+t*tw+0; lob=1+.16*np.abs(np.sin(an*1.5+1)); rr=r*q*lob; cen=c+np.outer(np.cos(an),a)*R*1.05+np.outer(np.sin(an),b)*R*.95
        ro=np.outer(np.cos(an),a)+np.outer(np.sin(an),b); out[:,k]=cen+ro*(rr*np.cos(uu))[:,None]+np.outer(rr*np.sin(uu)+.004*np.sin(an*2),nrm)
    # filler
    return out
def crop(sk,N=9000,L=.016,npts=5,seed=5,down=.75,zone=9):
    f,g=table(sk); r=np.random.default_rng(seed); th=r.uniform(-np.pi,np.pi,N*3); sp=r.uniform(-.62,1,N*3); ph=np.where(sp>0,np.arcsin(np.clip(sp,0,1)),sp); df=np.abs((th-np.pi/2+np.pi)%(2*np.pi)-np.pi)
    ok=haired(df,ph)&(sp<zone); th,ph=th[ok][:N],ph[ok][:N]; n=len(th); R=np.where(ph>0,f(th,np.maximum(ph,0)),g(th,np.minimum(ph,0)*.16)); cp=np.cos(np.maximum(ph,0))
    P=sk.C+np.stack([R*cp*np.cos(th),R*cp*np.sin(th),R*np.sin(np.maximum(ph,0))+np.minimum(ph,0)*.16],-1); nr=np.stack([cp*np.cos(th),cp*np.sin(th),np.sin(np.maximum(ph,0))],-1)
    tn=np.stack([-np.sin(np.maximum(ph,0))*np.cos(th)*-1,-np.sin(np.maximum(ph,0))*np.sin(th)*-1,-cp],-1)+r.normal(0,.12,(n,3)); ln=L*(1-.72*smooth(-.1,-.6,ph))*r.uniform(.7,1.1,n)
    return np.stack([P+nr*(.0005+(1-down)*t*ln*1.0)[:,None]+tn*(t*ln*down)[:,None] for t in np.linspace(0,1,npts)],1)
def curves(name,S,rad,mat,col):
    n,k=S.shape[:2]; c=bpy.data.hair_curves.new(name); c.add_curves([k]*n); c.attributes['position'].data.foreach_set('vector',S.astype(np.float32).ravel())
    a=c.attributes.get('radius') or c.attributes.new('radius','FLOAT','POINT'); t=np.linspace(0,1,k); a.data.foreach_set('value',np.tile(rad*(1-.75*t**3),n).astype(np.float32))
    c.materials.append(mat); o=bpy.data.objects.new(name,c); col.objects.link(o); return o
