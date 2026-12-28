"""Paris, the love story: pictures for the approved plain text. python3 assemble3.py A B out.mp4  |  still T.."""
from love import *; import assemble2 as A2; from cards import facts_card,end_card
Q=json.load(open(SES+'/tl2.json')); S=Q['S']; CC=Q['C']; END=Q['END']; LU=Q['LUCIE']; subs=json.load(open(SES+'/subs.json')); T0={k:round(v*24) for k,v in S.items()}; N=round(END*24); NM=list(S)
PLAN=round(subs[[s['en'] for s in subs].index('They had planned')]['start']*24)-2; ALONE=round(CC['alone']*24)-1; DAWN=round(subs[[s['en'] for s in subs].index('and they danced under the tower')]['end']*24)-26; RED=CC['redraw']
FACTS=[('1889','Built for a world fair,|with a 20-year permit','Yirmi yıllık izinle yapıldı'),('1909','Army radio station built|under the lawn','Çimlerin altına telsiz istasyonu kuruldu'),('1910','Paris lets the tower stay|for 70 more years','Paris yetmiş yıl daha izin verdi')]
SPOT=('SEE IT YOURSELF','Champ de Mars, Paris. After dark the tower|sparkles for 5 minutes, every hour on the hour.','Hava kararınca her saat başı 5 dakika parlar.')
ez=lambda x:float(ss(np.clip(x,0,1)))
def zoom(im,z,cx=.5,cy=.5):
    if abs(z-1)<1e-4: return im
    return cv2.warpAffine(im,np.float32([[z,0,W*cx*(1-z)],[0,z,H*cy*(1-z)]]),(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
def keyed(T):
    """soft key light: eased edges, never fully dark, so it blinks without strobing"""
    v=0
    for a,b,_ in LU: v=max(v,ez((T-a+.03)/.06)*ez((b+.07-T)/.09))
    return v
def work(T):
    """his hand on the key while he works"""
    x=(T*1.35)%1; return ez(np.sin(2*np.pi*T*3.1)*2)*(1 if (T*.7)%1<.62 else 0)
def two(t,yaw,dawn):
    """the couple small, the whole tower above them, first light in the sky"""
    c=cams('far'); im=P('far').copy(); im=moonhaze(im,(540,1330),620,95+45*dawn); im=im+dawn*np.array([20,34,44],np.float32)*np.clip((np.arange(H)[:,None,None]-300)/1100.,0,1)
    m,w=ACT(); y=-319.5; im=shadow(im,c,0,y,.6,.5); L=[(V@rot(Z,yaw).T+np.array([0,y,0]),F) for V,F in waltz(m,w,t)]; im=lamp(im,.42,(539,455)); im=draw(im,L,c,[((.5,1,.4),WARM,1.4),((-.6,.8,.5),(70,140,220),1.4)],base=(20,15,13)); return sn(np.clip(im,0,255).astype(np.uint8),t,.75*(1-.5*dawn))
def R3(n,f): return S3(n,float(np.clip(f,0,(A2._s[n].F if n in A2._s else S3(n,0) is not None and A2._s[n].F))))
def picture(n):
    T=n/24; k=max(x for x in NM if T0[x]<=n) if 0 else [x for x in NM if T0[x]<=n][-1]; f=n-T0[k]; L=(T0[NM[NM.index(k)+1]] if k!='card' else N)-T0[k]; u=f/max(1,L-1); past=k in('lucie','section','midnight','blink','waltz'); y=1300; yy=y
    if k=='tower': im=sn(R3('1',f-3),T,.6)
    elif k=='permit':
        v=CC['vanish']
        im=expo(f/24) if T<v-.10 else vanish(ez((T-v-.15)/2.1),T,.862-.010*(T-v)); past=True
    elif k=='door': im=R3('4',105-(L-1)+f)
    elif k=='lucie': im=zoom(lucie_scene(T,.10,look=18*(1-ez((T-S[k]-.5)/1.3)),up=.15+.35*ez((T-S[k]-1.)/1.5),heart=0),1.05-.05*u,.5,.75); y=1175
    elif k=='section':
        y=1022
        if PLAN<=n<ALONE: v=(n-PLAN)/(ALONE-PLAN); im=zoom(lucie_scene(T,.10,look=-10+14*v,up=.55-.5*ez(v*1.4),heart=.2),1.14+.03*v,.5,.86); y=1175
        else: im=zoom(section_scene(T,work(T),.14,look=0,up=.1,heart=0),1+.022*(T-S[k])/10,.5,.62)
    elif k=='midnight': y=1022; w=(T-S[k]-1.0)/(S['blink']+.30-S[k]-1.0); im=zoom(section_scene(T,1. if w>0 else .0,.14,wire=w,look=0,up=.1+.4*ez(w),heart=0),1.022+.006*u,.5,.62)
    elif k=='blink': im=zoom(lucie_scene(T,.16+.84*keyed(T)*.8 if T<LU[-1][1]+.1 else .16+.5*ez((T-LU[-1][1]-.1)/.6),look=0,up=.4+.6*ez((T-S[k])/1.1),heart=ez((T-LU[-1][1]+.1)/.8)),1+.05*u,.5,.75); y=1175
    elif k=='waltz':
        t=T-S[k]
        if n<DAWN: im=zoom(dance_scene(t*1.05+.4,88+13*t),1.0+.045*t/5,.5,.70); y=770
        else: im=two(t*1.05+.4,20+13*t,ez((n-DAWN)/(T0['saved']-DAWN))); y=1010
    elif k=='saved': past=True; im=guard(f/24) if T<RED-.05 else vanish(1-ez((T-RED-.05)/2.3),T,.862-.008*(T-RED),True)
    elif k=='today':
        im=R3('10',f); q=A2._s['10'].proj(np.array([(0,0,318.)],np.float32),A2._s['10'].cam[int(min(f,A2._s['10'].F))],W,H)[0]; b=ez((T-S[k]-.2)/.9)*(.55+.12*np.sin(T*1.7)); im=glow(im.astype(np.float32),q[0],max(12,q[1]),170,(.62,.86,1.0),300*b); im=np.clip(im,0,255).astype(np.uint8); im=sn(zoom(im,1+.0004*f,.5,.6),T,.75)
    elif k=='mark': im=R3('11',28+f)
    elif k=='true': im=C('tbg',lambda:duot(zoom(moonhaze(P('far'),(540,1330),620,95),1.12,.5,.35))).copy(); im=sn(im,T,.45)
    else: im=sn(zoom(R3('3',f),1+.0003*f,.5,.62),T,.7)
    if k=='saved' or (k=='permit' and T>=CC['vanish']-.10): im=(im*.80).astype(np.uint8)
    if k in('lucie','section','midnight','blink','waltz'): im=duot(im)
    out=look(im,past or k=='true',grain=4.5,seed=n)
    if k=='true': out=facts_card(out,u*L/(24*7.),FACTS,SPOT,'Émile, Lucie and their light are imagined.')
    if k=='card': out=end_card(out,u)
    for x,col,b,a in ((T0['lucie'],(150,215,255),7,13),(T0['saved'],(200,225,245),6,10),(T0['today'],(240,225,190),5,11)):   # light through the door
        d=n-x; w=0
        if -b<=d<0: w=((d+b)/b)**2
        elif 0<=d<a: w=(1-d/a)**2
        if w: out=np.clip(out*(1-w*.86)+np.array(col,np.float32)*w*.86,0,255).astype(np.uint8)
    for x in (PLAN,ALONE,DAWN,T0['mark'],T0['true'],T0['card'],T0['blink']):      # soft edge
        if x-3<=n<x+3: out=(out*(1-.35*(1-abs(n-x+.5)/3.5))).astype(np.uint8)
    return out,y,k
def titles(out,n,y,k):
    k_=k
    T=n/24; ov=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(ov); hit=[False]
    for s in subs:
        if s['start']<=T<s['end']:
            al=int(255*min(1,(T-s['start'])/.12+.15)); f=fI(62)
            while f.getlength(s['en'])>(W-270 if y==1022 else W-150): f=fI(f.size-2)
            f2=fI(44,'SemiBold')
            while f2.getlength(s['tr'])>W-150: f2=fI(f2.size-2)
            ctext(d,y,s['en'],f,(255,255,255),al=al); ctext(d,y+88,s['tr'],f2,(255,240,212) if k in('permit','saved') else (255,214,150),al=al); hit[0]=True
    def tag(a,b,big,small,y=150):
        k=fade(T,a,b)
        if k>0: hit[0]=True; al=int(255*k); f=fit(big,AN,W-300,230); bb=f.getbbox(big); ctext(d,y-bb[1],big,f,CR,al=al); small and ctext(d,y+bb[3]-bb[1]+30,small,fA(46),(255,240,212) if k_ in('permit','saved') else BR,sp=7,al=al)
    tag(.30,S['permit']-.12,'PARIS','THE EIFFEL TOWER'); tag(S['permit']+.10,CC['vanish']-.12,'1889','BUILT TO STAND 20 YEARS'); tag(CC['vanish']+.15,S['door']-.12,'1909','THE PERMIT RUNS OUT'); tag(S['lucie']+.45,S['section']-.10,'1909',"NEW YEAR'S EVE",120); tag(RED+.35,S['today']-.15,'1910','70 MORE YEARS'); 
    a0=LU[0][0]
    if k=='blink' and T>=a0:                                  # her name, letter by letter, as the light spells it
        hit[0]=True; x0=W/2-2*172; al=255*min(1,(S['waltz']-T)/.25)
        for c,(cd,ch) in enumerate(zip(['.-..','..-','-.-.','..','.'],'LUCIE')):
            ev=[e for e in LU if e[2]==c]; w=sum(16 if e=='.' else 38 for e in cd)+11*(len(cd)-1); x=x0+c*172-w/2
            for e,v in zip(cd,ev):
                q=16 if e=='.' else 38
                if T>=v[0]: d.rounded_rectangle((x,330,x+q,346),8,fill=(*BR,int(al*min(1,(T-v[0])/.08+.2))))
                x+=q+11
            q=ez((T-ev[-1][1])/.2)
            if q>0: g=fA(170); d.text((x0+c*172-g.getlength(ch)/2,90),ch,font=g,fill=(*CR,int(al*q)))
    for a,b,t in ((S['permit']+.05,CC['vanish']-.12,'Photochrom: 1890s, Library of Congress'),(CC['vanish'],S['door']-.08,'Photo: 1909-1919, Library of Congress'),(S['saved']+.1,RED-.08,'Photo: about 1914, Library of Congress'),(RED,S['today']-.08,'Photo: 1909-1919, Library of Congress')):
        q=fade(T,a,b,.1,.1)
        if q: hit[0]=True; ctext(d,1560,t,fI(28,'Medium'),(235,225,205),al=int(200*q))
    if not hit[0]: return out
    o=np.array(ov); a=o[...,3]; sm=cv2.resize(a,(W//4,H//4),interpolation=cv2.INTER_AREA); s=cv2.GaussianBlur(sm,(0,0),7); s=np.clip(s.astype(np.float32)*2.3,0,225); s=cv2.resize(s,(W,H))[...,None]/255.
    x=out.astype(np.float32)*(1-s*(.86 if k in('permit','saved') else .72)); al=a[...,None]/255.; return (x*(1-al)+o[...,2::-1]*al).astype(np.uint8)
def full(n): o,y,k=picture(n); return titles(o,n,y,k)
