"""Everything synthesised: canal lapping, room tone, wood, two far bells, soft rain made of individual drops."""
from common import *
import json, scipy.ndimage as nd
rng=np.random.default_rng(1610)
def smooth_noise(n,step,seed,amp=1.):          # slow random curve, unit variance
    r=np.random.default_rng(seed); k=int(n/step)+4; v=nd.gaussian_filter1d(r.standard_normal(k+20),1.2)[10:10+k]; v/=v.std(); return np.interp(np.arange(n),np.arange(k)*step,v).astype(np.float32)*amp
def put(b,x,t,g=1,pan=0):
    i=int(t*SR)
    if i>=len(b): return
    x=x[:len(b)-i]; th=(pan+1)*np.pi/4; b[i:i+len(x),0]+=x*g*np.cos(th)*1.414; b[i:i+len(x),1]+=x*g*np.sin(th)*1.414
def nrm(x,db): return x*np.float32(10**(db/20)/np.sqrt((x[::7]**2).mean()))
def noise(): return rng.standard_normal((N,2),dtype=np.float32)
court=make_ir(2.2,.7,.02,31,2.6); far=make_ir(6.0,2.0,.09,37,7.0,build=.12,tilt=.55)
t=np.arange(N)/SR
# --- water: a low breathing body, then single laps against the stone with small bubbles
w=np.zeros((N,2),np.float32)
for lo,hi,g,sd in [(70,220,.8,1),(220,520,.55,2),(520,1300,.18,3)]:
    x=filt(filt(noise(),lo=lo,o=2),hi=hi,o=2); x/=x[::9].std()
    for c in (0,1): x[:,c]*=np.exp(smooth_noise(N,1.9*SR,sd*10+c,.45))*g
    w+=x; del x
w=nrm(w,-64)
laps=np.zeros((N,2),np.float32); tt=1.5; nl=0
def bubble():
    f0=rng.uniform(260,780); d=rng.uniform(.035,.09); n=int(d*6*SR); s=np.arange(n)/SR; f=f0*(1+rng.uniform(.1,.5)*(1-np.exp(-s/d))); return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-s/d)*(1-np.exp(-s/.006))
while tt<DUR-2:
    k=int(rng.integers(1,4)); pan=rng.uniform(-.65,.65); a=min(rng.lognormal(0,.3),1.6)
    for j in range(k):                          # a wavelet: press, slap, run-off
        d=rng.uniform(.5,1.25); n=int(d*2.6*SR); s=np.arange(n)/SR; e=(s/(d*.45))**1.6*np.exp(-(s/(d*.45))*1.6+1.6)*np.minimum(1,(n-np.arange(n))/(.2*SR))
        z=rng.standard_normal(n); fc=rng.uniform(260,620); y=filt(filt(z,lo=fc*.6,o=2),hi=fc*1.7,o=2); y=y/y.std()*.7
        y2=filt(filt(z,lo=900,o=1),hi=2100,o=2); y=(y+y2/y2.std()*.16*np.clip(e,0,1))*e
        put(laps,y,tt,a*.7**j,pan+.12*j)
        for _ in range(int(rng.poisson(2.2))): put(laps,bubble(),tt+rng.uniform(.15,1.6)*d,a*rng.uniform(.15,.55),np.clip(pan+rng.normal(0,.2),-.9,.9))
        tt+=rng.uniform(.75,1.7)
    nl+=1; tt+=rng.uniform(1.1,4.8)
laps=nrm(laps,-46); k=10**(-27/20); print('lap peak before',np.abs(laps).max()); laps=np.tanh(laps/k)*np.float32(k); water=w+laps+filt(rev(laps,court),lo=200,hi=2500)*.45; print('laps',nl)
# --- room
room=np.zeros((N,2),np.float32)
for lo,hi,g,sd in [(45,130,1,51),(130,380,.4,52),(380,900,.12,53)]:
    x=filt(filt(noise(),lo=lo,o=2),hi=hi,o=2); x/=x[::9].std(); x*=np.exp(smooth_noise(N,7*SR,sd,.18))[:,None]*g; room+=x
room=nrm(room,-60)
# --- moored gondola: stick-slip creak through a wooden hull, sometimes a muffled nudge
wood=np.zeros((N,2),np.float32); creaks=[]; tt=24.
while tt<DUR-30:
    d=rng.uniform(.7,1.5); n=int((d+.5)*SR); x=np.zeros(n); s=0.; r0=rng.uniform(17,30); r1=r0*rng.uniform(.6,1.5)
    while s<d: x[int(s*SR)]+=np.sin(np.pi*s/d)**1.5*rng.uniform(.5,1); s+=1/(r0+(r1-r0)*s/d)*rng.uniform(.85,1.15)
    y=np.zeros(n); q=np.arange(int(.12*SR))/SR; k=rng.uniform(.85,1.15)
    for f,dc,g in [(178,.03,1),(311,.022,.8),(487,.014,.45),(760,.008,.18)]: y+=oaconvolve(x,np.sin(2*np.pi*f*k*q)*np.exp(-q/dc)*(1-np.exp(-q/.002))*g)[:n]
    pan=float(rng.uniform(-.5,.1)); put(wood,y,tt,rng.uniform(.5,1),pan); creaks.append(round(tt,1))
    if rng.random()<.45:
        q=np.arange(int(.7*SR))/SR; put(wood,(np.sin(2*np.pi*78*q)+.4*np.sin(2*np.pi*131*q))*np.exp(-q/.11)*(1-np.exp(-q/.02)),tt+d+rng.uniform(.2,1),.9,pan)
    tt+=rng.uniform(21,55)
