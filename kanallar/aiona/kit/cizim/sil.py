"""Paper-cut silhouettes that really move: posed MakeHuman bodies + procedural 1909 clothes, drawn every frame with a warm rim light."""
from yollar import *
import cv2, math, numpy as np
from build import human, settle, Pose, rot, smooth, X, Y, Z
def n_(v): v=np.asarray(v,float); return v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-9)
def tri(F): return np.array([t for f in F for t in ((f[0],f[1],f[2]),)+(((f[0],f[2],f[3]),) if len(f)==4 else ())])
def rings(C,A,B,U,W,close=True):
    """tube from ring centres C, radii A (along U) and B (along W)"""
    n=40; a=np.linspace(0,2*np.pi,n,endpoint=False); V=np.concatenate([c+np.cos(a)[:,None]*u*ra+np.sin(a)[:,None]*w*rb for c,ra,rb,u,w in zip(C,A,B,U,W)]); F=[]
    for i in range(len(C)-1):
        for k in range(n): F.append((i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k))
    if close: V=np.vstack([V,C[0],C[-1]]); m=len(V); F+=[(k,(k+1)%n,m-2) for k in range(n)]+[((len(C)-1)*n+(k+1)%n,(len(C)-1)*n+k,m-1) for k in range(n)]
    return V,tri(F)
