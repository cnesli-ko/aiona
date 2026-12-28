"""drawn boats that pass on the canal through the night, and the short captions. All original line work, in metres, side view."""
import numpy as np, cv2, math, pathlib
from PIL import Image, ImageDraw, ImageFont
sm=lambda a,b,t:(lambda x:x*x*(3-2*x))(float(np.clip((t-a)/(b-a),0,1)))
# t0,t1, kind, path [(U,V) start -> end in photo units], lantern
TRIPS=[(26,128,'couple',(-190,742),(1560,668),1.),(168,262,'fisher',(1520,662),(150,664),.9),(292,402,'felze',(-190,735),(1560,672),1.),(446,560,'barge',(1540,690),(-200,770),1.),(600,690,'fisher',(-120,690),(1540,655),1.),(735,828,'market',(1540,672),(-180,745),.55)]
CAPS=[(9,'Venice, the 1890s. The day is ending on the Grand Canal.'),(62,'The canal bends through the city like a reversed S, 3.8 kilometres long.'),(136,'The lit palace is Palazzo Cavalli-Franchetti, from the 15th century.'),(205,'A fisherman rows home with his lantern lit.'),(272,'Until the 19th century, only the Rialto Bridge crossed this water.'),(345,'A gondola is about 11 metres long, and made of 280 pieces.'),(424,'Rain is coming in from the lagoon.'),(505,'The canal is about 5 metres deep. A barge crosses it slowly in the rain.'),(585,'The far domes are Santa Maria della Salute, begun in 1631.'),(660,'Every 21 November, Venetians still walk there to give thanks.'),(722,'The rain has stopped. The first light is close.'),(778,'The first boats of the morning head for the market.')]
def curve(P,n=10):
    P=np.array(P,float); Q=np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]]); o=[]
    for i in range(1,len(Q)-2):
        for u in np.linspace(0,1,n,endpoint=False): a,b,c,d=Q[i-1:i+3]; o.append(.5*(2*b+(c-a)*u+(2*a-5*b+4*c-d)*u*u+(3*b-a-3*c+d)*u**3))
    return np.array(o+[P[-1]])
class Pen:
    def __init__(s,w,h,k,ox,oy): s.m=np.zeros((h,w),np.uint8); s.k=k; s.o=np.array([ox,oy])
    def q(s,P): P=np.atleast_2d(np.array(P,float)); return np.int32((P*[1,-1]*s.k+s.o)*16)
    def poly(s,P): cv2.fillPoly(s.m,[s.q(P)],255,cv2.LINE_AA,4)
    def line(s,P,w): cv2.polylines(s.m,[s.q(P)],False,255,max(1,round(w*s.k)),cv2.LINE_AA,4)
    def dot(s,p,r): x=s.q(p)[0]; cv2.circle(s.m,(int(x[0]),int(x[1])),int(r*s.k*16),255,-1,cv2.LINE_AA,4)
def rower(p,x,y,ph,hat=True):
    """a man standing at the stern; the whole body leans into every stroke"""
    l=.16*math.sin(ph); hp=(x+.10*math.sin(ph),y+.86); sh=(x+.16+l*1.6,y+1.38); hd=(sh[0]+.07,y+1.62)
    p.line([(x-.22,y),(x-.08,y+.45),hp],.15); p.line([(x+.32,y),(x+.26+.05*l,y+.45),hp],.15); p.poly(curve([(hp[0]-.13,hp[1]-.06),(sh[0]-.17,sh[1]),(sh[0]+.02,sh[1]+.09),(sh[0]+.17,sh[1]-.04),(hp[0]+.14,hp[1]-.06)])); p.dot(hd,.115)
    if hat: p.line([(hd[0]-.21,hd[1]+.05),(hd[0]+.21,hd[1]+.07)],.045); p.poly([(hd[0]-.11,hd[1]+.05),(hd[0]-.10,hd[1]+.17),(hd[0]+.10,hd[1]+.18),(hd[0]+.11,hd[1]+.06)])
    h=(x+.62+.24*math.sin(ph),y+1.10+.05*math.cos(ph)); p.line([sh,(sh[0]+.22,sh[1]-.22),h],.09); fork=(x+.75,y+.55); d=np.array(fork)-h; d/=np.linalg.norm(d); e=np.array(fork)+d*(1.9)+np.array([-.75*math.cos(ph),.10*max(0,math.sin(ph))]); p.line([(h[0]-.25*d[0],h[1]-.25*d[1]),fork,e],.05)
