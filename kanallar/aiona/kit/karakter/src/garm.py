from core import *
import mats
from scipy.spatial import ConvexHull
ARM=('shoulder01','upperarm01','upperarm02','lowerarm01','lowerarm02','wrist')
def wsum(h,W,names): return sum(W[:,h.bi[n]] for n in names)
def armw(h,W): return wsum(h,W,[b+s for b in ARM for s in('.L','.R')]+['finger%d-%d%s'%(i,j,s) for i in range(1,6) for j in(1,2,3) for s in('.L','.R')])
def hull_r(P,c,th):
    H=ConvexHull(P[:,:2]-c); Q=(P[:,:2]-c)[H.vertices]; r=np.zeros(len(th)); d=np.stack([np.cos(th),np.sin(th)],1)
    for a,b in zip(Q,np.roll(Q,-1,0)):
        e=b-a; den=d[:,0]*e[1]-d[:,1]*e[0]; den=np.where(abs(den)<1e-12,1e-12,den)
        t=(a[0]*e[1]-a[1]*e[0])/den; u=(a[0]*d[:,1]-a[1]*d[:,0])/den
        ok=(u>=-1e-6)&(u<=1+1e-6)&(t>0); r=np.where(ok,np.maximum(r,t),r)
    return r
def coat(h,hem,zc=1.02,ease=.016,flare=.12,rowh=.035,sleeve_ease=.014,cuff=.022,neckz=None,sleeve_ext=.02,vent=.45,fullback=.0,waist=0,hipease=.02,flare_pow=1.0,folds=0,yoke=.35,pad=.01,aline=0,cuffpin=1.,petti=(1.0,.66)):
    idx=h.verts('helper-tights'); m={a:i for i,a in enumerate(idx)}; V=h.V[idx].copy(); W=h.W[idx]
    F=[[m[v] for v in h.F[f]] for f in h.G['helper-tights']]
    aw=armw(h,W); zc*=h.s; neckz=neckz or h.head['neck01'][2]
    wr={s:(h.head['wrist'+s],n_(h.head['wrist'+s]-h.head['lowerarm01'+s])) for s in('.L','.R')}
    def keep(f):
        c=V[f].mean(0); 
        if aw[f].mean()>.5:
            p,d=wr['.R' if c[0]>0 else '.L']; return (c-p)@d<.0
        return c[2]>zc and c[2]<neckz+ (.012 if c[1]<h.head['neck01'][1] else -.012-.25*(c[1]-h.head['neck01'][1]))
    F=[f for f in F if keep(f)]; u,F=sub_faces(V,F); V=V[u]; W=W[u]; aw=aw[u]
    N=normals(V,F); 
    if (N*(V-V.mean(0))).sum()<0: F=[f[::-1] for f in F]; N=-N
    A=neigh(len(V),F); V0=V.copy()
    loops=boundary_loops(F); loops.sort(key=lambda l:V[l,2].mean()); print('loops',[(len(l),V[l].mean(0).round(2)) for l in loops])
    waistl=[l for l in loops if abs(V[l,0].mean())<.05 and abs(V[l,2].mean()-zc)<.1][0]
    neckl=[l for l in loops if abs(V[l,0].mean())<.05 and V[l,2].mean()>zc+.2][0]
    cuffs=[l for l in loops if abs(V[l,0].mean())>.2]
    # torso ease + smoothing (outward only)
    off=np.where(aw>.5,sleeve_ease,ease)
    P=V+N*off[:,None]
    for _ in range(14):
        S=.4*P+.6*(A@P); S[neckl]=P[neckl]
        d=((S-V0)*N).sum(1); S+=N*np.maximum(0,off*.75-d)[:,None]; P=S
    for s in('.L','.R'):
        q0=h.head['upperarm01'+s]+np.array([.0,0,.045]); sg=1 if s=='.R' else -1
        P+=np.outer(np.exp(-(((P-q0)**2).sum(1))/.05**2)*pad,n_([.6*sg,0,1]))
    if aline:
        bz=h.head['spine01'][2]-.10*h.s; tb0=P[aw<.4]; cb=np.array([0,V0[aw<.4][:,1].mean()])
        ii=np.nonzero((aw<.4)&(P[:,2]<bz+.03))[0]; q=P[ii]; t_=np.arctan2(q[:,1]-cb[1],q[:,0]); rr=np.hypot(q[:,0],q[:,1]-cb[1]); Rb=hull_r(tb0[abs(tb0[:,2]-bz)<.03],cb,t_)
        tr=np.maximum(rr,Rb*(1+.0*(bz-q[:,2]))*aline+rr*(1-aline)); w_=smooth(bz+.03,bz-.06,q[:,2]); tr=rr+(tr-rr)*w_; P[ii,0]=tr*np.cos(t_); P[ii,1]=cb[1]+tr*np.sin(t_)
        for _ in range(4): S=.5*P+.5*(A@P); m_=(aw<.4)&(P[:,2]<bz+.05); P[m_]=S[m_]
    tb_=V0[aw<.3]; cb=np.array([0,V0[waistl][:,1].mean()]); q=P[waistl]; t_=np.arctan2(V0[waistl][:,1]-cb[1],V0[waistl][:,0]); Rw=hull_r(tb_[abs(tb_[:,2]-zc)<.03],cb,t_)+ease+waist
    if aline: Rw=np.maximum(Rw,np.hypot(q[:,0],q[:,1]-cb[1]))
    P[waistl]=np.stack([Rw*np.cos(t_),cb[1]+Rw*np.sin(t_),np.full(len(waistl),V0[waistl][:,2].mean())],1)
    dz_=np.where(aw<.4,P[:,2]-V0[waistl][:,2].mean(),1); nw_=(dz_<.11); nw_[waistl]=False
    for _ in range(10): S=.4*P+.6*(A@P); P[nw_]=S[nw_]
    # sleeve: widen toward the cuff
    for s in('.L','.R'):
        sh,wr0=h.head['upperarm01'+s],h.head['wrist'+s]; el=h.head['lowerarm01'+s]
        sel=np.nonzero((aw>.75)&((V[:,0]>0)==(s=='.R')))[0]
        for i in sel:
            p=P[i]; d=n_(wr0-el); t=(p-el)@d; L=np.linalg.norm(wr0-el)
            if t>0:
                q=el+d*t; r=p-q; rl=np.linalg.norm(r); rt=.046+cuff*.6*smooth(0,L,t); P[i]=q+r/rl*max(rl+cuff*.25*smooth(0,L,t),rt)
    # cuff extension
    V=P; Wl=[W]; Vl=[V]; F=list(F); n=len(V)
    for l in cuffs:
        s='.R' if V[l,0].mean()>0 else '.L'; d=n_(h.head['wrist'+s]-h.head['lowerarm01'+s]); prev=l
        # planar cuff
        c=V[l].mean(0); 
        t0=(c-h.head['wrist'+s])@d
        for v in l: V[v]-=d*((V[v]-c)@d)*.9
        gap=sleeve_ext-t0; nk_=max(2,int(round(gap/.022)))
        for k in range(1,nk_+1):
            ring=V[l]+d*gap*k/nk_+(V[l]-c)*.02*k; new=list(range(n,n+len(l))); Vl.append(ring); Wl.append(W[l]); n+=len(l)
            for i in range(len(l)): j=(i+1)%len(l); F.append([prev[j],prev[i],new[i],new[j]])
            prev=new
    # skirt
    l=waistl; tg=h.V[h.verts('helper-tights')]; tw=h.W[h.verts('helper-tights')]; taw=armw(h,tw); tb=tg[taw<.3]
    hipz=h.head['upperleg01.L'][2]-.05; cy=tb[abs(tb[:,2]-hipz)<.05][:,1]; c=np.array([0,(cy.min()+cy.max())/2])
    q=V[l]; th=np.arctan2(q[:,1]-c[1],q[:,0]); r0=np.hypot(q[:,0],q[:,1]-c[1])
    # even out angles progressively
    order=np.argsort(th); lin=np.empty(len(l)); lin[order]=np.linspace(-np.pi,np.pi,len(l),endpoint=False)
    front=np.argmin(abs(((th-np.pi/2)+np.pi)%(2*np.pi)-np.pi)); lin+=np.pi/2-lin[front]
    lin=th+((lin-th+np.pi)%(2*np.pi)-np.pi)
    z0=q[:,2]; nr=int(round((z0.mean()-hem)/rowh)); prev=list(l); rmax=r0.copy(); root=np.zeros((len(l),W.shape[1])); root[:,h.bi['root']]=1
    rows=[list(l)]
    for k in range(1,nr+1):
        t=k/nr; z=z0+(hem-z0)*t; zm=z.mean(); tt=th+(lin-th)*smooth(0,.3,t)
        if zm>hipz: rb=hull_r(tb[abs(tb[:,2]-zm)<.025],c,tt)+hipease; rmax=np.maximum(rmax,rb); r=rmax.copy(); 
        r=rmax+flare*max(0,(z0.mean()-zm))**flare_pow
        if folds: r=r*(1+folds*smooth(.15,1,t)*np.cos(tt*9+1.2*np.sin(tt*2)))
        r=.0*r0+r
        ring=np.stack([c[0]+r*np.cos(tt),c[1]+r*np.sin(tt)-fullback*t*np.clip(-np.sin(tt),0,1),z],1)
        if k<=2: ring[:,:2]=ring[:,:2]*(k/3)+(1-k/3)*(q[:,:2]+(ring[:,:2]-q[:,:2])*(k/3))
        new=list(range(n,n+len(l))); Vl.append(ring); wt=smooth(0,.18,t); Wl.append(W[l]*(1-wt)+root*wt); n+=len(l)
        for i in range(len(l)): j=(i+1)%len(l); F.append([prev[j],prev[i],new[i],new[j]])
        prev=new; rows.append(new)
    V=np.concatenate(Vl); W=np.concatenate(Wl)
    tag=np.zeros((len(V),3)); tag[neckl,0]=1; tag[:len(aw),1]=aw; tag[len(aw):,1]=[1. if abs(x_)>.3 else 0. for x_ in V[len(aw):,0]]
    # consistent winding check
    Vs,Fs,Ws=subdivide(V,F,np.concatenate([W,tag],1)); 
    # vent: split centre back below hem+vent
    if vent:
        import scipy.spatial as ss
        bi=int(np.argmin(np.where(True,abs(((lin+np.pi/2)+np.pi)%(2*np.pi)-np.pi),0))); 
        # column of verts at angle bi through all subdivided rows
        col=[r[bi] for r in rows]; X0=V[col]
        cand=[]; 
        for a,b in zip(col[:-1],col[1:]):
            for p in (V[a],(V[a]+V[b])/2): pass
        # follow connectivity in subdivided mesh: original verts keep index; edge mids via edge lookup
        E=list(edges_of(F).keys()); ei={e:i+len(V) for i,e in enumerate(E)}
        chain=[]
        for a,b in zip(col[:-1],col[1:]): chain+= [a,ei[(min(a,b),max(a,b))]]
        chain.append(col[-1]); chain=[v for v in chain if Vs[v,2]<hem+vent]
        cs=set(chain[1:]); dup={}; nv=len(Vs); add=[]
        for v in chain[1:]: dup[v]=nv+len(add); add.append(v)
        Vs=np.concatenate([Vs,Vs[add]]); Ws=np.concatenate([Ws,Ws[add]])
        ch=set(chain); 
        for fi,f in enumerate(Fs):
            if any(v in cs for v in f):
                cx=np.mean([Vs[v,0]-X0[0,0]*0 for v in f if v not in ch] or [0]); ref=np.mean([Vs[v,0] for v in f if v in ch])
                if cx<ref: Fs[fi]=[dup.get(v,v) for v in f]
        # underlap strip on the dup side
        ds=[chain[0]]+[dup[v] for v in chain[1:]]; base=len(Vs); av=[];
        for w in (1,2):
            av.append(Vs[ds]+np.array([.022*w,.006,0]))
        Vs=np.concatenate([Vs]+av); Ws=np.concatenate([Ws,Ws[ds],Ws[ds]]); a=ds
        for w in (0,1):
            b=[base+w*len(ds)+i for i in range(len(ds))]
            for i in range(1 if w==0 else 0,len(ds)-1): Fs.append([a[i],a[i+1],b[i+1],b[i]])
            a=b
    W=Ws[:,:-3]; tag=Ws[:,-3:]
    # pins
    nl=V[neckl]; dn=np.sqrt(((Vs[:,None]-nl[None])**2).sum(-1)).min(1)
    N=normals(Vs,Fs); 
    pin=np.maximum(smooth(.05,.0,dn),yoke*smooth(.45,.8,N[:,2])*smooth(h.head['upperarm01.L'][2]-.06,h.head['upperarm01.L'][2]+.01,Vs[:,2])*(tag[:,1]<.9))
    pin[dn<.004]=1
    for s in('.L','.R'):
        w0=h.head['wrist'+s]; d=n_(w0-h.head['lowerarm01'+s]); t_=(Vs-w0)@d; m_=(tag[:,1]>.6)&((Vs[:,0]>0)==(s=='.R')); pin=np.where(m_,np.maximum(pin,cuffpin*smooth(-.05,-.005,t_)),pin)
    pz=np.linspace(petti[0]*h.s,petti[1]*h.s,14); pth=np.linspace(-np.pi,np.pi,48,endpoint=False); PV=[]; rm=np.zeros(48)
    for z_ in pz: rm=np.maximum(rm*.985,hull_r(tb[abs(tb[:,2]-z_)<.03],c,pth)+.004); PV.append(np.stack([c[0]+rm*np.cos(pth),c[1]+rm*np.sin(pth),np.full(48,z_)],1))
    PV=np.concatenate(PV); PF=[[i*48+j,i*48+(j+1)%48,(i+1)*48+(j+1)%48,(i+1)*48+j][::-1] for i in range(13) for j in range(48)]; PW=np.zeros((len(PV),W.shape[1])); PW[:,h.bi['root']]=1
    # neck loop in subdivided mesh (ordered)
    bl=boundary_loops(Fs); nk=min(bl,key=lambda l:abs(Vs[l]-nl.mean(0)).sum(1).mean())
    return dict(V=Vs,F=Fs,W=W,pin=pin,arm=tag[:,1],neck=nk,c=c,name='coat',ventz=(hem+vent if vent else 0),petti=(PV,PF,PW))