class Actor:
    def __init__(s,kind):
        s.woman=kind=='LUCIE'; s.h=h=human('RUTH_YOUNG' if s.woman else 'DANNY'); s.s=h.s; b=h.G['body']; s.F=tri([h.F[f] for f in b]); u=np.unique(s.F); r=np.full(len(h.V),-1); r[u]=np.arange(len(u)); s.F=r[s.F]; s.V=h.V[u].copy(); s.W=h.W[u]
        N=np.zeros_like(s.V); fn=np.cross(s.V[s.F[:,1]]-s.V[s.F[:,0]],s.V[s.F[:,2]]-s.V[s.F[:,0]])
        for k in range(3): np.add.at(N,s.F[:,k],fn)
        N=n_(N); g=lambda *n: sum(s.W[:,h.bi[b]] for b in h.bi if any(b.startswith(q) for q in n)); arm=g('shoulder','upperarm','lowerarm'); tor=g('spine','clavicle','root'); leg=g('upperleg','lowerleg'); foot=g('foot')
        s.V+=N*((.017 if s.woman else .021)*arm+(.012 if s.woman else .024)*tor+(.004 if s.woman else .020)*leg+.010*foot)[:,None]
        if s.woman:   # corseted waist
            q=np.exp(-((s.V[:,2]-1.045*s.s)/.075)**2)*tor; s.V[:,0]*=1-.13*q
        # jacket: outline of the torso, simplified and eased, carried by the spine
        rest=h.V[u]; sel=(tor+.0>.5); zz=np.linspace((.86 if s.woman else .84)*s.s,(1.405 if s.woman else 1.42)*s.s,26); T=rest[sel]; ea=.016 if s.woman else .038; C=[];A=[];B=[]
        for z in zz:
            q=T[abs(T[:,2]-z)<.016]; q=q if len(q)>6 else q0; q0=q; lo,hi=q.min(0),q.max(0); C.append([(lo[0]+hi[0])/2,(lo[1]+hi[1])/2,z]); A.append((hi[0]-lo[0])/2+ea); B.append((hi[1]-lo[1])/2+ea)
        k=np.array([.25,.5,.25]); f=lambda v: np.convolve(np.pad(v,3,'edge'),np.ones(7)/7,'valid'); A,B=f(np.array(A)),f(np.array(B)); C=np.array(C); C[:,1]=f(C[:,1]); C[:,0]=0
        nk=(1.355 if s.woman else 1.37)*s.s; top=np.clip((zz-nk)/(.05*s.s),0,1); A=A*(1-top)+(.062 if s.woman else .076)*top; B=B*(1-top)+(.066 if s.woman else .080)*top
        if s.woman: A*=1-.10*np.exp(-((zz-1.06*s.s)/.05)**2); 
        s.wi=int(np.argmin(abs(zz-(1.03 if s.woman else 1.00)*s.s))); s.wa,s.wb=A[s.wi]+.006,B[s.wi]+.006; s.JV,s.JF=rings(C,A,B,[np.array(X,float)]*26,[np.array(Y,float)]*26); sp=['spine05','spine04','spine03','spine02','spine01','neck01']; hz_=[h.head[b][2] for b in sp]; s.JW=np.zeros((len(s.JV),len(h.order)))
        for i,z in enumerate(s.JV[:,2]):
            j=int(np.clip(np.searchsorted(hz_,z)-1,0,4)); fr=float(np.clip((z-hz_[j])/(hz_[j+1]-hz_[j]),0,1)); s.JW[i,h.bi[sp[j]]]=1-fr; s.JW[i,h.bi[sp[j+1]]]=fr
        s.foot={sd:np.where(s.W[:,h.bi['foot'+sd]]>.5)[0] for sd in('.L','.R')}; s.p=None
    def jacket(s): return s.p.apply(s.JV,s.JW),s.JF
    def boots(s,B):
        from scipy.spatial import ConvexHull
        out=[]
        for sd in('.L','.R'): q=B[s.foot[sd]]; c=q.mean(0); q=c+(q-c)*1.07; hl=ConvexHull(q); out.append((q,hl.simplices))
        return out
    def pose(s): p=Pose(s.h); s.p=p; return p
    def body(s): return s.p.apply(s.V,s.W),s.F
    def ax(s,b): return s.p.R[b]
    def skirt(s,t,z_h=.045,sway=(0,0,0),r1=.33):
        """long walking skirt (woman) or the tails of a greatcoat (man)"""
        p=s.p; w=p.apply(s.JV,s.JW)[s.wi*40:(s.wi+1)*40].mean(0); R=p.R['root']; fl=min(p.P['foot.L'][2],p.P['foot.R'][2])-.069; hem=np.array([(p.P['foot.L'][0]+p.P['foot.R'][0])/2,(p.P['foot.L'][1]+p.P['foot.R'][1])/2,fl+z_h])*np.array([.75,.75,1])+np.array([w[0],w[1],0])*.25; hem=hem+np.array(sway)
        k=np.linspace(0,1,22); hip=np.interp(k,[0,.18,.6,1],[0,.030,.075,.165] if s.woman else [0,.018,.045,.085]); pa,pb=s.wa+hip,np.interp(k,[0,.18,1],[s.wb,s.wb+.050,s.wa+hip[-1]*.96]) if s.woman else s.wb+hip; C=[w+(hem-w)*q+np.array(sway)*(q*q-q) for q in k]; spread=np.linalg.norm((p.P['foot.L']-p.P['foot.R'])[:2]); u=n_(np.array([*(p.P['foot.R']-p.P['foot.L'])[:2],0])) if spread>.18 else R@np.array([1,0,0]); u=n_(u*np.array([1,1,0])); v=np.array([-u[1],u[0],0]); 
        U=[u]*22; Wv=[v]*22; V,F=rings(C,pa+k**1.5*max(0,spread*.5-.06),pb,U,Wv); n=40; a=np.linspace(0,2*np.pi,n,endpoint=False)
        for i,q in enumerate(k): V[i*n:(i+1)*n]+=((V[i*n:(i+1)*n]-C[i])*(.075*q*np.sin(9*a+1.3*np.sin(t*1.7)+q*1.2))[:,None]); V[i*n:(i+1)*n,2]+=.018*q*np.sin(3*a+t*2.1)
        return V,F
    def onhead(s,V): b='head'; return (V-s.h.head[b])@s.p.R[b].T+s.p.P[b]
    def top(s): v=s.h.V[s.h.body]; return np.array([0,s.h.head['head'][1]-.0,v[:,2].max()])
    def hat(s):
        T=s.top(); e=np.eye(3); out=[]
        if s.woman:
            hd=.082; c=T+[0,.005,-.055]; ti=rot(X,9)@rot(Y,-6)
            def P(z,rx,ry): return c+ti@np.array([0,0,z]),rx,ry
            q=[P(-.020,.205,.215),P(-.012,.212,.222),P(-.004,.205,.215),P(.004,.10,.11),P(.055,.098,.106),P(.085,.080,.088),P(.094,.03,.03)]; V,F=rings([x[0] for x in q],[x[1] for x in q],[x[2] for x in q],[ti@e[0]]*7,[ti@e[1]]*7)
            a=np.arctan2(V[:120,1]-c[1],V[:120,0]-c[0]); V[:120,2]+=.020*np.sin(a*2+.8); out.append((s.onhead(V),F))
            # plume + knot of hair
            k=np.linspace(0,1,14); C=[c+ti@np.array([-.09-.05*math.sin(q*2.2),.02-.24*q,.045+.10*math.sin(q*2.6)]) for q in k]; r=.034*np.sin(np.pi*np.clip(k*.93+.06,0,1))**.7; V,F=rings(C,r,r*.55,[e[0]]*14,[e[2]]*14); out.append((s.onhead(V),F))
            hh=s.h.V[s.h.body]; hz=s.h.head['head'][2]; back=hh[(hh[:,2]>hz+.05)][:,1].min(); front=hh[(hh[:,2]>hz+.05)][:,1].max(); mid=(back+front)/2
            for cc,rr in (((0,back-.005,hz+.085),(.062,.050,.058)),((0,mid-.030,hz+.125),(.092,.094,.078))):
                z=np.linspace(-.98,.98,12); V,F=rings([np.array(cc)+[0,0,rr[2]*q] for q in z],[rr[0]*math.sqrt(1-q*q) for q in z],[rr[1]*math.sqrt(1-q*q) for q in z],[e[0]]*12,[e[1]]*12); out.append((s.onhead(V),F))
        else:
            hh=s.h.V[s.h.body]; hz=s.h.head['head'][2]; q=hh[hh[:,2]>hz+.07]; my=(q[:,1].min()+q[:,1].max())/2; ry=(q[:,1].max()-q[:,1].min())/2+.012; rx=q[:,0].max()+.010; z0=hz+.115; C=[np.array([0,my+d,z0+z]) for z,d in ((0,0),(.03,0),(.085,.012),(.088,.012))]; V,F=rings(C,[rx,rx,rx*.93,rx*.90],[ry,ry,ry*.93,ry*.90],[e[0]]*4,[e[1]]*4); out.append((s.onhead(V),F))
            V,F=rings([np.array([0,my+ry*.55,z0+.004]),np.array([0,my+ry*.72,z0-.012])],[rx*.82,rx*.80],[ry*.62,ry*.72],[e[0]]*2,[e[1]]*2); out.append((s.onhead(V),F))
            z=np.linspace(-.98,.98,10); rr=(rx-.012,ry-.006,.075); V,F=rings([np.array([0,my-.006,hz+.10+rr[2]*q]) for q in z],[rr[0]*math.sqrt(1-q*q) for q in z],[rr[1]*math.sqrt(1-q*q) for q in z],[e[0]]*10,[e[1]]*10); out.append((s.onhead(V),F))
        return out
    def phones(s):
        e=np.eye(3); hh=s.h.V[s.h.body]; hz=s.h.head['head'][2]; q=hh[hh[:,2]>hz+.07]; my=(q[:,1].min()+q[:,1].max())/2; rx=q[:,0].max()+.012; zt=q[:,2].max()+.012; zc=hz+.085; out=[]
        k=np.linspace(0,np.pi,24); C=[np.array([rx*math.cos(a),my,zc+(zt-zc)*math.sin(a)]) for a in k]; V,F=rings(C,[.006]*24,[.016]*24,[n_(np.array([math.cos(a),0,math.sin(a)])) for a in k],[e[1]]*24); out.append((s.onhead(V),F))
        for g in(-1,1): V,F=rings([np.array([g*(rx-.012),my,zc]),np.array([g*(rx+.022),my,zc])],[.036]*2,[.036]*2,[e[1]]*2,[e[2]]*2); out.append((s.onhead(V),F))
        return out
    def mesh(s,t=0,sway=(0,0,0),hat=True,phones=False,skirt=True):
        b=s.body(); L=[b,s.jacket()]+s.boots(b[0])+([s.skirt(t,sway=sway) if s.woman else s.skirt(t,z_h=.46,sway=sway)] if skirt else [])+(s.hat() if hat else [])+(s.phones() if phones else []); V=[];F=[];n=0
        for v,f in L: V.append(v); F.append(f+n); n+=len(v)
        return np.vstack(V),np.vstack(F)