def sitter(p,x,y,hat,lean=0): 
    p.poly(curve([(x-.24,y),(x-.19+lean,y+.45),(x+lean,y+.60),(x+.19+lean,y+.42),(x+.30,y)])); p.dot((x+.02+lean*1.3,y+.75),.115)
    if hat: p.line([(x-.24+lean,y+.80),(x+.28+lean,y+.84)],.06); p.poly([(x-.11+lean,y+.8),(x-.06+lean,y+.95),(x+.11+lean,y+.95),(x+.14+lean,y+.82)])
def boat(kind,k,ph,t):
    """silhouette mask, lantern position (px), origin at the waterline centre"""
    w,h=int(15*k),int(4.6*k); p=Pen(w,h,k,w/2,h*.80)
    if kind in('couple','felze'):
        p.poly(np.vstack([curve([(-5.6,1.35),(-4.9,.98),(-3,.60),(0,.42),(3,.55),(4.7,.95),(5.35,1.45)]),curve([(5.35,.85),(4.4,.22),(3,-.10),(0,-.16),(-3,-.10),(-4.7,.42),(-5.6,1.20)])]))
        p.poly([(5.25,.75),(5.32,1.75),(5.50,1.92),(5.72,1.78),(5.52,1.6),(5.50,.95)]); [p.line([(5.45,z),(5.72,z)],.05) for z in(1.02,1.15,1.28,1.41)]; rower(p,-3.6,.62,ph); la=(3.9,1.35)
        if kind=='couple': sitter(p,.25,.38,True,.03); sitter(p,.72,.38,False,-.06)
        else: p.poly(curve([(-1.0,.35),(-.95,1.25),(-.55,1.62),(.35,1.62),(.85,1.25),(.95,.35)])); 
    elif kind=='fisher':
        p.poly(np.vstack([curve([(-3.6,.75),(-2,.42),(0,.34),(2,.45),(3.7,.95)]),curve([(3.5,.5),(2.2,-.05),(0,-.12),(-2.4,-.05),(-3.6,.55)])])); rower(p,-1.9,.40,ph); p.poly(curve([(.7,.3),(.8,.75),(1.2,.85),(1.6,.7),(1.7,.3)])); la=(2.9,1.55); p.line([(2.8,.6),(2.9,1.75)],.05)
    else:
        p.poly(np.vstack([curve([(-6.2,1.15),(-4,.72),(0,.60),(4,.75),(6.3,1.45)]),curve([(6.1,.9),(4.6,-.05),(0,-.16),(-4.6,-.05),(-6.2,.8)])])); rower(p,-4.4,.72,ph); la=(5.2,2.0); p.line([(5.1,1.0),(5.2,2.15)],.06)
        if kind=='barge': rower(p,3.0,.66,ph+.4); p.poly(curve([(-2.8,.55),(-2.4,1.25),(-1.2,1.42),(.4,1.38),(1.5,1.2),(1.9,.55)]))
        else:
            for x,r in((-2.3,.30),(-1.6,.34),(-.85,.3),(-.1,.36),(.7,.3),(1.4,.33)): p.poly(curve([(x-r,.6),(x-r*1.05,.95),(x,1.02+r*.6),(x+r*1.05,.95),(x+r,.6)]))
            sitter(p,2.6,.62,True)
    return p.m,((la[0]*k+w/2),(h*.80-la[1]*k)),h*.80