def trousers(h,zw,ease=.012,tilt=0,hemz=.035,r_hem=.105,r_knee=.115,dy=0):
    idx=h.verts('helper-tights'); m={a:i for i,a in enumerate(idx)}; V=h.V[idx].copy(); W=h.W[idx]
    F=[[m[v] for v in h.F[f]] for f in h.G['helper-tights']]; aw=armw(h,W)
    F=[f for f in F if aw[f].mean()<.3 and V[f][:,2].mean()<zw and V[f][:,2].mean()>.075]
    u,F=sub_faces(V,F); V=V[u]; W=W[u]; N=normals(V,F); A=neigh(len(V),F); V0=V.copy()
    P=V+N*ease
    for _ in range(12):
        S=.4*P+.6*(A@P); d=((S-V0)*N).sum(1); S+=N*np.maximum(0,ease*.8-d)[:,None]; P=S
    cz=h.head['upperleg01.L'][2]-.12
    for s in('.L','.R'):
        hp,kn,an=h.head['upperleg01'+s],h.head['lowerleg01'+s],h.head['foot'+s]
        for i in np.nonzero((V[:,2]<cz)&((V[:,0]>0)==(s=='.R')))[0]:
            z=P[i,2]
            ax=kn+(an-kn)*((kn[2]-z)/(kn[2]-an[2])) if z<kn[2] else kn+(hp-kn)*((z-kn[2])/(hp[2]-kn[2]))
            r=P[i,:2]-ax[:2]; rl=np.linalg.norm(r); rt=(r_hem+(r_knee-r_hem)*(z-.05)/(kn[2]-.05)) if z<kn[2] else r_knee
            rt*=(1+.06*abs(n_(r)[1])); w=smooth(cz,cz-.12,z); P[i,:2]=ax[:2]+r/rl*(rl*(1-w)+max(rl,rt)*w)
    n=len(P); Vl=[P]; Wl=[W]
    lo=[l for l in boundary_loops(F) if P[l,2].mean()<.3]
    for l in lo:
        c=P[l].mean(0); P[l,2]=P[l,2]*.3+.7*c[2]; prev=l; k=max(1,int(round((c[2]-hemz)/.03)))
        for j in range(1,k+1):
            ring=P[l].copy(); hz=hemz+tilt*np.clip((P[l,1]-c[1])/.07,-.7,1.3); ring[:,2]+= (hz-P[l,2])*j/k; new=list(range(n,n+len(l))); n+=len(l); Vl.append(ring); Wl.append(W[l])
            for i in range(len(l)): q=(i+1)%len(l); F.append([prev[q],prev[i],new[i],new[q]])
            prev=new
    V=np.concatenate(Vl); W=np.concatenate(Wl); Vs,Fs,Ws=subdivide(V,F,W)
    top=Vs[:,2].max(); pin=np.maximum(smooth(top-.06,top-.02,Vs[:,2]),.45*smooth(hemz+.14,hemz+.0,Vs[:,2])); return dict(V=Vs,F=Fs,W=Ws,pin=pin,name='trousers')