def place(M,pos,yaw): return M[0]@rot(Z,yaw).T+np.array(pos,float),M[1]
class Cam:
    def __init__(s,eye,tgt,lens,W,H): f=n_(np.array(tgt,float)-eye); r=n_(np.cross(f,[0,0,1])); s.R=np.stack([r,np.cross(r,f),-f]); s.e=np.array(eye,float); s.f=lens/36*H; s.W,s.H=W,H
    def __call__(s,P): q=(P-s.e)@s.R.T; z=np.maximum(-q[:,2],.05); return np.stack([s.W/2+s.f*q[:,0]/z,s.H/2-s.f*q[:,1]/z],1),z
def draw(img,meshes,cam,lights,base=(16,13,12),ss=2,fill=.0):
    """lights: [(direction towards light, BGR, power)] ; img float/uint8 BGR"""
    W,H=cam.W,cam.H; T=[];Zs=[];Cs=[]
    for V,F in meshes:
        P,z=cam(V); fn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); N=np.zeros_like(V)
        for k in range(3): np.add.at(N,F[:,k],fn)
        N=n_(N); vd=n_(cam.e-V); 
        fnn=n_(N[F].mean(1)); fv=n_(cam.e-V[F].mean(1)); dt=(fnn*fv).sum(1); fnn=fnn*np.where(dt<0,-1,1)[:,None]; nd=np.abs(dt); c=np.tile(np.array(base,float),(len(F),1))
        for d,col,pw in lights: d=n_(np.array(d,float)); c+=np.clip((fnn*d).sum(1),0,1)[:,None]*((1-nd)**pw)[:,None]*np.array(col,float)
        keep=np.ones(len(F),bool); T.append(P[F][keep]); Zs.append(z[F].mean(1)[keep]); Cs.append(c[keep])
    T=np.concatenate(T); Zs=np.concatenate(Zs); Cs=np.clip(np.concatenate(Cs),0,255); x0,y0=np.maximum(np.floor(T.reshape(-1,2).min(0))-6,0).astype(int); x1,y1=np.minimum(np.ceil(T.reshape(-1,2).max(0))+6,[W,H]).astype(int)
    if x1<=x0 or y1<=y0: return img
    w,h=(x1-x0)*ss,(y1-y0)*ss; L=np.zeros((h,w,3),np.uint8); A=np.zeros((h,w),np.uint8); q=np.round((T-[x0,y0])*ss*8).astype(np.int32)
    for i in np.argsort(-Zs): cv2.fillConvexPoly(L,q[i],Cs[i].tolist(),cv2.LINE_8,3); cv2.fillConvexPoly(A,q[i],255,cv2.LINE_8,3)
    L=cv2.GaussianBlur(L,(0,0),1.6*ss); e=cv2.dilate(A,np.ones((3,3),np.uint8)); L=cv2.resize(L,(x1-x0,y1-y0),interpolation=cv2.INTER_AREA).astype(np.float32); a=(cv2.resize(cv2.GaussianBlur(e,(0,0),.55*ss),(x1-x0,y1-y0),interpolation=cv2.INTER_AREA)/255.)[...,None]; out=img.astype(np.float32); out[y0:y1,x0:x1]=out[y0:y1,x0:x1]*(1-a)+L*a; return out
