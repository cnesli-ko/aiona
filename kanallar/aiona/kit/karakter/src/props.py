from core import *
def tube(path,r,seg=12,closed=False,cap=True):
    path=np.asarray(path,float); n=len(path); r=np.broadcast_to(r,(n,)); 
    T=np.gradient(path,axis=0) if not closed else np.roll(path,-1,0)-np.roll(path,1,0); T/=np.linalg.norm(T,axis=1,keepdims=True)
    a=n_(np.cross(T[0],(0.1,.2,1) if abs(T[0][2])<.9 else (1,0,0))); V=[]
    for i in range(n):
        a=n_(a-np.dot(a,T[i])*T[i]); b=np.cross(T[i],a); an=np.linspace(0,2*np.pi,seg,endpoint=False); V.append(path[i]+r[i]*(np.outer(np.cos(an),a)+np.outer(np.sin(an),b)))
    V=np.concatenate(V); m=n if closed else n-1; F=[[ (i%n)*seg+j,(i%n)*seg+(j+1)%seg,((i+1)%n)*seg+(j+1)%seg,((i+1)%n)*seg+j] for i in range(m) for j in range(seg)]
    if cap and not closed: F+=[list(range(seg))[::-1],[(n-1)*seg+j for j in range(seg)]]
    return V,F
def lathe(prof,seg=32,ax=2):
    V=[];F=[]
    for k,(r,z) in enumerate(prof):
        an=np.linspace(0,2*np.pi,seg,endpoint=False); V.append(np.stack([r*np.cos(an),r*np.sin(an),np.full(seg,z)],1))
        if k: F+=[[(k-1)*seg+i,(k-1)*seg+(i+1)%seg,k*seg+(i+1)%seg,k*seg+i] for i in range(seg)]
    return np.concatenate(V),F
def jn(parts):
    V=[];F=[];n=0
    for v,f in parts: V.append(v);F+=[[i+n for i in q] for q in f];n+=len(v)
    return np.concatenate(V),F
def box(a,b):
    a,b=np.array(a),np.array(b); V=np.array([[x,y,z] for x in(a[0],b[0]) for y in(a[1],b[1]) for z in(a[2],b[2])]); return V,[[0,1,3,2],[4,6,7,5],[0,4,5,1],[2,3,7,6],[0,2,6,4],[1,5,7,3]]
def key(L=.105):
    """ornate key along +Z: bit at z=0 end, bow at top; plane XZ. metres"""
    s=L/.105; P=[]; an=np.linspace(0,2*np.pi,49)[:-1]
    P.append(lathe([(.0001,0),(.0024,0),(.0030,.0006),(.0030,.003),(.0027,.004),(.0027,.017),(.0036,.018),(.0036,.0195),(.0027,.021),(.0025,.052),(.0033,.053),(.0044,.0545),(.0044,.056),(.0030,.0575),(.0030,.0590),(.0052,.0605),(.0058,.0625),(.0052,.0645),(.0030,.066),(.0036,.068),(.0030,.070),(.0001,.071)]))
    # bit with wards
    for z0,z1,x1 in((.0045,.0075,.0155),(.0075,.0092,.0105),(.0092,.0122,.0155),(.0122,.0138,.0085),(.0138,.0162,.0140)): P.append(box((.0015,-.0013,z0),(x1,.0013,z1)))
    c=.0865; 
    # trefoil bow: three rings + outer pierced frame
    for dx,dz,R in((0,.0085,.0088),(-.0098,-.0040,.0080),(.0098,-.0040,.0080)):
        P.append(tube(np.stack([dx+R*np.cos(an),0*an,c+dz+R*np.sin(an)],1),.0019,12,True)); P.append(tube(np.stack([dx+R*.52*np.cos(an),0*an,c+dz+R*.52*np.sin(an)],1),.0009,8,True))
        for q in range(4): t=q*np.pi/2+np.pi/4; P.append(tube([[dx+R*.5*np.cos(t),0,c+dz+R*.5*np.sin(t)],[dx+R*np.cos(t),0,c+dz+R*np.sin(t)]],.0009,8))
        for q in range(12):  # beading
            t=q*np.pi/6; v,f=sph(.00115); P.append((v+[dx+(R+.0016)*np.cos(t),0,c+dz+(R+.0016)*np.sin(t)],f))
    v,f=sph(.0036); P.append((v*[1,1.1,1]+[0,0,c-.0005],f)); v,f=sph(.003); P.append((v+[0,0,c+.0205],f)); v,f=sph(.0016); P.append((v+[0,0,c+.0245],f))
    P.append(tube([[-.006,0,.0715],[-.003,0,.0725],[0,0,.0705],[.003,0,.0725],[.006,0,.0715]],.0016,10))
    v,f=jn(P); return v*s,f
