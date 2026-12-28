from yollar import *
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
S=BOLUM+'/foto/'; W,H=1080,1920
def ss(x): x=np.clip(x,0,1); return x*x*(3-2*x)
def rd(f,box=None,maxh=3000):
    a=cv2.imread(S+f)
    if box: x0,y0,x1,y1=box; a=a[y0:y1,x0:x1]
    if a.shape[0]>maxh: a=cv2.resize(a,None,fx=maxh/a.shape[0],fy=maxh/a.shape[0],interpolation=cv2.INTER_AREA)
    return a
def view(a,cx,cy,hfrac,rot=0):
    """9:16 window: centre (0..1), height as fraction of image height"""
    h,w=a.shape[:2]; k=H/(hfrac*h); M=np.float32([[k,0,W/2-k*cx*w],[0,k,H/2-k*cy*h]]); return cv2.warpAffine(a,M,(W,H),flags=cv2.INTER_AREA if k<1 else cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
def duo(a,lift=0.,gamma=1.):
    """archive black and white -> series amber"""
    g=np.clip(cv2.cvtColor(a,cv2.COLOR_BGR2GRAY)/255.,0,1)**gamma; xs=[0,.28,.62,1]; cs=np.array([[14,9,6],[92,52,20],[222,150,74],[250,232,198]],float)
    lut=np.stack([np.interp(np.linspace(0,1,1024),xs,cs[:,i]) for i in (2,1,0)],-1); return lut[(g*1023).astype(int)].astype(np.uint8)
class Snow:
    def __init__(s,n,seed=1): r=np.random.default_rng(seed); s.x=r.uniform(0,1,n); s.y=r.uniform(0,1,n); s.z=r.uniform(.25,1,n)**1.6; s.p=r.uniform(0,6.28,n)
    def draw(s,im,t,amt=.7):
        l=np.zeros((H//2,W//2),np.uint8)
        for x,y,z,p in zip(s.x,s.y,s.z,s.p):
            X=((x+.03*np.sin(t*1.1+p)*z+.02*t*z)%1)*W/2; Y=((y+t*.11*(.4+z))%1.05)*H/2; cv2.circle(l,(int(X*8),int(Y*8)),int((.7+2.1*z)*8),int(255*(.35+.6*z)),-1,cv2.LINE_AA,3)
        l=cv2.resize(cv2.GaussianBlur(l,(0,0),.9),(W,H))[...,None]/255.*amt; return (im*(1-l)+np.array([245,240,232])*l).astype(np.uint8)
_c={}
def C(k,f):
    if k not in _c: _c[k]=f()
    return _c[k]
def skyline(t):
    a=C('sky',lambda:cv2.imread(S+'sky.jpg')); v=view(a,.70+.022*t,.60-.012*t,.62-.045*t); v=np.clip((v/255.)**.72*255*1.12,0,255).astype(np.uint8); return C('sn',lambda:Snow(420)).draw(v,t,.75)
def concourse(t):
    a=C('con',lambda:rd('conc.png')); v=view(a,.485,.56-.02*t,.86-.07*t); f=v.astype(np.float32); f*=np.array([1.08,.99,.86]); return np.clip(f*.92,0,255).astype(np.uint8)
def beams(t):
    a=C('bm',lambda:duo(rd('2020636826.tif',(60,400,3000,2080)),gamma=.95)); return view(a,.40+.03*t,.52,.97-.05*t)
def tower_photo(t):
    """t: seconds in shot 8. archive photo + the 1968 proposal drawn in light"""
    a=C('tw',lambda:duo(rd('2020636626.tif',(500,268,2176,3068)),gamma=1.12)); sx=a.shape[1]/1676.; q=lambda x,y:((x*2-500)*sx,(y*2-268)*sx)
    up=ss((t-.25)/2.6); out=ss((t-5.0)/1.3); L=np.zeros(a.shape[:2],np.uint8); F=np.zeros(a.shape[:2],np.uint8); h,w=L.shape
    if up>0 and out<1:
        bl,br,tl,tr=map(np.array,(q(530,842),q(872,842),q(505,172),q(902,172))); sb,st=np.array(q(556,792)),np.array(q(535,205)); n=55
        lv=lambda p,r,u:p+(r-p)*u; I=lambda p:(int(p[0]*8),int(p[1]*8))
        cv2.fillPoly(F,[np.int32([bl,br,lv(br,tr,up),lv(bl,tl,up)])],150)
        for i in range(n+1):
            u=i/n
            if u<=up: cv2.line(L,I(lv(bl,tl,u)),I(lv(br,tr,u)),170 if i%5 else 255,2,cv2.LINE_AA,3)
        for j in range(19):
            v=j/18; cv2.line(L,I(lv(bl,br,v)),I(lv(lv(bl,br,v),lv(tl,tr,v),up)),255 if j in(0,18) else 120,3 if j in(0,18) else 1,cv2.LINE_AA,3)
        # sculpture group stays in front
        m=np.full_like(L,255); cv2.fillPoly(m,[np.int32([q(*p) for p in((655,900),(662,872),(690,842),(704,815),(728,812),(752,818),(765,842),(792,870),(800,900))])],0); L=cv2.bitwise_and(L,m); F=cv2.bitwise_and(F,m)
        if out>0:   # the proposal lifts off and dissolves
            r=np.random.default_rng(4).uniform(0,1,(h//24+1,w//24+1)).astype(np.float32); r=cv2.resize(r,(w,h),interpolation=cv2.INTER_NEAREST); keep=(r>out*1.15).astype(np.uint8); L=L*keep; F=F*keep
    f=a.astype(np.float32); f*=1-.30*up*(1-out); fa=(F/255.*.62)[...,None]; f=f*(1-fa)+np.array([20,34,52])*fa; gl=cv2.resize(cv2.GaussianBlur(cv2.resize(L,(w//4,h//4),interpolation=cv2.INTER_AREA),(0,0),5),(w,h))
    f+=(L[...,None]/255.)*np.array([120,200,255])*.85+(gl[...,None]/255.)*np.array([60,140,235])*.8
    return view(np.clip(f,0,255).astype(np.uint8),.5,.46+.014*t,.92-.016*t)