# ------------------------------------------------------------------ performances
def curl(p,sd,k): p.curl(sd,{2:(8*k,12*k,6*k),3:(10*k,14*k,8*k),4:(12*k,16*k,9*k),5:(14*k,18*k,10*k)},(4,5,5),2)
def lucie_wait(a,t,look=0.,up=0.,heart=0.):
    """hands together, small shifts of weight, then the head goes up to the light"""
    p=a.pose(); az=a.h.head['foot.R'][2]; sw=math.sin(t*.9); p.rel['root']=rot(Z,4*sw)@rot(Y,1.5*sw); p.root[:]=[.012*sw,0,0]; p.rel['spine03']=rot(X,3*up+.8*math.sin(t*1.6)); p.rel['neck01']=rot(Z,look*.4)@rot(X,16*up-3*(1-up)); p.rel['head']=rot(Z,look*.6)@rot(X,15*up-5*(1-up)); p.fk(); L=np.array([-.085,.03,az]); R=np.array([.085,-.02,az]); settle(p,'.R',R,.996); p.leg('.L',L,8); p.leg('.R',R,-10); p.fk()
    c=p.P['spine02']+np.array([0,.24,-.10]); c=c*(1-heart)+(p.P['spine01']+np.array([.02,.165,.03]))*heart
    p.arm('.R',c+[.045,0,.0],(1,-.5,-.6),(-1,.35,.25+.3*heart),(0,-1,-.15)); curl(p,'.R',1.4); p.arm('.L',c+[-.05,.03,-.02],(-1,-.5,-.6),(1,.35,.25+.3*heart),(0,-1,-.1)); curl(p,'.L',1.4); return p