wood=filt(wood,hi=900,o=2); wood*=np.float32(.012/np.abs(wood).max()); wood=wood*.6+filt(rev(wood,court),lo=90)*.8
# --- bells, far across the lagoon; B and F# lie inside D major
bell=np.zeros((N,2),np.float32); strikes=[]
def strike(at,f,g):
    n=int(11*SR); s=np.arange(n)/SR; y=sum(a*np.sin(2*np.pi*f*r*s+rng.uniform(0,6))*np.exp(-s/d) for r,a,d in [(.5,.8,4.2),(1,1,2.6),(1.003,.4,2.4),(1.19,.55,1.9),(1.5,.22,1.2),(2,.4,1.0),(2.51,.1,.5)])
    put(bell,y*(1-np.exp(-s/.025))*np.minimum(1,(n-np.arange(n))/SR),at,g); strikes.append(round(at,2))
F3s,B3=184.997*432/440,246.942*432/440
dusk=[(52+i*3.75+rng.normal(0,.05),(B3 if i%2==0 else F3s),g) for i,g in enumerate([.35,.55,.8,.9,1,.85,.65,.4])]
dawn=[(752+i*4.3+rng.normal(0,.06),(F3s if i%3==1 else B3),g*.8) for i,g in enumerate([.3,.5,.75,.85,.7,.45])]
for a in dusk+dawn: strike(*a)
bell=filt(rev(bell,far),lo=120,hi=1100); bell*=np.float32(.045/np.abs(bell).max())
# --- rain: thousands of drops on water (bubbles) and glass/sill (duller ticks), above a shaped soft wash
R0,R1=420,705
dens=lambda x:np.interp(x,[414,470,520,610,655,690,712],[0,.75,1,.9,.7,.22,0])
rain=np.zeros((N,2),np.float32); a,b=412*SR,716*SR; n=b-a; tr=np.arange(n)/SR+412; dn=dens(tr)*(1+.16*smooth_noise(n,6*SR,71)).clip(.5,1.5)
seg=np.zeros((n,2),np.float32)
for i in range(170):                                      # drop families
    glass=i>=130; f=rng.uniform(420,1100) if glass else rng.uniform(900,3300); dc=rng.uniform(.004,.009) if glass else rng.uniform(.006,.018)
    q=np.arange(int(dc*8*SR))/SR; h=np.sin(2*np.pi*f*q*(1+(0 if glass else rng.uniform(.5,3))*q))*np.exp(-q/dc)*(1-np.exp(-q/.0012)); h=h/np.sqrt((h**2).sum())
    rate=.14 if glass else 1.8; k=rng.poisson(rate*n/SR*1.5); p=rng.integers(0,n,k); p=p[rng.random(k)<np.clip(dn[p]/1.5,0,1)]
    am=np.minimum(rng.lognormal(0,.6,len(p)),3)*(1.1 if glass else .55)*(1000/f)**.5; pan=rng.uniform(0,np.pi/2,len(p))
    for c,fn in ((0,np.cos),(1,np.sin)): x=np.zeros(n,np.float32); np.add.at(x,p,(am*fn(pan)).astype(np.float32)); seg[:,c]+=oaconvolve(x,h.astype(np.float32))[:n]
wash=np.zeros((n,2),np.float32)
for lo,hi,g,sd in [(300,700,.55,81),(700,1600,.6,82),(1600,3400,.38,83),(3400,5200,.12,84)]:
    x=rng.standard_normal((n,2),dtype=np.float32); x=filt(filt(x,lo=lo,o=1),hi=hi,o=2); x/=x[::9].std(); x*=(np.exp(smooth_noise(n,3.3*SR,sd,.22))*g)[:,None]; wash+=x
mid=(tr>500)&(tr<620); r=lambda x:np.sqrt((x[mid]**2).mean())
seg=seg/r(seg)*10**(-46/20); wash=wash*(dn**1.3)[:,None]; wash=wash/r(wash)*10**(-56/20)
rain[a:b]=filt(seg+wash,hi=4200,o=1)
for i in range(6000): g=np.float32(i/6000); rain[a+i]*=g; rain[b-1-i]*=g
rain=rain+filt(rev(rain,court),lo=300,hi=3000)*.25
amb=water*env([(0,1),(400,0),(470,-3),(640,-3),(710,0),(840,-1)],5)+wood+bell; amb=filt(amb,lo=32)
for nme,x in dict(water=water,room=room,wood=wood,bell=bell,rain=rain).items(): print(nme,'peak dB %.1f'%(20*np.log10(np.abs(x).max())),'rms',[round(float(20*np.log10(np.sqrt((x[i*60*SR:(i+1)*60*SR]**2).mean())+1e-9)),1) for i in range(14)]); 
sf.write(W+'rain_raw.wav',rain,SR,subtype='FLOAT')
sf.write(W+'amb_raw.wav',amb,SR,subtype='FLOAT')
json.dump(dict(rain=dict(fade_in_start=414,full=520,thinning_from=610,last_drops=712),bells=dict(dusk=[x for x in strikes if x<400],dawn=[x for x in strikes if x>400],note='strike times; tails about 12 s more'),creaks=creaks),open(W+'amb.json','w'),indent=1)
