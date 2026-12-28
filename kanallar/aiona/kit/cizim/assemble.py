from yollar import *; import sys
from interp import *; from photos import *; from post import *; import subprocess, os, json
FPS=24; subs=[]; END=1358
C_=[0,95,192,328,433,547,705,878,1044,1184,1276,1358]   # shot cuts, frames
F7b=820
fA=lambda s:ImageFont.truetype(AN,s); fI=lambda s,b='Bold':ImageFont.truetype(f'{YAZI}/Inter-{b}.otf',s)
sh={}
def S3(n,f):
    if n not in sh: sh.clear(); sh[n]=Shot(n)
    return sh[n].frame(f)
def pulse(n,f,T):
    """the whisper: a band of light that follows the vault from Danny's corner to Ruth's"""
    if n not in sh: sh.clear(); sh[n]=Shot(n)
    im,P=sh[n].frame(f,True); u=(T-25.75)/(29.1-25.75)
    if u<-.05 or u>1.1: return im
    s=(P[...,1]-P[...,0])*.7071; l=(P[...,0]+P[...,1])*.7071; c=-.2+4.7*u; d=s-c
    g=np.exp(-(d/.10)**2)*1.0+np.where(d<0,np.exp(d/.75),0)*.42; g*=np.exp(-(l/(.35+.25*np.cos(s/4.4*1.57)))**2)*(P[...,2]>2.25)*(np.abs(P[...,1])<3.5)*(np.abs(P[...,0])<3.5)*min(1,(1.1-u)/.1)
    g=cv2.resize(cv2.GaussianBlur(g.astype(np.float32),(0,0),2.5),(W,H))[...,None]; x=im.astype(np.float32); y=x+x*g*1.35+g*np.array([95,160,225],np.float32); m=np.maximum(y.max(2,keepdims=True)/250,1); w=np.clip((m-1)*.55,0,.6); return np.clip(y/m*(1-w)+np.array([205,238,255],np.float32)*w,0,255).astype(np.uint8)
def picture(n):
    """returns graded BGR frame"""
    T=n/FPS; g=1.
    if n<95:
        if n<30: im,p=skyline(T),0
        elif n<58: im,p=concourse((n-30)/FPS),0
        else: im,p=S3('1',54+(n-58)*(95-54)/36.),0
    elif n<192: im,p=S3('2',n-95),0
    elif n<328: im,p=S3('3',n-192),0
    elif n<433: im,p=S3('4',n-328),0
    elif n<547:
        k=n-433
        if k<27: im,p=beams(k/FPS),1
        else: im,p=S3('5',k),1
    elif n<705: im,p=pulse('6',n-547,T),1
    elif n<F7b: im,p=S3('7a',n-705),1
    elif n<878: im,p=S3('7b',n-F7b),1
    elif n<1044: im,p=tower_photo((n-878)/FPS),1
    elif n<1184: im,p=S3('9',n-1044),0
    elif n<1276: im,p=S3('10',n-1184),0
    else: im,p=S3('11',n-1276),0
    if 705<=n<878:   # train passes: lamps falter, building trembles
        a=np.interp(T,[29.4,30.4,31.6,34.2],[0,1,1,0]); r=np.sin(T*41)*np.sin(T*17.3+1)+.5*np.sin(T*67); g=1-.17*a*max(0,r)-.05*a
        M=np.float32([[1.012,0,-6.5+2.6*a*np.sin(T*53)],[0,1.012,-11.5+3.4*a*np.sin(T*61+1)]]); im=cv2.warpAffine(im,M,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    out=look(im,bool(p),grain=4.5,seed=n,gain=g)
    # door of light on every change of year: warm going in, cool coming back
    for c,col,b,a in ((433,(150,215,255),7,13),(1044,(240,225,190),5,11)):
        k=n-c; w=0
        if -b<=k<0: w=((k+b)/b)**2
        elif 0<=k<a: w=(1-k/a)**2
        if w>0: out=(out*(1-w)+np.array(col)*w).astype(np.uint8)
    return out
def ctext(d,y,t,f,fill,st=0,sp=0,al=255):
    L=[f.getlength(c)+sp for c in t] if sp else None; w=sum(L)-sp if sp else f.getlength(t); x=(W-w)/2
    if not sp: d.text((x,y),t,font=f,fill=(*fill,al)); return
    for c,l in zip(t,L): d.text((x,y),c,font=f,fill=(*fill,al)); x+=l
rgb=lambda h:tuple(int(h[i:i+2],16) for i in (1,3,5)); CR,BR=rgb(PAL['cream']),rgb(PAL['brass'])
def fade(T,a,b,i=.25,o=.25): return float(np.clip(min((T-a)/i,(b-T)/o),0,1))
def titles(out,n):
    T=n/FPS; ov=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(ov); any_=False
    for s in subs:
        if s['start']<=T<s['end']:
            k=min(1,(T-s['start'])/.12); al=int(255*k); y=1300; f=fI(62); 
            while f.getlength(s['en'])>W-150: f=fI(f.size-2)
            ctext(d,y,s['en'],f,(255,255,255),al=al); f2=fI(44,'SemiBold')
            while f2.getlength(s['tr'])>W-150: f2=fI(f2.size-2)
            ctext(d,y+88,s['tr'],f2,(255,214,150),al=al); any_=True
    def tag(a,b,big,small):
        nonlocal any_; k=fade(T,a,b)
        if k>0:
            any_=True; al=int(255*k); f=fit(big,AN,W-300,250); bb=f.getbbox(big); ctext(d,250-bb[1],big,f,CR,al=al)
            if small: ctext(d,250+bb[3]-bb[1]+34,small,fA(46),BR,sp=7,al=al)
    tag(1.35,3.7,'NEW YORK','GRAND CENTRAL TERMINAL')
    tag(18.95,22.3,'1968','THE SAME PLACE')
    if 40.0<=T<43.4: tag(40.0,43.4,str(int(np.interp(T,[40.3,41.75],[1968,1978.01]))),'SAVED BY THE SUPREME COURT' if T>41.85 else 'NEW YORK FIGHTS BACK')
    tag(43.95,46.0,'TODAY','')
    k=fade(T,36.9,39.8)
    if k: any_=True; ctext(d,1560,'Photo: 1958, Library of Congress',fI(28,'Medium'),(235,225,205),al=int(200*k))
    k=fade(T,18.15,19.1,.1,.1)
    if k: any_=True; ctext(d,1560,'Photo: 1959, Library of Congress',fI(28,'Medium'),(235,225,205),al=int(200*k))
    k=fade(T,53.55,60,.35)
    if k:
        any_=True; al=int(255*k); a=fit('WHERE SHOULD',AN,W-300,160); ctext(d,170,'WHERE SHOULD',a,CR,al=al); ctext(d,170+a.size*1.12,'THE KEY',a,CR,al=al); ctext(d,170+a.size*2.24,'OPEN NEXT?',a,CR,al=al)
        ctext(d,1330,'Write a place in the comments',fI(56),(255,255,255),al=al); ctext(d,1412,'Sıradaki yeri yorumlara yaz',fI(42,'SemiBold'),BR,al=al)
    if not any_: return out
    o=np.array(ov); a=o[...,3]; sm=cv2.resize(a,(W//4,H//4),interpolation=cv2.INTER_AREA); s=cv2.GaussianBlur(sm,(0,0),7); s=np.clip(s.astype(np.float32)*2.3,0,225); s=cv2.resize(s,(W,H))[...,None]/255.
    x=out.astype(np.float32)*(1-s*.80); al=a[...,None]/255.; return (x*(1-al)+o[...,2::-1]*al).astype(np.uint8)
