"""14 min: a room above the Grand Canal. dusk -> moonlit night -> rain -> first light. living photograph (1890s photochrom) seen from a 3D room"""
import cv2, numpy as np, pathlib, OpenEXR
import boats; W,H=1920,1080; FPS=24; DUR=840.
R=str(pathlib.Path(__file__).resolve().parent/'oda')+'/'
def ex(p): c=OpenEXR.File(p).channels(); a=next(iter(c.values())).pixels.astype(np.float32); return a if a.shape[1]==W else cv2.resize(a,(W,H),interpolation=cv2.INTER_CUBIC)
P={w:{k:ex(R+f'{w}_{k}.exr') for k in('sky','candle','fill')} for w in 'AE'}
AL={w:np.clip(P[w]['sky'][...,3:],0,1) for w in P}; RGB={w:{k:np.maximum(P[w][k][...,:3],0) for k in P[w]} for w in P}
S=1500.; K=W*.625/S; X0,Y0=W*.1745,H*.069
ph=cv2.imread(R+'canal.png')[...,::-1]; s=ph.shape[1]/S
_a,_b=int(1046*s),ph.shape[0]; _r=ph[_a-(_b-_a):_a][::-1]; _f=np.clip(np.arange(_b-_a)/(14*s),0,1)[:,None,None]; ph=ph.copy(); ph[_a:_b]=(ph[_a:_b]*(1-_f)+_r*_f).astype(np.uint8)   # printed caption -> water
bw,bh=int(S*K),int(ph.shape[0]/s*K); small=cv2.resize(ph,(bw,bh),interpolation=cv2.INTER_AREA)
small=cv2.addWeighted(small,1.0,cv2.medianBlur(small,3),0,0)
L,T=int(X0),int(Y0); BG=cv2.copyMakeBorder(small,T,max(0,H-T-bh),L,max(0,W-L-bw),cv2.BORDER_REFLECT)[:H,:W].astype(np.float32)/255
p=lambda pts:np.int32([[X0+x*K,Y0+y*K] for x,y in pts])
def poly(pts,b): m=np.zeros((H,W),np.uint8); cv2.fillPoly(m,[p(pts)],255); return cv2.GaussianBlur(m,(0,0),b).astype(np.float32)/255
gon=poly([(645,650),(652,712),(700,735),(770,765),(810,750),(835,730),(860,730),(862,760),(890,780),(900,805),(935,830),(915,735),(885,725),(880,680),(915,650),(918,618),(955,618),(960,650),(968,690),(968,750),(1040,785),(1110,835),(1165,800),(1175,742),(1194,750),(1180,870),(1200,895),(1180,900),(1160,882),(1100,908),(1000,914),(850,880),(720,815),(650,775),(630,710),(636,655)],3)
water=poly([(-400,662),(0,658),(210,652),(460,644),(640,635),(830,615),(930,603),(1060,606),(1200,612),(1400,626),(1430,660),(1500,700),(2100,720),(2100,1400),(-400,1400)],1.5)*(1-cv2.dilate(gon,np.ones((5,5))))
sky=poly([(-400,-500),(2100,-500),(2100,300),(1500,320),(1470,395),(1320,425),(1300,520),(1215,505),(1200,455),(1165,455),(1140,490),(1125,460),(1098,415),(1070,460),(1050,505),(1000,525),(960,560),(836,570),(832,430),(745,402),(680,405),(660,290),(560,280),(462,262),(462,230),(412,175),(385,170),(215,120),(150,60),(80,65),(40,75),(-400,75)],2)
yy,xx=np.mgrid[0:H,0:W].astype(np.float32); U=(xx-X0)/K; V=(yy-Y0)/K
depth=np.clip((V-600)/500,0.02,1.4)            # 0 horizon .. 1 near
rng=np.random.default_rng(7)
def nz(sx,sy,h=H//2,w=W//2): a=rng.normal(0,1,(h,w)).astype(np.float32); a=cv2.GaussianBlur(a,(0,0),sigmaX=sx,sigmaY=sy,borderType=cv2.BORDER_REFLECT); return a/a.std()
gl=[cv2.resize(nz(5,.8),(W,H)) for _ in range(4)]; big=cv2.resize(nz(60,40),(W,H))
lum=BG.mean(2); moonpath=cv2.GaussianBlur(np.clip((lum-.42)*2.6,0,1)*water,(0,0),3)
def lerp(t,xs,ys): 
    ys=np.array(ys,float); return np.array([np.interp(t,xs,ys[:,i]) for i in range(ys.shape[1])],np.float32) if ys.ndim>1 else float(np.interp(t,xs,ys))
sm=lambda a,b,t:(lambda x:x*x*(3-2*x))(np.clip((t-a)/(b-a),0,1))
M=60.
KT=[0,3*M,4.2*M,7*M,8.5*M,11*M,12.6*M,14*M]
TINT=[(1.04,.83,.78),(.90,.79,.88),(.52,.70,.92),(.50,.70,.92),(.50,.66,.80),(.52,.66,.80),(.80,.76,.84),(1.08,.92,.84)]
GAIN=[.98,.84,.86,.82,.64,.60,.74,1.12]
drops=[(rng.uniform(0,1),rng.uniform(0,1),rng.uniform(0,1),rng.uniform(.5,1.4)) for _ in range(700)]
rip=[(rng.uniform(0,1),rng.uniform(0,1)**.7,rng.uniform(0,1),rng.uniform(.8,1.5)) for _ in range(260)]
win=[poly([(a,b),(c,b),(c,d),(a,d)],2.5) for a,b,c,d in ((243,235,268,282),(275,235,292,285),(300,240,318,290),(248,385,262,425),(272,378,290,430),(303,392,316,430),(463,366,482,420))]
WA=np.stack(win,-1)
def outside(t):
    rain=sm(414,520,t)*(1-sm(610,705,t))
    # two-phase flow for clouds, small elastic motion for the water, a slow bob for the gondola
    dx=np.zeros((H,W),np.float32); dy=np.zeros((H,W),np.float32)
    w1=np.sin(V*.33/(.25+depth)+t*.9+big*1.3)+.6*np.sin(U*.03/(.3+depth)+t*.63+big*2); w2=np.sin(V*.5/(.25+depth)-t*.7+U*.012/(.3+depth)+big*2)
    dx+=water*(w1*1.9+w2*.8)*depth*1.25; dy+=water*(w2*.9)*depth*.8
    b=np.sin(t*.55)*1.5+.6*np.sin(t*.37+1); ro=.0034*np.sin(t*.47+.6); cx_,cy_=X0+930*K,Y0+830*K
    dx+=gon*(-(yy-cy_)*ro); dy+=gon*(b+(xx-cx_)*ro)
    im=cv2.remap(BG,xx+dx,yy+dy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
    per=48.; a=(t/per)%1; b2=(a+.5)%1; v=22.; mo=1-np.exp(-(((U-1050)**2+(V-104)**2)/(170**2)))
    c1=cv2.remap(BG,xx+(a-.5)*v*sky*mo,yy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT); c2=cv2.remap(BG,xx+(b2-.5)*v*sky*mo,yy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT); q=1-abs(2*a-1); cl=c1*q+c2*(1-q)
    im=im*(1-sky[...,None])+cl*sky[...,None]
    # sparkle of the moon path
    f=(t*.8)%4; i=int(f); u=f-i; g=gl[i]*np.cos(u*np.pi/2)+gl[(i+1)%4]*np.sin(u*np.pi/2); sp=np.clip(g-.9,0,2)*moonpath*(1-.8*rain)*.34
    im=im+sp[...,None]*np.array([1,.93,.74],np.float32)
    # lamps in the palace go out one by one, one stays
    off=np.array([1,170,300,1,235,360,420],float); on=np.where(np.arange(7)==4,1.,1-np.clip((t-off*1.6)/6,0,1)); on[0]=1-np.clip((t-520)/8,0,1); on[4]=1.; fl=.9+.1*np.sin(t*np.array([1.3,1.7,1.1,1.9,1.5,1.25,1.6])+np.arange(7)); 
    k=(WA*(1-on).astype(np.float32)).sum(-1)[...,None]; im=im*(1-.72*np.clip(k,0,1)); wl=(WA*(on*fl).astype(np.float32)).sum(-1)[...,None]
    tint=lerp(t,KT,TINT); gain=lerp(t,KT,GAIN); l=im.mean(2,keepdims=True); im=(l*.45+im*.55)*tint*gain; im=im**(1.10)
    im+=wl*np.array([.34,.17,.045],np.float32)*l*1.6
    im=boats.draw(im,t,X0,Y0,K,gon,water,tint,gain,rain,xx,yy)
    if rain>0:
        haze=np.array([.115,.15,.18],np.float32); dd=np.clip(1-(V-600)/480,0,1)[...,None]*.55*rain; im=im*(1-dd*.75)+haze*dd
        ly=np.zeros((H,W),np.uint8)
        for x,y,o,sp_ in drops:
            if o>rain: continue
            Y=((y+t*1.35*sp_)%1.1-.05)*H; X=(x*W+Y*.045)%W; ln=16+20*sp_; cv2.line(ly,(int(X*8),int(Y*8)),(int((X+ln*.045)*8),int((Y+ln)*8)),int(70*sp_),1,cv2.LINE_AA,3)
        r2=np.zeros((H,W),np.uint8)
        for x,y,o,sp_ in rip:
            c=t*sp_/1.3+o*7; n=int(c); fr=c-n; h1=((x*7919+n*.6180339)%1); h2=((y*104729+n*.7548776)%1)
            if o>rain: continue
            vv=640+440*h2**1.3; dq=(vv-600)/500; cv2.ellipse(r2,(int((X0+(-100+1700*h1)*K)*8),int((Y0+vv*K)*8)),(int((1+16*fr)*dq*8+6),int((1+16*fr)*dq*.30*8+3)),0,0,360,int(120*(1-fr)),1,cv2.LINE_AA,3)
        im=im+(cv2.GaussianBlur(ly,(0,0),.7)[...,None]/255.)*np.array([.55,.68,.8],np.float32)*.5+(r2[...,None]/255.)*water[...,None]*np.array([.6,.7,.78],np.float32)*.35
    return np.clip(im,0,1),tint*gain
vig=(1-.42*np.clip((((xx/W-.5)*2)**2*.8+((yy/H-.5)*2)**2*.7)/1.5,0,1)**1.4)[...,None]
fx,fy=None,None
CPX=(1128/1280*W,476/720*H)
def frame(t):
    out,ti=outside(t); aio=1-sm(196,214,t)+sm(748,790,t); aio=float(np.clip(aio,0,1))
    fl=1+.05*np.sin(t*7.3)+.035*np.sin(t*11.9+1)+.03*np.sin(t*4.1+2)+.02*np.sin(t*17.7); cand=1.0*fl*(1-.45*sm(560,760,t))
    ni=lerp(t,KT,[.95,.62,.62,.58,.38,.34,.42,.72]); col=ti/ti.max()*np.array([.95,.97,1.0],np.float32)
    def comp(w):
        r=RGB[w]['sky']*col*ni*.62+RGB[w]['candle']*np.array([1,.94,.86],np.float32)*cand*1.25+RGB[w]['fill']*np.array([.6,.74,1],np.float32)*(.20+.18*ni)
        if w=='A': pass
        d=(1-np.exp(-r*1.75))**(1/2.15); return d*AL[w]+out*(1-AL[w])
    x=comp('A')*aio+comp('E')*(1-aio) if 0<aio<1 else comp('A' if aio>=1 else 'E')
    # flame + halo
    cx_,cy_=CPX; dx=xx-cx_-1.6*np.sin(t*2.3)*np.clip((cy_-yy)/20,0,1); dy=yy-cy_; hh=17*(1+.06*np.sin(t*8.1)); v=np.clip((cy_+6-yy)/hh/1.35,0,1); fw=np.maximum(5.0*np.sin(np.pi*np.clip(v,0,1)**.72),.01); body=np.clip(1.25-np.abs(dx)/fw,0,1)*((v>0)&(v<1)); r2_=dx*dx+(dy+8)**2
    x=x+body[...,None]*np.array([1.0,.74,.34],np.float32)*1.1+(np.exp(-r2_/900)*.32+np.exp(-r2_/14000)*.10)[...,None]*np.array([1,.52,.18],np.float32)*fl
    s4=cv2.resize(x,(W//8,H//8),interpolation=cv2.INTER_AREA); bl=cv2.GaussianBlur(np.clip(s4-.5,0,1),(0,0),7); x=x+cv2.resize(bl,(W,H))*.35
    x=x*vig
    # very slow push in
    z=1+.055*(t/DUR); Mx=np.float32([[z,0,(1-z)*W*.5],[0,z,(1-z)*H*.50]]); x=cv2.warpAffine(x,Mx,(W,H),flags=cv2.INTER_LINEAR)
    x=boats.caption(x,t)
    g=np.random.default_rng(int(t*FPS)).normal(0,1,(H//2,W//2)).astype(np.float32); x=x+cv2.resize(g,(W,H))[...,None]*.0075
    f=min(1,t/5.)*min(1,(DUR-t)/14.); return (np.clip(x*f,0,1)*255+.5).astype(np.uint8)
