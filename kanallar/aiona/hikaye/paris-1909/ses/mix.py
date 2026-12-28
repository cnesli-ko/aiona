import sys; sys.path.insert(0,__import__('os').path.dirname(__file__))
import numpy as np, soundfile as sf, json, pyloudnorm as pyln, subprocess
from scipy.signal import resample_poly
import scipy.ndimage as nd
from music import filt,make_ir,rev,auto,B,SR,END,N,T
S={q['shot']:q['start'] for q in T}
tile=make_ir(1.9,.7,.014,5,2.4,er=[(.007,.5,-.6),(.013,.45,.6),(.021,.35,-.2)]); plate=make_ir(1.2,.8,.02,21,1.6)
G=dict(aiona=1.0,emile=1.0)
dry=np.zeros((N,2)); sR=dry.copy(); sP=dry.copy(); key=np.zeros(N)
for n,t in json.load(open(B+'lines/place.json')):
    x,_=sf.read(B+f'lines/{n}.wav'); i=int(round(t*SR)); who=n.split('_')[1]; soft=n.startswith('shot10'); g=G[who]*(.88 if soft else 1)
    if who=='danny': x=filt(x,hi=2600)          # heard through the pier and the train: consonants gone
    x=x[:N-i]*g*(.62 if n=='shot07_danny_2' else 1); pan={'emile':.08}.get(who,0); st=np.stack([x*np.cos((pan+1)*np.pi/4)*1.414,x*np.sin((pan+1)*np.pi/4)*1.414],1)
    dry[i:i+len(x)]+=st
    (sR if who!='aiona' else sP)[i:i+len(x)]+=st*{'emile':.10,'aiona':.075 if not soft else .04}[who]
    if who!='danny': key[i:i+len(x)]=np.maximum(key[i:i+len(x)],abs(x)>0)
voice=dry+filt(rev(sR,tile)+rev(sP,plate),lo=220,hi=7000)
key=nd.gaussian_filter1d(nd.maximum_filter1d(key,int(.30*SR)),SR*.09)[:,None]          # look-ahead duck, slow release
mus,_=sf.read(B+'music_raw.wav'); sfx,_=sf.read(B+'sfx_raw.wav')
mid=filt(mus,lo=900,hi=4500)
MG=10**(1.0/20); mus=(mus-mid*key*.45)*10**(-7.5*key/20)*MG
sfx=sfx*10**(-3.0*key/20)*1.25
# per-line music ride: guarantee clearance in the phone-speaker band, joined across short gaps so nothing pumps
rm=lambda x:20*np.log10(np.sqrt((x**2).mean())+1e-9)
vb,mb=filt(voice,lo=300,hi=4000),filt(mus,lo=300,hi=4000); segs=[]
for q in T:
    for L in q['lines']:
        if L.get('buried'): continue
        a,b=int(L['start']*SR),int(L['end']*SR); segs.append([L['start'],L['end'],min(0,rm(vb[a:b])-rm(mb[a:b])-(6.5 if q['shot']==10 else 7.5),rm(voice[a:b])-rm(mus[a:b])-7)])
pts=[(0,min(0,segs[0][2]*.4))]
for k,(a,b,g) in enumerate(segs):
    pts+=[(a-.10,g),(b+.05,g)]
    nx=segs[k+1][0] if k+1<len(segs) else END+1
    if nx-b>1.0: h=0; pts+=[(b+.45,h),(nx-.45,h)]   # train owns the gap in shot 7
pts=sorted(pts); print('ride',[(round(a,1),round(g,1)) for a,b,g in segs])
t_,g_=zip(*pts); ride=nd.gaussian_filter1d(np.interp(np.arange(N)/SR,t_,g_),SR*.10); mus=mus*(10**(ride/20))[:,None]
mix=voice+mus+sfx
meter=pyln.Meter(SR); up=lambda x:np.maximum.reduce([abs(resample_poly(x[:,c],4,1)).reshape(-1,4).max(1) for c in (0,1)])
g=10**((-14-meter.integrated_loudness(mix))/20); ceil=10**(-1.3/20)
for _ in range(6):                                                                        # transparent look-ahead limiter
    pk=up(mix*g); need=np.minimum(1,ceil/np.maximum(pk,1e-9)); w=int(.006*SR); r=nd.minimum_filter1d(need,2*w+1); r=nd.uniform_filter1d(nd.minimum_filter1d(r,int(.02*SR)),w)
    r=np.minimum(nd.gaussian_filter1d(r,SR*.03),r) if False else r
    l=meter.integrated_loudness(mix*(g*r)[:,None]); g*=10**((-14-l)/20)
gc=(g*r)[:,None]
for n,x in dict(mix=mix,voice=voice,music=mus,sfx=sfx).items(): sf.write(B+n+'.wav',x*gc,SR,subtype='PCM_24' if n=='mix' else 'FLOAT')
print('gain dB',20*np.log10(g),'max limiting dB',20*np.log10(r.min()),'share limited >1dB',(r<.89).mean(),'LUFS',l,'TP',20*np.log10(up(mix*gc).max()))
db=lambda x:20*np.log10(np.sqrt((x**2).mean())+1e-9)
from numpy import int64
bp=lambda x:filt(x,lo=300,hi=4000)                                                        # phone-speaker band
V,M,X=[x*gc for x in (voice,mus,sfx)]; V2,M2,X2=bp(V),bp(M),bp(X)
for q in T:
    print(f"shot {q['shot']} music {db(M[int(q['start']*SR):int(q['end']*SR)]):.1f} sfx {db(X[int(q['start']*SR):int(q['end']*SR)]):.1f}")
    for L in q['lines']:
        a,b=int(L['start']*SR),int(L['end']*SR); print(f"   {L['who']:6}{L['text'][:34]:35} V {db(V[a:b]):.1f}  V/M {db(V[a:b])-db(M[a:b]):.1f}  V/X {db(V[a:b])-db(X[a:b]):.1f} | phone V/M {db(V2[a:b])-db(M2[a:b]):.1f} V/X {db(V2[a:b])-db(X2[a:b]):.1f}")
m=mix*gc
