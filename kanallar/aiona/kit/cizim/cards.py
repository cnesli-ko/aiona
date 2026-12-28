"""the two closing pages of every episode: 'The true part' (facts worth saving) and the last page (comment, like, save, subscribe).
facts_card(bg,k,rows,spot) / end_card(bg,k,ask): bg = finished BGR uint8 1080x1920 frame, k = 0..1 progress of the reveal. Copy freely."""
from yollar import *
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
AN=YAZI+'/anton-latin.ttf'; W,H=1080,1920; CR=(246,232,204); BR=(226,178,98)
fA=lambda s:ImageFont.truetype(AN,s); fI=lambda s,b='SemiBold':ImageFont.truetype(f'{YAZI}/Inter-{b}.otf',s)
ease=lambda x:float(1-(1-np.clip(x,0,1))**3)
def _c(d,y,t,f,c,a,sp=0):
    w=sum(f.getlength(q)+sp for q in t)-sp if sp else f.getlength(t); x=(W-w)/2
    if not sp: d.text((x,y),t,font=f,fill=(*c,a)); return
    for q in t: d.text((x,y),q,font=f,fill=(*c,a)); x+=f.getlength(q)+sp
def _fitf(t,mk,w,s):
    f=mk(s)
    while f.getlength(t)>w: s-=2; f=mk(s)
    return f
def _put(bg,ov):
    o=np.array(ov); a=o[...,3:]/255.; return (bg*(1-a)+o[...,2::-1]*a).astype(np.uint8)
def dim(bg,k,to=.30): return np.clip(bg.astype(np.float32)*(1-(1-to)*ease(k*4))+np.array([10,13,18])*.6*ease(k*4),0,255).astype(np.uint8)
def facts_card(bg,k,rows,spot,note=None,to=.30):
    """rows: [(year, english, turkish)], spot: (label, english, turkish)"""
    ov=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(ov); a=lambda i:int(255*ease((k-.02-.045*i)/.08)); x0,x1=120,372
    _c(d,170,'THE TRUE PART',_fitf('THE TRUE PART',fA,W-240,132),CR,a(0)); _c(d,350,'SAVE THIS FOR LATER',fA(40),BR,a(0),7)
    y=500; dy=200; n=len(rows); g=int((y+dy*(n-1)+70-y)*ease((k-.04)/.22)); d.line((x1-32,y+18,x1-32,y+18+g),fill=(*BR,200),width=3)
    for i,(yr,en,tr) in enumerate(rows):
        q=a(i+1); f=fA(92); b=f.getbbox(yr); d.text((x0,y-b[1]+10),yr,font=f,fill=(*BR,q)); d.ellipse((x1-42,y+40,x1-22,y+60),fill=(*CR,q))
        for j,t in enumerate(en.split('|')): d.text((x1+4,y-6+j*52),t,font=fI(43,'Bold'),fill=(255,255,255,q))
        d.text((x1+4,y+4+52*len(en.split('|'))),tr,font=_fitf(tr,lambda s:fI(s,'Medium'),W-x1-90,32),fill=(*CR,int(q*.86))); y+=dy
    q=a(n+2); y+=26; d.rounded_rectangle((90,y,W-90,y+290),22,outline=(*BR,q),width=3); f=fA(46); w=f.getlength(spot[0]); X=140; d.text((X,y+26),spot[0],font=f,fill=(*BR,q))
    for j,t in enumerate(spot[1].split('|')): d.text((X,y+98+j*50),t,font=_fitf(t,lambda s:fI(s,'Bold'),W-2*X,41),fill=(255,255,255,q))
    d.text((X,y+106+50*len(spot[1].split('|'))),spot[2],font=_fitf(spot[2],lambda s:fI(s,'Medium'),W-2*X,32),fill=(*CR,int(q*.86)))
    if note: _c(d,y+318,note,fI(28,'Medium'),(225,212,186),int(q*.85))
    return _put(dim(bg,k,to),ov)
def _icon(kind,s,c,a):
    im=Image.new('RGBA',(s*4,s*4),(0,0,0,0)); d=ImageDraw.Draw(im); u=s*4/100; p=lambda L:[(x*u,y*u) for x,y in L]; F=(*c,a)
    if kind=='like':
        t=np.linspace(0,2*np.pi,90); hx=16*np.sin(t)**3; hy=13*np.cos(t)-5*np.cos(2*t)-2*np.cos(3*t)-np.cos(4*t); d.polygon(p([(50+x*2.55,46-y*2.55) for x,y in zip(hx,hy)]),fill=F)
    elif kind=='save': d.polygon(p([(24,8),(76,8),(76,92),(50,70),(24,92)]),fill=F)
    else: d.rounded_rectangle([v*u for v in(4,18,96,82)],radius=18*u,fill=F); d.polygon(p([(41,34),(41,66),(68,50)]),fill=(20,16,14,a))
    return im.resize((s,s),Image.LANCZOS)
def end_card(bg,k,ask=('WHERE SHOULD','THE KEY','OPEN NEXT?'),y=130,to=.62):
    ov=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(ov); q=int(255*ease(k/.10)); f=_fitf(ask[0],fA,W-300,150)
    for i,t in enumerate(ask): _c(d,y+f.size*1.12*i,t,f,CR,q)
    y2=y+f.size*1.12*len(ask)+48; _c(d,y2,'Write a place in the comments',fI(50,'Bold'),(255,255,255),q); _c(d,y2+70,'Sıradaki yeri yorumlara yaz',fI(38),BR,q)
    y3=int(y2+180)
    for i,(kd,t) in enumerate((('like','LIKE'),('save','SAVE'),('sub','SUBSCRIBE'))):
        r=ease((k-.10-.06*i)/.10); a=int(255*r); s=int(92*(.7+.3*r)); cx=[250,540,830][i]; ic=_icon(kd,s,BR,a); ov.alpha_composite(ic,(cx-s//2,y3+46-s//2)); g=fA(46); d.text((cx-g.getlength(t)/2,y3+112),t,font=g,fill=(*CR,a))
    return _put(dim(bg,k,to),ov)
