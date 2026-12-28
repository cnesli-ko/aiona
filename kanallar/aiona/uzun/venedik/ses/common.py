import os, pathlib
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'): os.environ[k]='1'
import numpy as np, soundfile as sf
from scipy.signal import butter,sosfilt,sosfiltfilt,oaconvolve
B=os.environ['SES_CIKTI']+'/'; W=B+'work/'; [pathlib.Path(q).mkdir(parents=True,exist_ok=True) for q in (W,B+'midi')]; SR=48000; DUR=840; N=DUR*SR
def filt(x,lo=None,hi=None,o=1):
    y=np.empty_like(x,dtype=np.float32); X=x.reshape(len(x),-1); Y=y.reshape(len(x),-1)
    for c in range(X.shape[1]):
        z=X[:,c].astype(np.float64)
        if lo: z=sosfilt(butter(o,lo,'high',fs=SR,output='sos'),z)
        if hi: z=sosfilt(butter(o,hi,'low',fs=SR,output='sos'),z)
        Y[:,c]=z
    return y
def make_ir(rt_lo,rt_hi,pre,seed,length,build=.02,tilt=.72):
    r=np.random.default_rng(seed); n=int(length*SR); t=np.arange(n)/SR; ir=np.zeros((n,2)); ed=[60,250,500,1000,2000,4000,8000]
    for i in range(len(ed)-1):
        rt=rt_lo+(rt_hi-rt_lo)*(i/(len(ed)-2))**1.1; b=butter(2,[ed[i],ed[i+1]],'band',fs=SR,output='sos')
        ir+=sosfiltfilt(b,r.standard_normal((n,2)),axis=0)*(np.exp(-6.91*t/rt)*(1-np.exp(-t/build)))[:,None]*(tilt**max(0,i-2))
    ir*=np.minimum(1,(n-np.arange(n))/(.3*SR))[:,None]
    ir=np.vstack([np.zeros((int(pre*SR),2)),ir]); return (ir/np.sqrt((ir**2).sum(0).mean())).astype(np.float32)
def rev(x,ir): return np.stack([oaconvolve(x[:,c],ir[:,c])[:len(x)] for c in (0,1)],1).astype(np.float32)
def env(pts,smooth=0):
    """dB breakpoints -> linear gain, column vector"""
    import scipy.ndimage as nd
    t,g=zip(*pts); h=np.arange(0,DUR+.1,.1); v=np.interp(h,t,g)
    if smooth: v=nd.gaussian_filter1d(v,smooth/.1,mode='nearest')
    return (10**(np.interp(np.arange(N)/SR,h,v)/20)).astype(np.float32)[:,None]