def sph(r,n=8,m=12):
    return lathe([(max(1e-5,r*math.sin(math.pi*i/n)),-r*math.cos(math.pi*i/n)) for i in range(n+1)],m)
def bag(w=.24,d=.085,hh=.17):
    """small frame handbag, origin at handle top centre; returns body, metal, handle"""
    nx=26; rows=[]; H=-.13
    for k,t in enumerate(np.linspace(0,1,14)):
        an=np.linspace(0,2*np.pi,48,endpoint=False); e=.45; ww=w/2*(1-.16*t**2+.03*math.sin(t*3)); dd=d/2*(1-t**1.6)*.9+.008; ww*= (1 if t>0 else .97)
        c,s_=np.cos(an),np.sin(an); rows.append(np.stack([ww*np.sign(c)*abs(c)**e*(1+.012*np.sin(an*6+t*5)*(1-t)),dd*np.sign(s_)*abs(s_)**.8*(1+.05*np.sin(an*4+t*7)),np.full(48,H-hh+hh*t)],1))
    b0=rows[0].copy(); b0[:,:2]*=.9; b0[:,2]-=.006; rows=[b0]+rows; V=np.concatenate(rows); n=len(rows); F=[[i*48+j,i*48+(j+1)%48,(i+1)*48+(j+1)%48,(i+1)*48+j] for i in range(n-1) for j in range(48)]+[list(range(48))[::-1],[(n-1)*48+j for j in range(48)]]
    W=w/2*.84; fr=tube([[-W,0,H-.02],[-W,0,H],[-W*.9,0,H+.006],[0,0,H+.008],[W*.9,0,H+.006],[W,0,H],[W,0,H-.02]],.005,10); cl=[ (sph(.006)[0]+[x,0,H+.016],sph(.006)[1]) for x in(-.006,.006)]
    t=np.linspace(0,np.pi,20); hd=tube(np.stack([-W*.55*np.cos(t),0*t,H+.004+(-H)*np.sin(t)**.6],1),.0048,10); return (V,F),jn([fr]+cl),hd
def duffel(H=.78,R=.165,seed=4):
    """standing army duffel, slumped top with folded closure, strap; base at z=0"""
    r=np.random.default_rng(seed); seg=72; prof=[(.02,.0),(.80,.0),(.95,.012),(1,.04),(1.02,.12),(1.0,.25),(1.03,.38),(.99,.5),(1.0,.6),(.95,.68),(.84,.735),(.66,.765),(.50,.775)]
    zs=np.linspace(0,1,60); pr=np.array(prof); s=np.r_[0,np.cumsum(np.hypot(np.diff(pr[:,0])*R,np.diff(pr[:,1])))]; q=np.linspace(0,s[-1],64); pr=np.stack([np.interp(q,s,pr[:,0]),np.interp(q,s,pr[:,1])],1)
    an=np.linspace(0,2*np.pi,seg,endpoint=False); V=[]
    for rr,z in pr:
        t=z/.78; f=smooth(.4,1,rr); lump=.05*np.sin(an*2+z*9)+.035*np.sin(an*3-z*14+1)+.022*np.sin(z*46+2*np.sin(an+1))*(.5+.5*np.sin(an*2+.5))
        gath=.06*np.sin(an*13+np.sin(an*3))*smooth(.66,.77,z); rad=R*rr*(1+(lump)*smooth(.0,.06,z)*f+gath)
        lean=.03*t*t; V.append(np.stack([rad*np.cos(an)+lean,rad*np.sin(an)*.96,np.full(seg,z*H/.78)+.012*np.sin(an+.8)*t],1))
    V=np.concatenate(V); n=len(pr); F=[[i*seg+j,i*seg+(j+1)%seg,(i+1)*seg+(j+1)%seg,(i+1)*seg+j] for i in range(n-1) for j in range(seg)]
    # folded mouth: four flaps gathered
    a2=np.linspace(0,2*np.pi,seg,endpoint=False); top=V[-seg:]; c=top.mean(0); R2=[]
    for k,(m,z) in enumerate(((.86,.012),(.62,.022),(.40,.022),(.2,.017),(.02,.014))): R2.append(c+(top-c)*[m,m,1]+np.array([0,0,z])+np.stack([0*a2,0*a2,.007*np.sin(a2*5+k*.6)],1))
    b=len(V)-seg; V=np.concatenate([V]+R2); 
    for i in range(5): F+=[[b+i*seg+j,b+i*seg+(j+1)%seg,b+(i+1)*seg+(j+1)%seg,b+(i+1)*seg+j] for j in range(seg)]
    # straps
    def band(path,w,nr,t=.004):
        path=np.asarray(path); nr=np.asarray(nr); T=np.gradient(path,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); S=np.cross(T,nr); S/=np.linalg.norm(S,axis=1,keepdims=True)
        cs=[(-w,0),(-w,t),(-w*.8,t*1.4),(w*.8,t*1.4),(w,t),(w,0)]; VV=np.concatenate([[p+s_*a_+n__*b_ for a_,b_ in cs] for p,s_,n__ in zip(path,S,nr)]); k=6
        return VV,[[i*k+j,i*k+(j+1)%k,(i+1)*k+(j+1)%k,(i+1)*k+j] for i in range(len(path)-1) for j in range(k)]
    t=np.linspace(0,1,40); h=H/.78
    z=.10+(.70-.10)*t; nrm=np.stack([0*t+.0,-np.ones(40),.0*t],1); off=R*1.03+.055*np.sin(np.pi*t)**.8; sl=np.stack([.02+.03*np.sin(t*np.pi)+.03*t**2,-off*.99,z*h-.02*np.sin(t*np.pi)],1); st=band(sl,.022,nrm)
    a=np.linspace(-.25*np.pi,1.25*np.pi,30); hb=band(np.stack([.03+.075*np.cos(a)*1.0,-.0+.012*np.sin(a*2),.795*h+.045*np.maximum(np.sin(a),-.4)],1),.016,np.stack([np.cos(a),0*a,np.sin(a)],1))
    ring=tube(np.stack([.03+.02*np.cos(a2[::3]),.0*a2[::3]-.02,.80*h+.02*np.sin(a2[::3])],1),.0028,8,True)
    return (V,F),jn([st,hb]),ring
