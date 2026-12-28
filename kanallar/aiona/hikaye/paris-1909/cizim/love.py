"""picture helpers for the love story: plates + silhouettes + snow + the tower lamp"""
from sil import *; from assemble2 import *
def _pl(n):
    a=cv2.imread(UC+f'/t/pl_{n}.png').astype(np.float32); y0=dict(far=1392,arch=1140).get(n)
    if y0: r=np.clip((np.arange(H)-y0)/60.,0,1)[:,None,None]; a=a*(1+(.55 if n=='far' else .22)*r)      # lamplight on fresh snow
    return a
P=lambda n: C('pl'+n,lambda:_pl(n))
def cams(n): return dict(far=Cam((0,-329.2,1.7),(0,0,112),24,W,H),arch=Cam((0,-100,1.35),(0,0,13.5),27,W,H),room=Cam((1.72,-3.05,1.18),(-1.8,-3.05,1.18),27,W,H))[n]
def ACT(): return C('act',lambda:(Actor('EMILE'),Actor('LUCIE')))
WARM=(95,175,255)
def shadow(im,cam,x,y,r,k=.5):
    a=np.linspace(0,2*np.pi,40); V=np.stack([x+r*1.5*np.cos(a),y+r*np.sin(a),0*a],1); q,_=cam(V); m=np.zeros((H//4,W//4),np.uint8); cv2.fillPoly(m,[np.int32(q/4*8)],255,cv2.LINE_AA,3); m=cv2.resize(cv2.GaussianBlur(m,(0,0),5),(W,H))[...,None]/255.; return im*(1-m*k)
def box(c,s): c,s=np.array(c,float),np.array(s,float)/2; V=np.array([[i,j,k] for k in(-1,1) for j in(-1,1) for i in(-1,1)])*s+c; F=[(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)]; return V,tri(F)
def lamp(im,k,xy,r=190):
    """beacon at the top of the tower, with two soft beams"""
    im=glow(im,xy[0],xy[1],r,(.62,.86,1.0),330*k); b=np.zeros((H//4,W//4),np.uint8)
    for sg in(-1,1): cv2.fillPoly(b,[np.int32([[xy[0]/4,xy[1]/4-1],[xy[0]/4+sg*300,xy[1]/4-64],[xy[0]/4+sg*300,xy[1]/4+14],[xy[0]/4,xy[1]/4+1]])],255)
    fall=np.exp(-np.abs(np.arange(W//4)-xy[0]/4)/85.)[None]; b=cv2.resize(cv2.GaussianBlur(b*fall.astype(np.float32),(0,0),4),(W,H)); return np.clip(im+b[...,None]/255*np.array([90,150,185])*k*.9,0,255)
def moonhaze(im,xy,r,k): return glow(im.astype(np.float32),xy[0],xy[1],r,(.42,.74,1.0),k)
def lucie_scene(t,k,look=0,up=1,heart=1,zoom=1.):
    c=cams('far'); im=P('far').copy(); im=moonhaze(im,(540,1330),620,95); 
    if k>0: im=lamp(im,k,(539,455))
    _,w=ACT(); lucie_wait(w,t,look,up,heart); im=shadow(im,c,.0,-324.6,.42,.55); im=draw(im,[place(w.mesh(t),(.0,-324.6,0),-62)],c,[((.5,1,.4),WARM,1.5),((-.6,.8,.5),(60,125,205),1.5),((0,.5,1),tuple(np.array((60,95,115))*k),1.2)],base=(20,15,13)); return sn(np.clip(im,0,255).astype(np.uint8),t,.75)
def emile_scene(t,tap,k):
    c=cams('room'); im=P('room').copy(); m,_=ACT(); emile_sit(m,t,tap); x0=-.95; y0=-3.42; yw=0
    L=[]; d=y0+.82
    L+=[box((x0,d,.735),(.8,1.0,.05)),box((x0,d+.44,.35),(.7,.07,.72)),box((x0,d-.40,.35),(.05,.05,.72)),box((x0,y0+.02,.44),(.42,.42,.04)),box((x0,y0-.17,.22),(.4,.04,.44)),box((x0,y0+.2,.22),(.4,.04,.44)),box((x0,y0-.20,.72),(.40,.035,.56))]
    ky=y0+.60; L+=[box((x0,ky+.06,.772),(.12,.24,.024)),box((x0,ky+.09,.812-.004*tap),(.02,.20,.012)),box((x0,ky+.05,.795),(.05,.02,.045)),box((x0,ky-.005,.824-.008*tap),(.05,.05,.014))]   # telegraph key
    L+=[box((x0,ky+.52,.92),(.22,.17,.32))]; 
    for q in(-.045,.045): L.append(rings([np.array([x0,ky+.52+q,1.08]),np.array([x0,ky+.52+q,1.14])],[.012]*2,[.012]*2,[(1,0,0)]*2,[(0,1,0)]*2))
    im=draw(im,L,c,[],base=(15,12,11)); im=draw(im,[place(m.mesh(t,hat=False,phones=True,skirt=False),(x0,y0,0),yw)],c,[((-1,.3,.7),(80,160,250),1.5),((-1,-.6,.5),(60,125,205),1.7)],base=(18,14,13)); g,_=c(np.array([[x0,ky+.52,1.155]]))
    if k>0: im=glow(im,g[0,0],g[0,1],150,(1.0,.84,.58),230*k)
    return np.clip(im,0,255).astype(np.uint8)
def dance_scene(t,yaw,k=.35,y=-95.5,x=0):
    c=cams('arch'); im=moonhaze(P('arch'),(540,1115),560,125); m,w=ACT(); im=shadow(im,c,x,y,.62,.55); L=[(V@rot(Z,yaw).T+np.array([x,y,0]),F) for V,F in waltz(m,w,t)]; im=draw(im,L,c,[((.5,1,.4),WARM,1.4),((-.6,.8,.5),(70,140,220),1.4)],base=(20,15,13)); return sn(np.clip(im,0,255).astype(np.uint8),t,.8)
PALP=[(0,(8,7,6)),(.10,(26,17,12)),(.30,(84,46,20)),(.55,(190,112,42)),(.78,(238,178,92)),(1,(246,232,204))]
def duot(im,k=.82):
    """limited palette: umber, amber, cream"""
    im=np.clip(im,0,255).astype(np.uint8); g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY); lut=C('lut',lambda:np.stack([np.interp(np.arange(256)/255,[p for p,_ in PALP],[c[i] for _,c in PALP]) for i in(2,1,0)],-1).astype(np.uint8)); return cv2.addWeighted(lut[g],k,im,1-k,0)
def emile_parts(t,tap):
    m,_=ACT(); emile_sit(m,t,tap); d=.80; ky=.60; fur=[box((0,d,.735),(.8,1.12,.045)),box((0,d+.50,.35),(.7,.045,.72)),box((0,d-.44,.35),(.05,.045,.72)),box((0,.02,.455),(.42,.42,.035)),box((0,-.19,.22),(.4,.035,.44)),box((0,.21,.22),(.4,.035,.44)),box((0,-.21,.73),(.40,.03,.56))]
    fur+=[box((0,ky+.06,.768),(.12,.24,.022)),box((0,ky+.09,.812-.004*tap),(.02,.20,.012)),box((0,ky+.05,.795),(.05,.02,.045)),box((0,ky-.005,.824-.008*tap),(.05,.05,.014)),box((0,ky+.50,.90),(.22,.19,.28))]
    for q in(-.05,.05): fur.append(rings([np.array([0,ky+.50+q,1.04]),np.array([0,ky+.50+q,1.105])],[.013]*2,[.013]*2,[(1,0,0)]*2,[(0,1,0)]*2))
    return m.mesh(t,hat=False,phones=True,skirt=False),fur,(0,ky+.50,1.115)
def section_scene(t,tap,lk,wire=None,look=0,up=0,heart=0):
    """architect's section: the tower and Lucie above the lawn, Emile's hidden room below it, one wire between them"""
    G=1000; cx,cy,R=540,1500,300; base=1765
    def bgf():
        im=np.zeros((H,W,3),np.float32); p=P('far')[60:1392].copy(); p[1120:,:52]=p[1120:,52:53]; p[1120:,1028:]=p[1120:,1027:1028]; p=cv2.resize(p,(int(1080*.80),int(1332*.80)),interpolation=cv2.INTER_AREA); 
        k=.80; full=cv2.copyMakeBorder(p,0,0,108,108,cv2.BORDER_REPLICATE); im[max(0,G-full.shape[0]):G]=full[-G:]; im=moonhaze(im,(540,1010),420,105)
        earth=np.zeros((H,W),np.float32); r=np.random.default_rng(2); n=cv2.resize(r.normal(0,1,(60,14)).astype(np.float32),(W,H),interpolation=cv2.INTER_CUBIC); yy=np.arange(H)[:,None]; e=np.array([14,20,30],np.float32)*(1+.10*n[...,None])*(1.15-.35*np.clip((yy-G)/800.,0,1))[...,None]; im[G:]=e[G:]
        for j,(dy,a) in enumerate(((62,.5),(118,.35),(560,.3),(690,.25),(790,.2))):    # strata
            pts=np.stack([np.arange(0,W+20,20),G+dy+7*np.sin(np.arange(0,W+20,20)/170.+j*2)],1); c=im.copy(); cv2.polylines(c,[np.int32(pts*8)],False,(40,62,96),2,cv2.LINE_AA,3); im=im*(1-a)+c*a
        im[G-5:G+7]=(178,214,236); c=im[G-9:G-4].copy(); im[G-9:G-4]=c*.4+np.array([178,214,236])*.6           # snow edge
        # the vault
        m=np.zeros((H,W),np.uint8); cv2.ellipse(m,(cx,cy),(R,R),0,180,360,255,-1,cv2.LINE_AA); cv2.rectangle(m,(cx-R,cy),(cx+R,base),255,-1); xx=np.arange(W)[None]; d=np.sqrt((xx-cx+0)**2+(yy-(cy-70))**2)/430.; g=np.exp(-d**2*1.5)[...,None]; ins=np.array([40,84,150])*(1-g)+np.array([150,212,250])*g; b=np.zeros((H,W,3),np.uint8)
        for q in range(cy-R,base,34):
            cv2.line(b,(cx-R,q),(cx+R,q),(255,)*3,2); 
            for x in range(cx-R+(q//34%2)*42,cx+R,84): cv2.line(b,(x,q),(x,q+34),(255,)*3,2)
        ins=ins*(1-.10*b/255.); a=m[...,None]/255.; im=im*(1-a)+ins*a; c=np.clip(im,0,255).astype(np.uint8)
        for q in range(0,19): an=math.pi*q/18; cv2.line(c,(int(cx-math.cos(an)*(R+3)),int(cy-math.sin(an)*(R+3))),(int(cx-math.cos(an)*(R+40)),int(cy-math.sin(an)*(R+40))),(70,112,168),2,cv2.LINE_AA)
        for rr in(R+2,R+40): cv2.ellipse(c,(cx,cy),(rr,rr),0,180,360,(96,150,214),4 if rr<R+9 else 2,cv2.LINE_AA)
        for sx in(-1,1): cv2.line(c,(cx+sx*(R+2),cy),(cx+sx*(R+2),base),(96,150,214),4,cv2.LINE_AA); cv2.line(c,(cx+sx*(R+40),cy),(cx+sx*(R+40),base),(96,150,214),2,cv2.LINE_AA)
        cv2.rectangle(c,(cx-R-42,base),(cx+R+42,base+12),(96,150,214),-1); return c.astype(np.float32)
    im=C('sec',bgf).copy(); pxm=236.; cam=Cam((40,.42,.95),(0,.42,.95),pxm*40*36/H,W,H); off=np.array([0,0,0.]); oy=(base-H/2)/pxm-.95; cam.e=cam.e+np.array([0,0,oy]); man,fur,sp=emile_parts(t,tap); im=draw(im,fur,cam,[],base=(13,11,10)); im=draw(im,[man],cam,[((0,-.6,.6),(60,125,205),1.6)],base=(15,12,11)); g,_=cam(np.array([sp])); gx,gy=g[0]
    top=(540,G-(1392-452)*.80); path=[(gx,gy-30),(gx,cy-215),(1012,cy-215),(1012,G),(700,G-300),(575,top[1]+215),(541,top[1]+6)]; pp=np.array(path,float); seg=np.linalg.norm(np.diff(pp,axis=0),axis=1); cu=np.r_[0,np.cumsum(seg)]; at=lambda u: np.array([np.interp(u*cu[-1],cu,pp[:,i]) for i in(0,1)]); c=im.astype(np.uint8); cv2.polylines(c,[np.int32(pp*8)],False,(110,190,250),2,cv2.LINE_AA,3); im=c.astype(np.float32)
    if tap>0: im=glow(im,gx,gy,70,(1.0,.84,.58),230*tap)
    if wire is not None and 0<wire<1: q=at(wire); im=glow(im,q[0],q[1],46,(.7,.88,1),330)
    if lk>0: im=lamp(im,lk,top,130)
    _,w=ACT(); lucie_wait(w,t,look,up,heart); pl=92.; c2=Cam((0,-40,.8),(0,0,.8),pl*40*36/H,W,H); c2.e=c2.e+np.array([2.35,0,(G-4-H/2)/pl-.8]); im=draw(im,[place(w.mesh(t),(0,0,0),-78)],c2,[((.6,1,.4),WARM,1.6)],base=(15,12,11),ss=3); s_=sn(np.clip(im,0,255).astype(np.uint8),t,.7); im[:G-6]=s_[:G-6]; return np.clip(im,0,255).astype(np.uint8)
