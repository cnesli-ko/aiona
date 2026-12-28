from yollar import *
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
AN=YAZI+'/anton-latin.ttf'; AX=YAZI+'/anton-latin-ext.ttf'; IN=YAZI+'/Inter-SemiBold.otf'
PAL=dict(night='#0E2A33',teal='#3F6F78',vermilion='#D43A1F',brass='#E8A04A',cream='#EFE3C8',umber='#3A2412')
def look(img,past,grain=5,seed=0,gain=1.):
    """img uint8 BGR -> graded: bloom, tone, vignette, grain"""
    h,w=img.shape[:2]; s=cv2.resize(img,(w//4,h//4),interpolation=cv2.INTER_AREA).astype(np.float32)/255
    hi=np.clip(s-.55,0,1)*1.6; b=cv2.GaussianBlur(hi,(0,0),w/4*.012)*.55+cv2.GaussianBlur(hi,(0,0),w/4*.05)*.5
    if past: b*=np.array([.75,.9,1.05],np.float32)
    b=cv2.resize(b,(w,h)); x=img.astype(np.float32)/255*gain; x=1-(1-np.clip(x,0,1))*(1-np.clip(b*gain,0,1))
    l=x.mean(2,keepdims=True); 
    if past:
        r=x[...,2:3]; q=np.clip((r-3.2*np.maximum(x[...,1:2],x[...,0:1]))/.12,0,1); x=l+(x-l)*(.80+.13*q); x*=np.array([1.06,1.0,.99],np.float32); x+=(1-l)**4*np.array([.028,.018,.022],np.float32)
    else: x=l+(x-l)*1.02; x+=(1-l)**4*np.array([.040,.028,.010],np.float32)
    yy,xx=np.ogrid[-1:1:h*1j,-1:1:w*1j]; v=(1-.26*np.clip((xx**2+yy**2)/2,0,1)**1.3)[...,None].astype(np.float32); x*=v
    if grain:
        g=np.random.default_rng(seed).normal(0,1,(h//2,w//2)).astype(np.float32); g=cv2.resize(g,(w,h))[...,None]; x+=g*grain/255*(1-.6*l)
    return (np.clip(x,0,1)*255+.5).astype(np.uint8)
def fit(txt,font,wmax,start):
    s=start
    while ImageFont.truetype(font,s).getlength(txt)>wmax: s-=2
    return ImageFont.truetype(font,s)
def cover(img,year,place,sub):
    """fixed template. img: graded BGR 9:16"""
    im=Image.fromarray(img[...,::-1]); W,H=im.size; ov=np.zeros((H,W,4),np.uint8); y=np.linspace(0,1,H)[:,None]
    a=np.clip((.36-y)/.36,0,1)**1.1*150+np.clip((y-.62)/.30,0,1)**1.0*215; ov[...,:3]=(6,18,23); ov[...,3]=np.broadcast_to(np.clip(a,0,255),(H,W)); im.paste(Image.fromarray(ov[...,:3]),(0,0),Image.fromarray(ov[...,3]))
    d=ImageDraw.Draw(im); m=int(W*.07); cr=PAL['cream']
    f=fit(year,AN,W-2*m,int(H*.30)); b=d.textbbox((0,0),year,font=f); d.text(((W-(b[2]-b[0]))/2-b[0],H*.055-b[1]),year,font=f,fill=cr)
    f=fit(place,AN,W-2*m,int(H*.2)); b=d.textbbox((0,0),place,font=f); y0=H*.915-(b[3]-b[1]); d.text(((W-(b[2]-b[0]))/2-b[0],y0-b[1]),place,font=f,fill=cr)
    f=ImageFont.truetype(AN,int(H*.026)); t=sub; sp=int(W*.008); w=sum(f.getlength(c)+sp for c in t)-sp; x=(W-w)/2
    for c in t: d.text((x,H*.930),c,font=f,fill=PAL['brass']); x+=f.getlength(c)+sp
    return np.array(im)[...,::-1].copy()
