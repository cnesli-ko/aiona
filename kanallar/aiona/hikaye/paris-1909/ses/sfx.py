"""Sound design: everything modelled (modal clicks, resonant rumble, voice-built murmur) and placed in a synthetic tiled-vault room."""
import sys; sys.path.insert(0,__import__('os').path.dirname(__file__))
import numpy as np, soundfile as sf, json
from scipy.signal import butter,sosfiltfilt,resample_poly
import scipy.ndimage as nd
from music import bar,filt,make_ir,rev,auto,B,SR,END,N,T
from vproc import whisper,norm
S={q['shot']:q['start'] for q in T}; rng=np.random.default_rng(1913)
tile=make_ir(2.3,.75,.012,5,2.8,er=[(.007,.5,-.6),(.013,.45,.6),(.021,.35,-.2),(.034,.25,.4)])
far=make_ir(3.2,.6,.035,9,3.2)
def bus(): return np.zeros((N+SR*4,2))
def put(b,x,t,g=1,pan=0):
    i=int(t*SR); x=x[:max(0,len(b)-i)]; th=(pan+1)*np.pi/4; b[i:i+len(x),0]+=x*g*np.cos(th)*1.2; b[i:i+len(x),1]+=x*g*np.sin(th)*1.2
def modal(fr,dec,am,L=.4,att=.0004):
    t=np.arange(int(L*SR))/SR; y=sum(a*np.sin(2*np.pi*f*t+rng.uniform(0,6))*np.exp(-t/d) for f,d,a in zip(fr,dec,am)); return y*(1-np.exp(-t/att))
def nz(L,lo,hi,seed=None): return filt(rng.standard_normal(int(L*SR)),lo,hi,2)
def env_nz(L,lo,hi,d,att=.001): x=nz(L,lo,hi); t=np.arange(len(x))/SR; return x*np.exp(-t/d)*(1-np.exp(-t/att))
near,wet,wetfar=bus(),bus(),bus()
# --- footsteps: heel (thump + click), then softer toe
def step(b,t,g,pan,hard=1.0):
    f=rng.uniform(.93,1.07)
    y=modal([92*f,168*f,410*f],[.030,.022,.012],[1,.6,.25*hard],.2)
    c=env_nz(.2,900,3800,.006)*.9*hard; y=y+c*1.0
    to=np.zeros(int(.3*SR)); to[:len(y)]+=y; k=int(rng.uniform(.085,.11)*SR); q=env_nz(.12,500,2600,.012,.003)*.35; to[k:k+len(q)]+=q
    put(b,to,t,g*rng.uniform(.85,1.1),pan)
def snow(b,t,g,pan):      # boot in fresh snow: soft thump and a crunch of many tiny grains
    x=np.zeros(int(.42*SR)); y=modal([70,120],[.03,.02],[1,.5],.2); x[:len(y)]+=y*.35
    for u in np.sort(rng.beta(1.6,2.4,90))*.30: i=int(u*SR); q=env_nz(.02,rng.uniform(700,1500),rng.uniform(3000,6500),.0025,.0004)*rng.uniform(.2,1); x[i:i+len(q)]+=q
    put(b,x,t,g,pan)
