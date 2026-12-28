"""Slow loudness ride (no pumping), gentle peak softening, ambience under, fades, delivery."""
from common import *
import json, scipy.ndimage as nd
from scipy.signal import lfilter
sys_db=lambda x:20*np.log10(x+1e-9)
def kpow(x,h):                                                  # K-weighted mean square per hop h
    from pyloudnorm.iirfilter import IIRfilter
    p=0
    for c in (0,1):
        z=x[:,c].astype(np.float64)
        for f in (IIRfilter(4.0,1/np.sqrt(2),1500.0,SR,'high_shelf'),IIRfilter(-0.0,.5,38.0,SR,'high_pass')): z=lfilter(f.b,f.a,z)
        n=len(z)//h; p=p+(z[:n*h].reshape(n,h)**2).mean(1)
    return p
def up(g,h): return np.interp(np.arange(N),(np.arange(len(g))+.5)*h,g).astype(np.float32)[:,None]
TARGET=lambda s:np.interp(s,[0,60,840],[-17.0,-17.0,-20.5])     # music target, LUFS
if __name__=='__main__':
    h=SR//10; s=(np.arange(DUR*10)+.5)/10
    mus,_=sf.read(W+'music_raw.wav',dtype='float32'); amb,_=sf.read(W+'amb_raw.wav',dtype='float32'); k0=int(1.1*SR); mus[:-k0]=mus[k0:].copy(); mus[-k0:]=0; rain,_=sf.read(W+'rain_raw.wav',dtype='float32')
    amb=amb*np.float32(10**(5/20))+rain*np.float32(10**(8/20)); del rain
    # touch-softener: 1.8:1 above a level 3 dB over the local average, 15 ms look-ahead, slow release
    for _ in range(2):
        p=kpow(mus,h); L=-.691+10*np.log10(nd.gaussian_filter1d(p,70,mode='nearest')+1e-12); g=np.clip(TARGET(s)-L,-9,9); g=nd.gaussian_filter1d(g,30,mode='nearest'); print('ride dB range',g.min().round(1),g.max().round(1)); mus*=up(10**(g/20),h)
        hs=240; e=np.abs(mus).max(1).reshape(-1,hs).max(1); e=nd.maximum_filter1d(e,7); ref=10**((np.interp(np.arange(len(e))*hs/SR,s,TARGET(s))+8.0)/20)
        red=np.minimum(0,-(1-1/2.2)*sys_db(e/ref)); red=nd.gaussian_filter1d(nd.minimum_filter1d(red,9),5); print('softening max dB',red.min().round(1),'share>1dB',(red<-1).mean().round(3)); mus*=up(10**(red/20),hs)
    fade=np.ones(N,np.float32); a=int(1.2*SR); b=20*SR; fade[:a]=np.sin(np.linspace(0,np.pi/2,a))**2; fade[-b:]=np.cos(np.linspace(0,np.pi/2,b))**2; fade=fade[:,None]
    mus=filt(mus,hi=7000,o=2)*fade; amb=filt(amb,hi=6000,o=1)*fade; mix=mus+amb
    print('peak',sys_db(np.abs(mix).max()))
    for n,x in (('mix',mix),('music',mus),('ambience',amb)):
        d=np.random.default_rng(3).random((N,2),dtype=np.float32); x=x+(d-.5)*2**-23*fade; x[0]=0; x[-1]=0; sf.write(B+n+'.wav',x,SR,subtype='PCM_24')
    P=json.load(open(W+'pieces.json')); A=json.load(open(W+'amb.json'))
    json.dump(dict(duration=840.0,sample_rate=SR,fade_in=[0,1.2],tuning_hz=432,fade_out=[820,840],pieces=P,joins=[[P[i+1]['start'],P[i]['end']] for i in range(5)],**A),open(B+'cues.json','w'),indent=1)
