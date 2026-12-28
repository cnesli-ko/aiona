"""Voice treatment (Aiona, Ruth ageing, Danny whisper), then timeline.json + subs.json + dry voice placement."""
import numpy as np, soundfile as sf, json, glob, os, pyworld as pw
from scipy.signal import butter,sosfiltfilt,sosfilt,resample_poly,lfilter
import scipy.ndimage as nd
B=os.environ['SES_CIKTI']+'/'; SR=48000; rng=np.random.default_rng(7)
def bp(x,lo=None,hi=None,o=2):
    if lo: x=sosfiltfilt(butter(o,lo,'high',fs=SR,output='sos'),x)
    if hi: x=sosfiltfilt(butter(o,hi,'low',fs=SR,output='sos'),x)
    return x
def env(x,ms=12): return np.sqrt(np.maximum(nd.uniform_filter1d(x**2,int(SR*ms/1000)),1e-12))
def shelf(x,f,db,kind):   # gentle parallel shelf
    y=bp(x,lo=f,o=1) if kind=='hi' else bp(x,hi=f,o=1); return x+(10**(db/20)-1)*y
def load(n):
    x,sr=sf.read(B+f'lines/raw/{n}.wav'); return resample_poly(x,SR,sr)
def comp(x,thr=-20,ratio=2.5):
    e=20*np.log10(env(x,25)); g=-np.maximum(0,e-thr)*(1-1/ratio); return x*10**(nd.gaussian_filter1d(g,SR*.012)/20)
def norm(x,db=-20):
    e=env(x,50); a=e>e.max()*.12; return x*10**(db/20)/np.sqrt(np.mean(x[a]**2))
def deess(x):
    s=bp(x,lo=5500); r=env(s,6)/(env(x,30)+1e-4); return x-s*np.clip((nd.uniform_filter1d(r,480)-.55),0,.45)
def breathy(x,amt,lo=2200,hi=9000):
    n=bp(rng.standard_normal(len(x)),lo,hi); return x+amt*n*env(bp(x,hi=4000),18)
def fade(x,a=.008,b=.05):
    x=x.copy();n=int(a*SR);x[:n]*=np.linspace(0,1,n)**2;n=int(b*SR);x[-n:]*=np.linspace(1,0,n)**2;return x
def aiona(x,soft=False):
    x=bp(x,lo=75); x=shelf(x,220,2,'lo'); x=shelf(x,3500,2 if not soft else 3.5,'hi')
    if soft: x=breathy(x,.04)
    return fade(norm(deess(comp(norm(x),-19 if not soft else -22,2.2 if not soft else 3))))
def ruth(x):
    # tape-style slow-down lowers pitch+formants with no vocoder artefacts; the rate wobbles = age tremor
    r=.90; n=int(len(x)/r); t=np.arange(n)/SR
    drift=nd.gaussian_filter1d(rng.standard_normal(n//480+3),12); drift=np.interp(np.arange(n)/480,np.arange(len(drift)),drift/drift.std())
    trem=np.sin(2*np.pi*5.1*t+.8*drift)*(.6+.4*np.clip(drift,-1,1))
    rate=r*(1+.0075*trem+.006*drift); pos=np.cumsum(rate); pos=pos*(len(x)-2)/pos[-1]
    y=nd.map_coordinates(x,[pos],order=3); y*=1+.07*trem
    y=breathy(bp(y,lo=75),.05,1800,7000); y=shelf(y,3000,2.5,'hi'); y=shelf(y,250,1,'lo')
    return fade(norm(deess(comp(norm(y),-20,2.2))),b=.08)
def whisper(x):
    x16=resample_poly(x,1,2); fs=24000; x16=x16.astype(np.float64)
    f0,t=pw.harvest(x16,fs); sp=pw.cheaptrick(x16,f0,t,fs); n=sp.shape[1]; f=np.linspace(0,fs/2,n)
    out=np.empty_like(sp)
    for i in range(len(sp)):                      # whisper: formants rise ~8 % (more low down), glottal tilt gone
        out[i]=np.interp(f/(1+.12*np.exp(-f/1500)+.03),f,sp[i])
    tilt=(f**2/(f**2+500**2))*(1+(f/2200)**2)/(1+(f/6500)**4)
    e=out.sum(1); out*=tilt; e2=out.sum(1); g=(e/e.max())**.62/(e2/e2.max()+1e-9); out*=np.minimum(g,60)[:,None]   # flatten level
    nfft=(n-1)*2; hop=int(fs*.005); y=np.zeros(len(out)*hop+nfft); w=np.hanning(nfft//2); m=len(w)
    noise=rng.standard_normal(len(y)+nfft)
    out=nd.gaussian_filter1d(out,1.2,axis=0)
    for i in range(len(out)): # noise excited spectral envelope (zero-phase filter, OLA)
        S=np.fft.rfft(noise[i*hop:i*hop+m]*w,nfft)*np.sqrt(out[i]); y[i*hop:i*hop+nfft]+=np.fft.irfft(S*np.exp(-2j*np.pi*np.arange(n)*(nfft//4)/nfft),nfft)
    y=resample_poly(y,2,1)[int(SR*nfft/4/fs+SR*m/2/fs):]
    y=bp(y,lo=230,hi=9500); return fade(norm(comp(norm(y),-20,3)),.02,.09)

# shot: lead, line gaps, tail, (extra)
PLAN={1:('L1',.70,[],.45),2:('L2',.25,[.22],.30),3:('L3',.30,[.18],.55),4:('L4',.25,[],1.25),5:('L5',.95,[.25,.25],.35),
 6:('L6',.25,[.25],.40),7:('L7',4.10,[.55],.55),8:('L8',.25,[.28],.45),9:('L9',.75,[],.70),10:('L10',.95,[],1.0),11:(None,3.4,[],0)}
WHO=dict(A='AIONA',S='AIONA',E='EMILE')
def emile(x):
    x=bp(x,lo=85,hi=9500); x=shelf(x,180,1.5,'lo'); x=breathy(x,.03); return fade(norm(deess(comp(norm(x),-20,2.4))),b=.07)
if __name__=='__main__':
    import sys; sys.path.insert(0,B+'scripts'); from voices import TXT
    dry={}; t=0; TL=[]; place=[]
    for s,(k,lead,gaps,tail) in PLAN.items():
        st=t; t+=lead; lines=[]
        if k:
            for i,(x,w) in enumerate(TXT[k]):
                y=load(f'{k}_{i}'); y=emile(y) if w=='E' else aiona(y,w=='S')
                n=f'shot{s:02d}_{WHO[w].lower()}_{i+1}'; sf.write(B+f'lines/{n}.wav',y,SR); place.append((n,t)); d=len(y)/SR
                lines.append(dict(who=WHO[w],text=x.replace('Emile','Émile'),start=round(t,3),end=round(t+d,3)))
                t+=d+(gaps[i] if i<len(gaps) else 0)
        t+=tail; t=round(t*24)/24                 # frame-accurate cuts
        TL.append(dict(shot=s,start=round(st,4),end=round(t,4),lines=lines))
    json.dump(TL,open(B+'timeline.json','w'),indent=1,ensure_ascii=False); json.dump(place,open(B+'lines/place.json','w'))
    for q in TL: print(q['shot'],q['start'],q['end'],round(q['end']-q['start'],2),[(l['start'],l['end']) for l in q['lines']])
