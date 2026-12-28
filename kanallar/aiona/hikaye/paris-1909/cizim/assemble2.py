from yollar import *; import sys, bisect
import interp, assemble as A; from assemble import *; from photos import duo,view,ss,Snow
subs=json.load(open(SES+'/subs.json')); TL=json.load(open(SES+'/timeline.json')); MO=json.load(open(BOLUM+'/cizim/morse.json'))
S={q['shot']:q['start'] for q in TL}; END=TL[-1]['end']; CUT=[round(q['start']*24) for q in TL]+[round(END*24)]; N=CUT[-1]
K1,K2=KIT+'/kapi/',UC+'/k/'; _s={}
class Soft(Shot):
    """for thin iron lattice and open sky: nearest key, gently re-projected by its own depth, short dissolve half way"""
    def fld(s,k):
        P=s.pos(k).copy(); c=np.linalg.inv(s.cam[k]); bad=(np.abs(P).sum(-1)<1e-6); yy,xx=np.mgrid[0:H,0:W].astype(np.float32); f=s.lens*H; d=np.stack([(xx+.5-W/2)/f,-(yy+.5-H/2)/f,-np.ones_like(xx)],-1)@c[:3,:3].T.astype(np.float32); P[bad]=(c[:3,3]+d*4000)[bad].astype(np.float32); z=np.linalg.norm(P-c[:3,3],axis=-1).astype(np.float32); return P,z,xx,yy
    def frame(s,f,pos=False):
        f=float(np.clip(f,0,s.F)); ks=s.keys; i=min(max(0,bisect.bisect_right(ks,f)-1),len(ks)-2); a,b=ks[i],ks[i+1]
        if f<=a: return s.img(a)
        if f>=b: return s.img(b)
        t=(f-a)/(b-a); hw_=1.6/(b-a); w=float(np.clip((t-.5)/(2*hw_)+.5,0,1)); out=0
        for k,wk in ((a,1-w),(b,w)):
            if wk<=0: continue
            if k not in s.fc: 
                if len(s.fc)>2: s.fc.pop(next(iter(s.fc)))
                s.fc[k]=s.fld(k)
            P,z,xx,yy=s.fc[k]; M=s.cam[int(round(f))]; q=s.proj(P,M,W,H).astype(np.float32)-np.stack([xx,yy],-1)
            near=z<14
            if near.any():      # grow the figure's motion a little past its outline
                m=near.astype(np.float32); n9=np.ones((13,13)); g=cv2.boxFilter(m,-1,(13,13)); qn=np.stack([cv2.boxFilter(q[...,c]*m,-1,(13,13)) for c in (0,1)],-1)/np.maximum(g,1e-4)[...,None]; q=np.where((~near&(cv2.dilate(m,n9)>0))[...,None],qn,q)
            q1=cv2.remap(q,xx-q[...,0],yy-q[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); out=out+wk*cv2.remap(s.img(k),xx-q1[...,0],yy-q1[...,1],cv2.INTER_LANCZOS4,borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
        return np.clip(out,0,255).astype(np.uint8)
def S3(n,f):
    interp.K=K1 if n=='4' else K2
    if n not in _s: _s.clear(); _s[n]=(Soft if n in('1','3','6','10') else Shot)(n); _s[n].fc={}
    return _s[n].frame(f)
def proj(n,f,p):
    s=_s[n]; q=s.proj(np.array([p],np.float32),s.cam[int(np.clip(round(f),0,s.F))],W,H)[0]; return q
_c={}
def C(k,f):
    if k not in _c: _c[k]=f()
    return _c[k]
sn=lambda im,t,a=.75,n=420: C(('sn',n),lambda:Snow(n)).draw(im,t,a)
rng=np.random.default_rng(5)
def archive():
    a=cv2.imread(BOLUM+'/foto/19300u.jpg',0); k=a.shape[0]/900.; cr=lambda v:int(v*k); a=a[cr(70):cr(850),cr(44):cr(606)]; h=3000; k2=h/a.shape[0]; a=cv2.resize(a,None,fx=k2,fy=k2,interpolation=cv2.INTER_AREA); u=k*k2; q=lambda x,y:((x-44)*u,(y-70)*u)
    m=np.zeros_like(a); cv2.circle(m,tuple(int(v) for v in q(556,265)),int(12*u),255,-1); cv2.rectangle(m,tuple(int(v) for v in q(44,60)),tuple(int(v) for v in q(180,88)),255,-1); s=.25; sm=cv2.resize(a,None,fx=s,fy=s,interpolation=cv2.INTER_AREA); fx=cv2.inpaint(sm,cv2.resize(m,(sm.shape[1],sm.shape[0])),5,cv2.INPAINT_TELEA); m3=cv2.GaussianBlur(m,(0,0),6)/255.; a=(a*(1-m3)+cv2.resize(fx,(a.shape[1],a.shape[0]))*m3).astype(np.uint8)
    P=[(321,92),(300,140),(302,170),(294,330),(280,490),(262,590),(232,614),(224,655),(186,738),(494,738),(446,655),(438,614),(412,590),(388,490),(360,330),(345,170),(347,140),(326,92)]
    M=np.zeros_like(a); cv2.fillPoly(M,[np.int32([q(*p) for p in P])],255); M=cv2.dilate(M,np.ones((25,25)))
    ms=(cv2.resize(M,(sm.shape[1],sm.shape[0]))>0); b=sm.astype(np.float32); w=b.shape[1]; hor=int(q(0,690)[1]*s); blur=cv2.GaussianBlur(b,(0,0),3)
    for y in range(b.shape[0]):
        x=np.where(ms[y])[0]
        if len(x)==0: continue
        l,r=max(0,x[0]-3),min(w-1,x[-1]+3)
        if y<hor: b[y,l:r+1]=np.interp(np.arange(l,r+1),[l,r],[blur[y,max(0,l-6)],blur[y,min(w-1,r+6)]])
    low=(ms&(np.arange(b.shape[0])[:,None]>=hor)).astype(np.uint8)*255; b=cv2.inpaint(np.clip(b,0,255).astype(np.uint8),low,9,cv2.INPAINT_TELEA).astype(np.float32); b2=cv2.GaussianBlur(b,(0,0),5); b=np.where(ms,b2,b); b=cv2.resize(b,(a.shape[1],h),interpolation=cv2.INTER_CUBIC); b+=cv2.GaussianBlur(rng.normal(0,1,b.shape).astype(np.float32),(0,0),1.6)*8*(M>0)
    e=cv2.GaussianBlur(M,(0,0),8)/255.; b=np.clip(a*(1-e)+b*e,0,255).astype(np.uint8)
    nz=cv2.resize(rng.uniform(0,1,(h//11,a.shape[1]//11)).astype(np.float32),(a.shape[1],h),interpolation=cv2.INTER_CUBIC); top,bot=q(0,85)[1],q(0,745)[1]; yy=(np.arange(h)[:,None]-top)/(bot-top); pa=lambda z,k: cv2.copyMakeBorder(z,640,0,0,0,k); a_=duo(b,gamma=.95); T0=pa(a_,cv2.BORDER_REFLECT); A0=T0.copy(); A0[640:]=duo(a,gamma=.95); return A0,T0,pa(M,cv2.BORDER_CONSTANT),pa((yy+.34*(nz-.5)).astype(np.float32),cv2.BORDER_REPLICATE),pa((np.clip(cv2.Laplacian(cv2.GaussianBlur(a,(0,0),2),cv2.CV_32F,ksize=5)/90,0,1)*(M>0)).astype(np.float32),cv2.BORDER_CONSTANT)
def vanish(u,t,z,back=False):
    """u 0..1: the tower leaves the photograph from the top down (or is drawn again from the ground up)"""
    a,b,M,g,ed=C('arch',archive); th=-.2+1.45*u; k=np.clip((g-th)/.02,0,1)[...,None]; im=a*k+b*(1-k) 
    r=np.exp(-((g-th)/.035)**2)*(M>0); gl=r*(.10+1.0*ed); L=cv2.GaussianBlur(cv2.resize(gl.astype(np.float32),None,fx=.25,fy=.25,interpolation=cv2.INTER_AREA),(0,0),5); L=cv2.resize(L,(a.shape[1],a.shape[0]))
    im=im+gl[...,None]*np.array([110,175,225])*.75+L[...,None]*np.array([45,95,150])*1.0
    if back: lit=np.clip((g-th)/.02,0,1)*ed; im=im+(lit*(.35+.10*np.sin(t*3)))[...,None]*np.array([70,150,220])
    return view(np.clip(im,0,255).astype(np.uint8),.505,.452,z)
def expo(t):
    a=C('ex',lambda:cv2.imread(BOLUM+'/foto/05218u.jpg')[110:2500,120:3380]); v=view(a,.47+.008*t,.515,.97-.05*t).astype(np.float32); return np.clip(v*np.array([.74,.90,1.0])*.94,0,255).astype(np.uint8)
def guard(t):
    a=C('gd',lambda:duo(cv2.cvtColor(cv2.imread(BOLUM+'/foto/17412u.jpg',0)[390:4000,440:3300],cv2.COLOR_GRAY2BGR),gamma=1.05)); return view(a,.372+.012*t,.50,.98-.045*t)
_d=duo
def duo(a,**k): return _d(a if a.ndim==3 else cv2.cvtColor(a,cv2.COLOR_GRAY2BGR),**k)
def glow(im,x,y,r,col,s):
    h=8; yy,xx=np.mgrid[0:H:h,0:W:h].astype(np.float32); d=((xx-x)**2+(yy-y)**2)/(r*r); g=(np.exp(-d*6)*.9+.25/(1+d*9)*np.exp(-d*.7)); return np.clip(im+cv2.resize(g,(W,H))[...,None]*np.array(col)*s,0,255)
E_=[0,1.4,.9,1]
def key_now(T): 
    v=0
    for a,b in MO: 
        if a-.01<=T<b+.05: v=max(v,min(1,(T-a+.02)/.02)*min(1,max(0,(b+.05-T)/.05)))
    return v
def picture(n):
    T=n/24; i=max(k for k in range(11) if CUT[k]<=n)+1; f=n-CUT[i-1]; p=i in(2,5,6,7,8,9); g=1.
    if i==1: im=sn(S3('1',f),T,.6)
    elif i==2: im=expo(f/24) if n<123 else vanish(float(ss((T-5.45)/1.55)),T,.862-.010*(T-5))
    elif i==3: im=sn(S3('3',f),T,.75)
    elif i==4: im=S3('4',f)
    elif i==5: im=S3('5',f)
    elif i==6:
        im=S3('6',f).astype(np.float32); L=(CUT[6]-CUT[5])/24; tt=f/24; 
        for j,(x,y) in enumerate(((-.55,-.55),(.55,-.55),(0,.66))):
            u=(tt-.35-.12*j)/(L*.82)
            if 0<u<1.05: z=np.interp(u,[0,.35,1.05],[38,70,274]); q=proj('6',f,(x,y,z)); im=glow(im,q[0],q[1],float(np.interp(u,[0,1],[230,70])),(120,200,255),255*(.75+.25*np.sin(T*61+j))*min(1,(1.05-u)*8))
        im=im.astype(np.uint8)
    elif i==7:
        im=S3('7',f); k=key_now(T); q=proj('7',f,(-.95,2.42,1.62)); r_=np.random.default_rng(n).uniform(.8,1.1); g=1-.10*float(ss((T-S[7]-.1)/.4))*(T<MO[-1][1])+.03*k
        if k>0:
            im=glow(im.astype(np.float32),q[0],q[1],120,(1.0,.80,.52),165*k*r_)
            c=im.copy(); rr=np.random.default_rng(n*3); x0,x1=q[0]-22,q[0]+22; pts=[(x0+(x1-x0)*w_,q[1]+rr.normal(0,4)*(0<w_<1)) for w_ in np.linspace(0,1,7)]; cv2.polylines(c,[np.int32(np.array(pts)*8)],False,(255,250,240),5,cv2.LINE_AA,3); im=c
        im=np.clip(im,0,255).astype(np.uint8)
    elif i==8: im=guard(f/24) if n<int((36.05)*24) else vanish(1-float(ss((T-36.2)/1.7)),T,.855-.010*(T-36),True)
    elif i==9: im=S3('9',f)
    elif i==10: im=sn(S3('10',f),T,.75)
    else: im=S3('11',f)
    out=look(im,bool(p),grain=4.5,seed=n,gain=g)
    for c,col,b,a in ((CUT[1],(150,200,235),3,6),(CUT[4],(150,215,255),7,13),(CUT[9],(240,225,190),5,11)):
        k=n-c; w=0
        if -b<=k<0: w=((k+b)/b)**2
        elif 0<=k<a: w=(1-k/a)**2
        if w>0: out=(out*(1-w)+np.array(col)*w).astype(np.uint8)
    return out
def titles(out,n):
    T=n/24; ov=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(ov); hit=[False]
    for s in subs:
        if s['start']<=T<s['end']:
            al=int(255*min(1,(T-s['start'])/.12+.15)); f=fI(62)
            while f.getlength(s['en'])>W-150: f=fI(f.size-2)
            f2=fI(44,'SemiBold')
            while f2.getlength(s['tr'])>W-150: f2=fI(f2.size-2)
            ctext(d,1300,s['en'],f,(255,255,255),al=al); ctext(d,1388,s['tr'],f2,(255,214,150),al=al); hit[0]=True
    def tag(a,b,big,small,y=210):
        k=fade(T,a,b)
        if k>0: hit[0]=True; al=int(255*k); f=fit(big,AN,W-300,250); bb=f.getbbox(big); ctext(d,y-bb[1],big,f,CR,al=al); small and ctext(d,y+bb[3]-bb[1]+34,small,fA(46),BR,sp=7,al=al)
    tag(.35,2.95,'PARIS','THE EIFFEL TOWER',150); tag(3.3,4.98,'1889','BUILT TO STAND 20 YEARS'); tag(5.25,7.1,'1909','THE PERMIT RUNS OUT',150); tag(15.5,18.4,'1909',"NEW YEAR'S EVE"); tag(36.3,39.1,'1910','70 MORE YEARS',150); tag(S[10]+.15,S[10]+2.4,'TODAY','')
    # the message, sign by sign, then letter by letter
    if S[7]+.6<T<S[8]-.02:
        hit[0]=True; al=int(255*min(1,(S[8]-.02-T)/.2)); cs=['.-','..','---','-.','.-']; j=0; x0=W/2-2*180
        for c,(cd,ch) in enumerate(zip(cs,'AIONA')):
            w=sum(20 if e=='.' else 48 for e in cd)+14*(len(cd)-1); x=x0+c*180-w/2
            for e in cd:
                if T>=MO[j][0]: d.rounded_rectangle((x,150,x+(20 if e=='.' else 48),170),10,fill=(*CR,al))
                x+=(20 if e=='.' else 48)+14; j+=1
            k=np.clip((T-(32.35+.13*c))/.15,0,1)
            if k>0: f=fA(190); ww=f.getlength(ch); d.text((x0+c*180-ww/2,375),ch,font=f,fill=(*BR,int(al*k)))
    for a,b,t in ((3.2,5.05,'Photochrom: 1890s, Library of Congress'),(5.15,7.15,'Photo: 1909-1919, Library of Congress'),(34.1,36.0,'Photo: about 1914, Library of Congress'),(36.1,39.25,'Photo: 1909-1919, Library of Congress')):
        k=fade(T,a,b,.1,.1)
        if k: hit[0]=True; ctext(d,1560,t,fI(28,'Medium'),(235,225,205),al=int(200*k))
    k=fade(T,END-3.0,99,.35)
    if k:
        hit[0]=True; al=int(255*k); a=fit('WHERE SHOULD',AN,W-300,150)
        for q,t in enumerate(('WHERE SHOULD','THE KEY','OPEN NEXT?')): ctext(d,120+a.size*1.12*q,t,a,CR,al=al)
        ctext(d,1330,'Write a place in the comments',fI(56),(255,255,255),al=al); ctext(d,1412,'Sıradaki yeri yorumlara yaz',fI(42,'SemiBold'),BR,al=al)
    if not hit[0]: return out
    o=np.array(ov); a=o[...,3]; sm=cv2.resize(a,(W//4,H//4),interpolation=cv2.INTER_AREA); s=cv2.GaussianBlur(sm,(0,0),7); s=np.clip(s.astype(np.float32)*2.3,0,225); s=cv2.resize(s,(W,H))[...,None]/255.
    x=out.astype(np.float32)*(1-s*.80); al=a[...,None]/255.; return (x*(1-al)+o[...,2::-1]*al).astype(np.uint8)