# ------------------------------------------------ surface mapping rest->posed
class Surf:
    def __init__(s,V0,V1,F,W):
        s.F=[t for f in F for t in ([f] if len(f)==3 else [[f[0],f[1],f[2]],[f[0],f[2],f[3]]])]
        s.V0,s.V1,s.W=V0,V1,W; s.t=bvh(V0,s.F); s.N1=normals(V1,F); s.t1=bvh(V1,s.F)
    def _b(s,q,f):
        a,b,c=s.V0[s.F[f]]; M=np.stack([b-a,c-a],1); u=np.linalg.lstsq(M,np.array(q)-a,rcond=None)[0]; return np.array([1-u.sum(),*u])
    def map(s,pts,off=0):
        P=[];Ws=[];Ns=[]
        off=np.broadcast_to(off,(len(pts),))
        for p,o in zip(pts,off):
            q,n,f,d=s.t.find_nearest(Vector(p)); w=s._b(q,f); t=s.F[f]; nr=n_(w@s.N1[t]); P.append(w@s.V1[t]+nr*o); Ws.append(w@s.W[t]); Ns.append(nr)
        return np.array(P),np.array(Ws),np.array(Ns)
    def ray(s,o,d):
        r=s.t.ray_cast(Vector(o),Vector(d)); return np.array(r[0]) if r[0] is not None else None