def garrison(sk,tilt=-4,lift=.0,side=4):
    """garrison cap in rest space round the skull: returns shell parts"""
    from hairs import table
    f,g=table(sk); n=72; th=np.linspace(-np.pi,np.pi,n,endpoint=False); C=sk.C
    def base(z,o): 
        r=f(th,np.full(n,max(0,math.asin(min(.99,z/.095))))) *math.cos(math.asin(min(.99,z/.095)))+o; return np.stack([r*np.cos(th),r*np.sin(th),np.full(n,z)],1)
    B=base(.014,.009); yM=np.abs(B[:,1]).max(); xM=np.abs(B[:,0]).max(); H=.088
    y=B[:,1]; peak=lambda y:H+.012*np.abs(y/yM)**2-.014*smooth(.72,1.,np.abs(y/yM))
    def shell(o,h0,h1,rows,top=True,curve=1.):
        G=[]
        for k in range(rows+1):
            t=k/rows; b=B.copy(); s=np.sign(b[:,0]); l=np.hypot(b[:,0],b[:,1]); b[:,:2]*=(1+o/l)[:,None]
            hh=h0+(h1-h0)*t; nar=np.clip(hh,0,1); x=b[:,0]*(1-.90*nar**2.8); yy=b[:,1]*(1+.055*nar-.0*nar); z=.014+hh*(peak(b[:,1])-.014)
            z=z-.012*np.exp(-(b[:,1]/.05)**2)*nar**3
            G.append(np.stack([x,yy,z],1))
        return np.concatenate(G),[[i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j] for i in range(rows) for j in range(n)]
    A=shell(0,-.02,1,12); V,F=A; top=V[-n:]; 
    # crease on top: ridge ring zipped to its mirrored partner, dipping
    dip=top*[.35,1,1]-[0,0,.010]; V=np.concatenate([V,dip]); b=len(V)-2*n; F=F+[[b+j,b+(j+1)%n,b+n+(j+1)%n,b+n+j] for j in range(n)]+[[b+n+j for j in range(n)]]
    c=shell(.0035,-.03,.62,8); cv,cf=c; cv=cv.copy(); ytop=cv[-n:,1]; k=np.repeat(np.arange(9)/8,n); cv[:,2]+=.012*k*np.tanh(cv[:,1]/.02)*.9; cv[:,0]*=1+.012*k
    # folded edge thickness
    e=cv[-n:]; inn=e*[.96,.985,1]+[0,0,-.003]; mid=e*[.985,.995,1]+[0,0,.0018]; m=len(cv); cv=np.concatenate([cv,mid,inn]); cf=cf+[[m-n+i*n+j,m-n+i*n+(j+1)%n,m+i*n+(j+1)%n,m+i*n+j] for i in range(2) for j in range(n)]
    R=rot(X,tilt)@rot(Y,side); T=lambda v:(v@R.T)+C+[0,0,lift]
    pip=tube(cv[m:m+n]+[0,0,.0004],.0011,6,True); return (T(V),F),(T(cv),cf),(T(pip[0]),pip[1])