def wind(t0,t1,g,lo=180,hi=900):
    n=int((t1-t0)*SR); tt=np.arange(n)/SR; k=int(t0*SR)
    for c in (0,1):
        gu=nd.gaussian_filter1d(rng.standard_normal(n//480+2),70); gu=np.interp(np.arange(n)/480,np.arange(len(gu)),gu/gu.std()); lo_=nz(t1-t0+.01,lo,hi)[:n]; hi_=nz(t1-t0+.01,1200,2600)[:n]
        near[k:k+n,c]+=(lo_*(1+.35*gu)+hi_*.16*np.clip(.5+gu*.6,0,2))*g*np.minimum(1,np.minimum(tt/.4,(t1-t0-tt)/.25))
wind(0,S[3]+.5,.040); wind(S[4]-.1,S[5]+.1,.034); wind(S[7]-.05,S[8]+.1,.030); wind(S[8],S[9]+.1,.016); wind(S[10]-.1,S[12],.034)
for i in range(4): snow(wet,.25+i*.66+rng.normal(0,.015),.10,-.35+.1*i)
q=S[8]+.15; i=0
while q<S[9]-.1: snow(near,q+rng.normal(0,.02),.055 if i%3 else .085,-.15 if i%2 else .15); q+=bar[8,0][1]/3; i+=1
for i in range(3): snow(near,S[10]+.2+i*.7,.06,.1+.15*i)
# --- morse: 'AIONA' .- .. --- -. .-   (tone of a 1909 musical spark, slightly rough)
U=.078
def morse(word,t0,g,b=near,pan=0,f0=680):
    C=dict(A='.-',I='..',O='---',N='-.'); t=t0; ev=[]
    for ch in word:
        for e in C[ch]:
            d=U*(1 if e=='.' else 3); n=int((d+.03)*SR); q=np.arange(n)/SR; en=np.clip(q/.004,0,1)*np.clip((d-q)/.008+1,0,1)
            y=(np.sin(2*np.pi*f0*q)+.35*np.sin(2*np.pi*2*f0*q+.4)+.16*np.sin(2*np.pi*3*f0*q))*(1+.12*rng.standard_normal(n)); put(b,y*en,t,g,pan); ev.append([round(t,3),round(t+d,3)]); t+=d+U
        t+=2*U
    return ev
Q=json.load(open(B+'tl2.json'))
for a,b,_ in Q['LUCIE']:
    n=int((b-a+.03)*SR); q=np.arange(n)/SR; en=np.clip(q/.004,0,1)*np.clip((b-a-q)/.008+1,0,1); y=(np.sin(2*np.pi*680*q)+.3*np.sin(2*np.pi*1360*q+.4)+.12*np.sin(2*np.pi*2040*q))*en; put(near,y,a,.024); put(wet,y,a,.036)
    put(near,modal([900,2300],[.006,.004],[1,.5],.05),a,.03)      # the key under his hand
# --- key in lock
KT=S[4]-1.16
def metal(g,sc=1,d=1): return g*modal(np.array([1830,2740,3910,5230,6870,8450])*sc*rng.uniform(.97,1.03,6),np.array([.05,.038,.028,.02,.012,.008])*d,[.7,1,.8,.55,.35,.2],.35)
for i,dt in enumerate([0,.045,.083,.128,.166]):                                                  # pins ride the bitting
    put(near,metal(.030+.006*i,rng.uniform(.95,1.2),.35),KT+dt,1,.05); put(near,env_nz(.03,2500,7000,.004)*.05,KT+dt,1,.05)
L=int(.24*SR); scr=nz(.24,1400,5200)*np.hanning(L)*(.6+.4*np.sin(2*np.pi*38*np.arange(L)/SR)); put(near,scr*.028,KT+.02)
L=int(.30*SR); cr=np.zeros(L); 
for u in np.sort(rng.uniform(0,.28,26)): i=int(u*SR); m=modal([720,1240,2100],[.004,.003,.003],[1,.7,.4],.02)*rng.uniform(.3,1); cr[i:i+len(m)]+=m[:L-i]
put(near,cr*.03,KT+.27)                                                                             # turning friction
bolt=metal(.12,.62,.9); bolt[:int(.2*SR)]+=modal([118,240,530],[.04,.03,.015],[1,.7,.4],.2)*.22
put(near,bolt,KT+.60); put(wet,bolt,KT+.60,.45); put(near,metal(.05,.8,.6),KT+.665)
# --- the door: air rushes in, crosses the cut, opens into 1968
t=np.arange(int(2.3*SR))/SR; pk=S[4]-(KT+.62); e=np.where(t<pk,(t/pk)**2.4,np.exp(-(t-pk)/.42)); air=np.zeros((len(t),2))
for lo,hi,c,w in [(90,260,.15,.5),(260,700,.35,.35),(700,1700,.6,.16),(1700,4200,.85,.05)]:
    k=np.exp(-.5*((e**.6-c)/.42)**2)
    for ch in (0,1): air[:,ch]+=nz(2.3,lo,hi)[:len(t)]*k*w*(1+.18*np.sin(2*np.pi*(2.3+.4*ch)*t+ch))/np.sqrt((hi-lo)/900)
a=int((KT+.62)*SR); near[a:a+len(t)]+=air*e[:,None]*.23; wet[a:a+len(t)]+=air*e[:,None]*.12
put(near,modal([48,71,96],[.42,.28,.18],[1,.55,.25],1.6,.02)*.16,S[4]-.02); put(wet,modal([135,262,415],[.06,.05,.03],[1,.6,.3],.4,.002)*.10,S[4]-.01)
# --- the radio room: transformer hum, sparks in the headphones, sea of static
def seg(t0,t1,x,g,b=near):
    k=int(t0*SR); n=len(x); q=np.arange(n)/SR; b[k:k+n]+=(x*g*np.clip(q/.25,0,1)*np.clip((n/SR-q)/.25,0,1))[:,None]
for t0,t1,g in [(S[5],S[7]+.05,.011)]:
    q=np.arange(int((t1-t0)*SR))/SR; seg(t0,t1,sum(a*np.sin(2*np.pi*f*q+f) for f,a in [(42,.5),(84,1),(126,.4),(168,.55),(252,.25),(336,.18),(504,.08)])*(1+.1*np.sin(2*np.pi*.7*q)),g)
L6=S[7]+.3-(S[6]+1.0)
for k in range(34):
    u=(k/34)**.85*L6; put(near if k%2 else wet,modal(np.array([1500,2600,4100])*(1+1.1*u/L6)*rng.uniform(.97,1.03),[.02,.013,.008],[1,.6,.3],.1)+env_nz(.1,1800,7000,.005)*.6,S[6]+1.0+u,.030*(1-.4*u/L6),rng.uniform(-.3,.3))
# --- midnight bells of the city, New Year's Eve
def bell(f,L=5): return modal(f*np.array([.5,1,1.19,1.5,2,2.52,3.01,4.1]),np.array([2.2,1.6,1.1,.9,.8,.4,.3,.16]),[.5,1,.55,.35,.6,.25,.2,.1],L,.003)
for i in range(5): put(wetfar,bell(233),S[6]-.30+i*1.42,.032,-.5)
for i in range(5): put(wetfar,bell(311+3*(i%2),4),S[6]+.5+i*.95,.010,.6)
def breath(L,up,g):
    n=int(L*SR); x=sum(nz(L,lo,hi)[:n]*q for lo,hi,q in [(350,800,.35),(1100,1900,.8),(2500,3600,.6),(4200,6500,.16)]); t=np.linspace(0,1,n); e=(t**1.3*(1-t)**.55 if up else t**.35*(1-t)**1.6); return x/x.std()*e/e.max()*g
put(near,breath(.5,True,.011),S[10]+.12)
import voices; eng=voices.engine()
# --- human murmur built from many overlapping voices far down the hall (words never resolvable)
lines=[x for v in voices.TXT.values() for x,_ in v if 'name' not in x and 'Aiona' not in x and 'born' not in x]; mur=bus()
clips=[np.array(eng.generate(lines[int(rng.integers(len(lines)))],sid=int(s),speed=float(rng.uniform(.85,1.15))).samples) for s in [0,1,4,5,7,8,11,12,13,14,15,16,17,18,20,21,24,25,26,27]]
clips=[resample_poly(c,2,1)/abs(c).max() for c in clips]
for k in range(210):
    c=clips[int(rng.integers(len(clips)))]; f=rng.uniform(.9,1.1); c=np.interp(np.arange(0,len(c),f),np.arange(len(c)),c); put(mur,c,rng.uniform(0,END+1),rng.uniform(.2,1)*.03,rng.uniform(-.9,.9))
mur=filt(mur,180,1500,2); mur=rev(mur,far)[:N]; mur/=np.sqrt((mur**2).mean())
# room tone: air + building hum, slowly breathing
rt=np.zeros((N,2))
for lo,hi,g in [(40,110,1),(110,300,.55),(300,900,.22),(900,2600,.07)]:
    for c in (0,1): x=filt(rng.standard_normal(N),lo,hi,2); rt[:,c]+=x/x.std()*g*(1+.25*np.sin(2*np.pi*rng.uniform(.05,.13)*np.arange(N)/SR+c))
rt/=np.sqrt((rt**2).mean())
mur*=auto([(0,-56),(S[3],-60),(S[4],-62),(S[8]-.2,-62),(S[8]+.3,-54),(S[9],-64),(END,-70)])
rt*=auto([(0,-52),(S[5]-.1,-50),(S[5],-45),(S[7],-47),(S[8],-52),(S[10],-54),(END-1,-54),(END,-75)])
out=near[:N]+rev(wet[:N]*.32,tile)+rev(wetfar[:N]*1.1,far)+mur+rt
out=filt(out,28); out*=auto([(0,0),(END-.6,0),(END-.02,-45)])
sf.write(B+'sfx_raw.wav',out,SR,subtype='FLOAT')
db=lambda x:round(20*np.log10(np.sqrt((x**2).mean())+1e-9),1)
print('peak',abs(out).max()); print({q['shot']:db(out[int(q['start']*SR):int(q['end']*SR)]) for q in T})