def slab(surf,grid,t=.004,base=.001,wob=0):
    """grid nu x nv x 3 rest points -> patch lying on the cloth with rounded edges"""
    nu,nv=grid.shape[:2]; o=np.full((nu,nv),t); 
    # duplicate edge ring down to surface
    P,W,_=surf.map(grid.reshape(-1,3),base+t); F=[[i*nv+j,(i+1)*nv+j,(i+1)*nv+j+1,i*nv+j+1] for i in range(nu-1) for j in range(nv-1)]
    ring=[i*nv for i in range(nu)]+[(nu-1)*nv+j for j in range(1,nv)]+[i*nv+nv-1 for i in range(nu-2,-1,-1)]+[j for j in range(nv-2,0,-1)]
    P2,W2,_=surf.map(grid.reshape(-1,3)[ring],-.003); n=len(P); F+=[[ring[i],ring[(i+1)%len(ring)],n+(i+1)%len(ring),n+i] for i in range(len(ring))]
    V=np.concatenate([P,P2]); W=np.concatenate([W,W2]); Nn=normals(V,F); 
    _,_,ns=surf.map(grid.reshape(-1,3)[:1]); 
    if Nn[nu//2*nv+nv//2]@surf.map(grid[nu//2,nv//2][None])[2][0]<0: F=[f[::-1] for f in F]
    return V,F,W
def button(surf,p,r=.011,t=.004,off=.006,seg=20):
    P,W,N=surf.map(np.array([p]),off); n=N[0]; a=n_(np.cross(n,(0,.3,1))); b=np.cross(n,a); V=[];F=[]
    prof=[(0,.5*t),(.35*r,.5*t),(.62*r,.45*t),(.75*r,t),(.93*r,t),(r,.6*t),(r,0),(.8*r,-.4*t),(.2*r,-.5*t),(.2*r,-off)]
    for k,(rr,z) in enumerate(prof):
        for i in range(seg): an=2*np.pi*i/seg; V.append(P[0]+n*z+(a*np.cos(an)+b*np.sin(an))*max(rr,1e-4))
        if k: F+=[[ (k-1)*seg+i,(k-1)*seg+(i+1)%seg,k*seg+(i+1)%seg,k*seg+i] for i in range(seg)]
    return np.array(V),[f[::-1] for f in F],np.repeat(W,len(V),0)
def join(parts):
    V=[];F=[];W=[];n=0
    for v,f,w in parts: V.append(v); F+=[[i+n for i in q] for q in f]; W.append(w); n+=len(v)
    return np.concatenate(V),F,np.concatenate(W)
def collar(h,ps,V,F,W,loop,stand=.035,fall=.075,front=.10,lean=.008,gap=.05,out=.6,rows=9,points=.03):
    """turn-down collar built on posed coat; loop=neck loop ids"""
    P=V[loop]; c=P.mean(0); up=ps.R['neck01'][:,2]; up=n_(up*.5+ps.R['spine01'][:,2]*.5); fw=ps.R['spine01'][:,1]
    d=P-c; ang=np.arctan2(d@ps.R['spine01'][:,0],d@fw) # 0 front
    o=np.argsort(ang); P=P[o]; ang=ang[o]; w=W[loop][o]
    n=61; a=np.linspace(-np.pi+0,np.pi,n); a=np.linspace(gap,2*np.pi-gap,n)
    an=ang%(2*np.pi); q=np.argsort(an); an=an[q]; P=P[q]; w=w[q]
    an=np.r_[an[-1]-2*np.pi,an,an[0]+2*np.pi]; P=np.r_[P[-1:],P,P[:1]]; w=np.r_[w[-1:],w,w[:1]]
    I=lambda M:np.stack([np.interp(a,an,M[:,k]) for k in range(M.shape[1])],1)
    B=I(P); 
    for _ in range(3): B[1:-1]=.5*B[1:-1]+.25*(B[:-2]+B[2:])
    wb=I(w); B2=B-c; od=B2-np.outer(B2@up,up); od/=np.linalg.norm(od,axis=1,keepdims=True)
    fr=np.clip(np.cos(a),0,1) # 1 at front
    tree=bvh(V,F); st=stand*(1-.45*fr); fl=fall+(front-fall)*fr**2
    G=[B-up*.006-od*.002]
    for k in(1,2,3): t=k/3; G.append(B+up*(st*t)[:,None]+od*(lean*t))
    top=G[-1]; G.append(top+up*.004+od*.004); G.append(top+up*.001+od*.0095)
    cur=G[-1]
    for k in range(1,rows+1):
        dirn=-up*(1-out*.5)+od*out*(.45+.55*k/rows); 
        cur=cur+dirn/np.linalg.norm(dirn,axis=1,keepdims=True)*(fl/rows)[:,None]
        cur=push_out(cur,tree,.0085+.002*(k==rows),.15); G.append(cur)
    G=np.array(G); r0=6
    for it in range(3):
        for i in range(r0+1,len(G)):
            w=.85*smooth(r0,r0+rows*.7,i); 
            for j in range(n):
                q_,n_r,_,ds=tree.find_nearest(Vector(G[i,j]),.12)
                if q_ is not None: G[i,j]=G[i,j]*(1-w)+w*np.array(q_+n_r*(.0088+.001*(i==len(G)-1)))
        for _q in range(3): G[r0+3:,1:-1]=.5*G[r0+3:,1:-1]+.25*(G[r0+3:,2:]+G[r0+3:,:-2])
        S=G.copy(); S[r0:-1,1:-1]=.4*G[r0:-1,1:-1]+.15*(G[r0-1:-2,1:-1]+G[r0+1:,1:-1]+G[r0:-1,2:]+G[r0:-1,:-2]); S[-1,1:-1]=.5*G[-1,1:-1]+.25*(G[-1,2:]+G[-1,:-2]); G=S
        sh_=G[r0:].shape; G[r0:]=push_out(G[r0:].reshape(-1,3),tree,.0085,.15).reshape(sh_)
    # points at the front
    k=G.shape[0]; F2=[[i*n+j,i*n+j+1,(i+1)*n+j+1,(i+1)*n+j] for i in range(k-1) for j in range(n-1)]
    return G.reshape(-1,3),F2,np.tile(wb,(k,1))
# ------------------------------------------------ shoes (rest space, rigid to foot bone)
class Shoe:
    def __init__(s,h,heel=.02,t=.008,top=.12,topline=None,ease=.004,heelw=.85,heellen=.27,point=0.,grow=1.):
        s.h=h; s.heel=heel; s.t=t; s.parts={}; s.top=top
        idx=h.verts('helper-tights'); m={a:i for i,a in enumerate(idx)}; VV=h.V[idx]; FF=[[m[v] for v in h.F[f]] for f in h.G['helper-tights']]
        for sd,sg in(('.R',1),('.L',-1)):
            F=[f for f in FF if VV[f][:,2].mean()<top+.02 and VV[f][:,0].mean()*sg>0 and VV[f][:,2].max()<.6]
            u,F=sub_faces(VV,F); V=VV[u]; V,F,_=subdivide(V,F,np.zeros((len(V),1))); N=normals(V,F)
            if (N*(V-V.mean(0))).sum()<0: F=[f[::-1] for f in F]; N=-N
            A=neigh(len(V),F); lo=V[V[:,2]<.03]; ax=h.tail['foot'+sd]-h.head['foot'+sd]; f=n_([ax[0],ax[1],0]); r=np.array([f[1],-f[0],0]); o=h.head['foot'+sd]*[1,1,0]
            uu=(V-o)@f; umin=((lo-o)@f).min(); L=((lo-o)@f).max()-umin; s.info=(o,f,r,umin,L)
            P=V+N*ease
            for _ in range(8): P=.5*P+.5*(A@P); P+=N*np.maximum(0,ease*.6-((P-V)*N).sum(1))[:,None]
            k=((P-o)@f-umin)/L; P=P+np.outer(smooth(.72,1.05,k)*point,f)
            lat=(P-o)@r; cl=np.interp(k,np.linspace(0,1,12),[np.median(lat[abs(k-q)<.08]) if (abs(k-q)<.08).any() else 0 for q in np.linspace(0,1,12)])
            if point: P-=np.outer((lat-cl)*smooth(.75,1.1,k)*.45,r)
            P[:,2]=np.maximum(P[:,2],.0)
            keep=[q for q in F if P[q][:,2].mean()<(topline(k[q].mean()) if topline else top)]
            low=P[P[:,2]<.03]; H=ConvexHull(low[:,:2]); hp=low[H.vertices][:,:2]; c=hp.mean(0)
            th=np.linspace(0,2*np.pi,49)[:-1]; rr=hull_r(np.c_[hp,hp[:,0]*0],c,th)+.0035
            for _ in range(2): rr=.5*rr+.25*(np.roll(rr,1)+np.roll(rr,-1))
            O=c+np.stack([np.cos(th),np.sin(th)],1)*rr[:,None]; O=np.c_[O,np.zeros(48)]
            ku=((O-o)@f-umin)/L; zl=s.lift(ku); SV=[];SF=[]
            for z,ins in((t+.004,.002),(t+.003,0),(.0015,0),(0,.002)): q=O.copy(); q[:,:2]=c+(q[:,:2]-c)*(1-ins/.05); q[:,2]=zl+z; SV.append(q)
            for a in range(3): SF+=[[a*48+i,a*48+(i+1)%48,(a+1)*48+(i+1)%48,(a+1)*48+i][::-1] for i in range(48)]
            SF.append(list(range(144,192))[::-1]); SV=np.concatenate(SV)
            if heel>.004:
                hs=O[ku<heellen]; ha=np.argsort(np.arctan2(*(hs-hs.mean(0))[:,:2].T[::-1])); hs=hs[ha]; hc=hs.mean(0); hc=hc-f*.004; nn=len(hs); b=len(SV); zt=s.lift(((hs-o)@f-umin)/L)+.003
                for e in range(4): q=hs.copy(); w=1-(1-heelw)*e/3; q[:,:2]=hc[:2]+(q[:,:2]-hc[:2])*w; q[:,2]=zt*(1-e/3); SV=np.concatenate([SV,q])
                for e in range(3): SF+=[[b+e*nn+i,b+e*nn+(i+1)%nn,b+(e+1)*nn+(i+1)%nn,b+(e+1)*nn+i][::-1] for i in range(nn)]
                SF.append([b+3*nn+i for i in range(nn)][::-1])
            SV[:,2]-=s.up((o,f,umin,L)); P=s.deform(P,sd,(o,f,umin,L)); u2,keep=sub_faces(P,keep)
            s.parts[sd]=((P[u2],keep),(SV,SF)); s.__dict__['i'+sd]=(o,f,umin,L)
    def lift(s,k): return s.heel*(1-smooth(.12,.68,k))
    def deform(s,P,sd,i=None):
        o,f,umin,L=i or s.__dict__['i'+sd]; P=P.copy(); P[:,2]+=s.lift(((P-o)@f-umin)/L)+s.t; P[:,2]-=s.up((o,f,umin,L)); return P
    def up(s,i): o,f,umin,L=i; return float(s.lift(np.array([-umin/L]))[0])+s.t
    def ankle(s,sd): return s.h.head['foot'+sd][2]+s.up(s.__dict__['i'+sd])
    def W(s,n,sd): W=np.zeros((n,len(s.h.order))); W[:,s.h.bi['foot'+sd]]=1; return W