def emile_sit(a,t,tap=0.,lean=0.,seat=.47,desk=.76):
    """at the telegraph: right hand on the key, left hand on the earpiece"""
    p=a.pose(); az=a.h.head['foot.R'][2]; p.root[2]=seat+.09-a.h.head['upperleg01.R'][2]; p.rel['root']=rot(X,-6-5*lean); p.rel['spine03']=rot(X,-8-6*lean+.7*math.sin(t*1.5)); p.rel['spine01']=rot(X,-5); p.rel['neck01']=rot(X,-7); p.rel['head']=rot(X,-6-4*lean+1.2*math.sin(t*.8)); p.fk()
    for sd,g,fy in(('.R',1,.50),('.L',-1,.36)): p.leg(sd,np.array([g*.12,p.P['upperleg01'+sd][1]+fy,az]),-g*8,pole=(0,1,.6))
    p.fk(); S=p.P['upperarm01.R']; p.arm('.R',np.array([.17,S[1]+.43,desk+.085-.012*tap]),(1,-.4,-.7),(-.1,1,-.28-.12*tap),(0,-.2,-1)); curl(p,'.R',1.6)
    p.arm('.L',np.array([-.13,S[1]+.33,desk+.055]),(-1,-.5,-.6),(.75,.7,-.12),(0,0,-1)); curl(p,'.L',.9); return p
def waltz(m,w,t,bpm=60,gap=.235):
    """couple in hold, returns meshes around the origin; three steps to a turn of 120 degrees"""
    ph=t*bpm/60; tw=2*math.pi/3; az=m.h.head['foot.R'][2]; rise=.018*math.sin(2*math.pi*ph/3-.6); out=[]
    H=np.array([.60,.0,1.36+rise])                        # joined hands, on his left / her right, in couple space (he faces +y at y=-gap)
    for who,sg in((m,1),(w,-1)):
        a=who; p=a.pose(); az=a.h.head['foot.R'][2]; R0=rot(Z,0 if sg>0 else 180); toL=lambda q: (np.array(q,float)-np.array([0,-sg*gap,0]))@R0  # world->figure
        lean=2 if sg>0 else 7; p.rel['root']=rot(X,lean*.3); p.rel['spine03']=rot(X,lean*.5+.8*math.sin(t*2)); p.rel['neck01']=rot(X,(-9 if sg>0 else 8)); p.rel['head']=rot(X,(-10 if sg>0 else 10))@rot(Z,sg*0+(-4 if sg>0 else 4)); p.fk(); s1=math.sin(2*math.pi*ph/3); s2=math.sin(2*math.pi*ph/3+2.1)
        fL=np.array([-.09,.10*s1*sg,az+.045*max(0,s2)]); fR=np.array([.09,-.10*s1*sg,az+.045*max(0,-s2)]); settle(p,'.R' if s2>0 else '.L',fR if s2>0 else fL,.985); p.root[2]+=0; p.leg('.L',fL,4,-8*max(0,s2)); p.leg('.R',fR,-4,-8*max(0,-s2)); p.fk()
        # his left hand and her right hand meet at H (his left is at -x)
        h=toL(H*np.array([-1,1,1])); 
        if sg>0:
            p.arm('.L',h+[.03,-.05,-.03],(-.3,-.6,-1),(-.45,.55,.7),(.5,.8,0)); curl(p,'.L',1.5)
            b=toL([.06,gap+.115,1.17+rise]); p.arm('.R',b+[.10,-.05,0],(1,-.1,-.35),(-.95,.3,.12),(0,-1,0)); curl(p,'.R',.6)
        else:
            p.arm('.R',h+[-.03,-.05,-.05],(.3,-.6,-1),(.45,.5,.75),(-.5,.8,0)); curl(p,'.R',1.4)
            b=toL([.20,-gap-.03,1.475+rise]); p.arm('.L',b+[-.045,-.08,.01],(-1,-.2,-.5),(.25,1,.12),(.1,0,-1)); curl(p,'.L',.7)
        ang=-tw*ph; sway=(0,0,0)
        if not sg>0: sway=tuple((np.array([.10,-.03,.03])))
        out.append(place(a.mesh(t,sway=sway),(0,-sg*gap,0),0 if sg>0 else 180))
    return out
