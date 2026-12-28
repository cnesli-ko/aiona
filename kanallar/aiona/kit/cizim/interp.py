from yollar import *
import cv2, numpy as np, json, OpenEXR, bisect, functools
W,H=1080,1920
import os
K=UC+'/k/'
class Shot:
    """re-times a few full quality key renders into 24 fps using exact camera + depth reprojection, then optical flow for what moves"""
    def __init__(s,name):
        s.n=name; m=json.load(open(K+f's{name}.json')); s.past=m['past']; s.F=m['F']; s.lens=m['lens']/m['sh']; s.keys=m['keys']; s.cam={int(k):np.linalg.inv(np.array(v)).astype(np.float32) for k,v in m['cam'].items()}
        s.img=functools.lru_cache(4)(s._img); s.depth=functools.lru_cache(4)(s._depth); s.pos=functools.lru_cache(4)(s._pos); s.dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    def _img(s,k): a=cv2.imread(K+f's{s.n}_{k:04d}.png'); return a if a.shape[1]==W else cv2.resize(a,(W,H),interpolation=cv2.INTER_LANCZOS4)
    def _pos(s,k):
        ch={n:v for p in OpenEXR.File(K+f's{s.n}_{k:04d}.exr',separate_channels=True).parts for n,v in p.channels.items()}; c=[n for n in ch if 'Position' in n]
        p=np.stack([ch[next(n for n in c if n.endswith('.'+a))].pixels for a in 'XYZ'],-1).astype(np.float32); return p if p.shape[1]==W else cv2.resize(p,(W,H),interpolation=cv2.INTER_NEAREST)
    def _depth(s,k): p=s.pos(k)@s.cam[k][:3,:3].T+s.cam[k][:3,3]; return (-p[...,2]).astype(np.float32)
    def proj(s,X,M,w,h):
        c=X@M[:3,:3].T+M[:3,3]; z=np.maximum(-c[...,2],.05); f=s.lens*h; return np.stack([w/2+f*c[...,0]/z-.5,h/2-f*c[...,1]/z-.5],-1)
    def splat(s,ks,M):
        """target-view position map: both keys' surface points, z-buffered (painter's order)"""
        D=np.full((H*W),1e9,np.float32); Pt=np.zeros((H*W,3),np.float32)
        XY=[];Z=[];X=[]
        for k in ks:
            P=s.pos(k).reshape(-1,3); c=P@M[:3,:3].T+M[:3,3]; z=-c[:,2]; ok=z>.05; f=s.lens*H; x=W/2+f*c[:,0]/np.maximum(z,.05)-.5; y=H/2-f*c[:,1]/np.maximum(z,.05)-.5
            x=np.rint(x).astype(np.int32); y=np.rint(y).astype(np.int32); ok&=(x>=0)&(x<W)&(y>=0)&(y<H); XY.append((y*W+x)[ok]); Z.append(z[ok]); X.append(P[ok])
        i=np.concatenate(XY); z=np.concatenate(Z); X=np.concatenate(X); o=np.argsort(-z,kind='stable'); i=i[o]; D[i]=z[o]; Pt[i]=X[o]; D=D.reshape(H,W); Pt=Pt.reshape(H,W,3)
        hole=D>1e8
        # pin-holes: background showing through a stretched foreground, and never-hit pixels
        med=cv2.medianBlur(np.where(hole,0,D).astype(np.float32),5); hole|=(D>med*1.04)&(med>0)
        for _ in range(6):
            if not hole.any(): break
            for dy,dx in ((0,1),(0,-1),(1,0),(-1,0)):
                src=np.roll(hole,(dy,dx),(0,1)); t=hole&~src
                if t.any(): Pt[t]=np.roll(Pt,(dy,dx),(0,1))[t]; D[t]=np.roll(D,(dy,dx),(0,1))[t]; hole=hole&~t
        return Pt
    def warp(s,k,Pt):
        c=Pt@s.cam[k][:3,:3].T+s.cam[k][:3,3]; z=np.maximum(-c[...,2],.05); f=s.lens*H; qx=(W/2+f*c[...,0]/z-.5).astype(np.float32); qy=(H/2-f*c[...,1]/z-.5).astype(np.float32)
        kz=cv2.remap(s.depth(k),qx,qy,cv2.INTER_NEAREST,borderMode=cv2.BORDER_CONSTANT,borderValue=0); vis=(np.abs(kz-z)<.03*z+.02).astype(np.float32); vis=cv2.GaussianBlur(cv2.erode(vis,np.ones((3,3))),(0,0),1.2)
        return cv2.remap(s.img(k),qx,qy,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE),vis
    def frame(s,f,want_pos=False):
        f=min(max(f,s.keys[0]),s.keys[-1]); fi=int(round(f)); M=s.cam[fi]; i=bisect.bisect_right(s.keys,fi)-1; a=s.keys[i]
        if a==fi: A,q=s.img(a),None
        elif s.n=='4':
            b=s.keys[i+1]; t=(fi-a)/(b-a); A=s.flow(s.img(a),s.img(b),t); q=None
        else:
            b=s.keys[i+1]; t=(fi-a)/(b-a)
            if s.n=='10' and b-a<=8: A=s.flow(s.img(a),s.img(b),t); q=None
            else:
                Pt=s.splat((a,b),M); q=Pt; Wa,va=s.warp(a,Pt); Wb,vb=s.warp(b,Pt); va,vb=va+1e-3,vb+1e-3
                na=np.clip(1.5*va-.5,0,1)[...,None]; nb=np.clip(1.5*vb-.5,0,1)[...,None]
                Fa=(Wa*np.maximum(na,1e-3)+Wb*(1-na)*nb)/(np.maximum(na,1e-3)+(1-na)*nb); Fb=(Wb*np.maximum(nb,1e-3)+Wa*(1-nb)*na)/(np.maximum(nb,1e-3)+(1-nb)*na)
                A=s.flow(np.clip(Fa,0,255).astype(np.uint8),np.clip(Fb,0,255).astype(np.uint8),t)
        if not want_pos: return A
        return A,(s.pos(a) if q is None else q)[::2,::2]
    def flow(s,A,B,t):
        h,w=A.shape[:2]; sm=lambda I:cv2.cvtColor(cv2.resize(I,(w//2,h//2),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2GRAY); a,b=sm(A),sm(B)
        fab=s.dis.calc(a,b,None); fba=s.dis.calc(b,a,None); gx,gy=np.meshgrid(np.arange(w,dtype=np.float32),np.arange(h,dtype=np.float32)); up=lambda F:cv2.GaussianBlur(cv2.resize(F,(w,h))*2,(0,0),2)
        fab,fba=up(fab),up(fba); Ia=cv2.remap(A,gx-t*fab[...,0],gy-t*fab[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); Ib=cv2.remap(B,gx-(1-t)*fba[...,0],gy-(1-t)*fba[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        return cv2.addWeighted(Ia,1-t,Ib,t,0)