def draw(im,t,X0,Y0,K,gon,water,tint,gain,rain,xx,yy):
    H,W=im.shape[:2]
    for i,(a,b,kind,A,B,la) in enumerate(TRIPS):
        if not a<t<b: continue
        u=(t-a)/(b-a); U=A[0]+(B[0]-A[0])*u; V=A[1]+(B[1]-A[1])*u; k=.30*(V-598)*K; ph=t*2*math.pi/(3.1+.25*i); U+=.10*math.sin(ph)*(1 if B[0]>A[0] else -1)*k; m,(lx,ly),wl=boat(kind,k*3,ph,t)
        if B[0]<A[0]: m=m[:,::-1].copy(); lx=m.shape[1]-lx
        ro=math.degrees(.010*math.sin(t*.8+i)); h,w=m.shape; px=X0+U*K; py=Y0+V*K+.025*k*math.sin(t*.9+i); M=cv2.getRotationMatrix2D((w/2,wl),ro,1/3.); M[0,2]+=px-w/2; M[1,2]+=py-wl
        big=cv2.warpAffine(cv2.GaussianBlur(m,(0,0),1.3),M,(W,H),flags=cv2.INTER_LINEAR).astype(np.float32)/255; vis=1-gon
        # reflection: mirrored at the waterline, broken by the ripples
        dist=yy-py; mx=xx+(1.1+dist*.05)*np.sin(yy*(2.4/(.6+.02*k))+t*1.7+i)*1.2; rf=cv2.remap(big,mx,(2*py-yy).astype(np.float32),cv2.INTER_LINEAR)*(dist>0)*np.clip(1-dist/(2.6*k),0,1)*water*.62
        im=im*(1-rf[...,None])+rf[...,None]*im*.30
        dark=(np.array([.052,.046,.050],np.float32)*tint*gain*1.15); al=(big*vis*(1-.18*rain))[...,None]; im=im*(1-al)+dark*al
        # wake: two thin lines of light behind the hull
        d=1 if B[0]>A[0] else -1; s=(px-xx)*d; wk=np.exp(-((yy-py-.10*k-s*.020)/(.045*k+.6))**2)*np.clip(s/(3*k),0,1)*np.exp(-np.clip(s,0,None)/(9*k))*water; im=im+wk[...,None]*np.array([.30,.33,.34],np.float32)*tint*gain*.42
        if la:
            L=M@np.array([lx,ly,1]); f=la*(.92+.08*math.sin(t*6.1+i)*math.sin(t*2.3)); r2=(xx-L[0])**2+(yy-L[1])**2; g=(np.exp(-r2/(.10*k)**2)*1.25+np.exp(-r2/(.55*k)**2)*.38+np.exp(-r2/(2.2*k)**2)*.10)*vis
            sx=(xx-L[0]+np.sin(yy*.55+t*2.1)*1.5)/(.16*k+dist*.06+1); st=np.exp(-sx*sx)*(dist>0)*np.exp(-np.clip(dist,0,None)/(1.9*k))*water*(.60+.40*np.sin(yy*1.15-t*2.6)); im=im+((g+st*.40)*f)[...,None]*np.array([1.0,.62,.24],np.float32)
    return im
F=lambda s:ImageFont.truetype(str(pathlib.Path(__file__).resolve().parents[2]/'yazi/Inter-Medium.otf'),s); _c={}
def caption(x,t):
    """one quiet line on the wall above the window"""
    H,W=x.shape[:2]
    for i,(a,s) in enumerate(CAPS):
        k=sm(a,a+2.2,t)*(1-sm(a+10,a+12.5,t))
        if k<=0: continue
        if i not in _c:
            im=Image.new('L',(W,96),0); d=ImageDraw.Draw(im); f=F(33); d.text(((W-f.getlength(s))/2,20),s,font=f,fill=255); m=np.array(im); _c.clear(); _c[i]=(m.astype(np.float32)/255,np.clip(cv2.GaussianBlur(m,(0,0),9).astype(np.float32)/255*1.6,0,1))
        m,sh=_c[i]; y=0; r=x[y:y+96]; r=r*(1-sh[...,None]*.45*k); x[y:y+96]=r*(1-m[...,None]*.86*k)+m[...,None]*.86*k*np.array([.93,.86,.74],np.float32)
    return x
