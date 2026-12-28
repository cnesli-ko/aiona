"""Original score, 'Aiona theme' = 3-7-6-5-2' (question) / 3-7-6-5-1' (answer). MIDI -> fluidsynth -> felt/strings treatment -> convolution reverb."""
import mido, numpy as np, soundfile as sf, json, subprocess, os
from scipy.signal import butter,sosfiltfilt,fftconvolve
import scipy.ndimage as nd
B=os.environ['SES_CIKTI']+'/'; SR=48000; SF='/usr/share/sounds/sf3/MuseScore_General_Full.sf3'; rng=np.random.default_rng(1909)
T=json.load(open(B+'timeline.json')); END=T[-1]['end']; N=int(round(END*SR))
BARS={1:2,2:3,3:1,4:2,5:6,6:1,7:4,8:5,9:4,10:3,11:1,12:4,13:2}
bar={}                                        # (shot,barIdx)->(start,len): every section starts exactly on a cut
for q in T:
    n=BARS[q['shot']]; L=(q['end']-q['start'])/n
    for i in range(n): bar[q['shot'],i]=(q['start']+i*L,L)
def at(s,b,beat): a,L=bar[s,b]; return a+L*(beat-1)/3
TR=-2
NM={'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}
def p(n):
    k=NM[n[0]]; i=1
    while n[i] in '#b': k+=1 if n[i]=='#' else -1; i+=1
    return 12*(int(n[i:])+1)+k+TR
piano=[];cel=[];strs=[];mel=[];bass=[]         # (t,dur,pitch,vel)
def P(s,b,beat,n,v,d=None,hum=.012):
    L=bar[s,b][1]; piano.append((max(0,at(s,b,beat)+rng.normal(0,hum)),d or L*1.0,p(n),int(np.clip(v+rng.normal(0,2.5),12,100))))
def arp(s,b,notes,v,step=.5):                  # lh/rh broken chord, eighths from beat 1, breathing dynamics
    for i,n in enumerate(notes):
        if n=='-':continue
        be=1+i*step; P(s,b,be,n,v+(5 if i==0 else -3+2*np.sin(i)),bar[s,b][1]*(4-be)/3*1.05)
def pad(s,b,notes,v=62,bs=None,nb=1):
    t,L=bar[s,b]; L*=nb
    for n in notes.split(): strs.append((max(0,t-.10+rng.normal(0,.015)),L+.28,p(n),v))
    if bs: bass.append((max(0,t-.06),L+.2,p(bs),v))
def theme(s,b,ns,v,octv=False):                # 5 notes over two bars
    for (bb,be,d),n,dv in zip([(0,1,.95),(0,2,1.9),(1,1,.95),(1,2,.95),(1,3,2.0)],ns.split(),(0,7,2,-2,5)):
        if (s,b+bb) not in bar: continue
        L=bar[s,b+bb][1]/3; P(s,b+bb,be,n,v+dv,L*(d+.6))
        if octv: P(s,b+bb,be,n[:-1]+str(int(n[-1])+1),v+dv-14,L*(d+.6))
acc=[];piz=[]
def AC(s,b,beat,n,d,v): L=bar[s,b][1]/3; acc.append((at(s,b,beat)+rng.normal(0,.01),L*d,p(n),v))
def W(s,b,root,ch,v=50):
    t,L=bar[s,b]; piz.append((t,L/3*.8,p(root),v+8))
    for k in (1,2):
        for n in ch.split(): piz.append((t+L*k/3+rng.normal(0,.008),L/3*.6,p(n),v-6))
def H(s,b,lh,pd,v=38,pv=60,bs=True): lh=lh.split(); arp(s,b,lh,v); pad(s,b,pd,pv,lh[0] if bs else None)
# today, B minor: the question
theme(1,0,'F#4 C#5 B4 A4 E5',50); arp(1,0,['B2','F#3','-','D4','-','-'],36); arp(1,1,['G2','D3','-','B3','-','-'],35)
H(2,0,'E2 B2 G3 - B3 -','B3 E4 G4',35,46); H(2,1,'A1 E2 C#3 G3 - -','A3 C#4 E4',35,50); H(2,2,'F#1 C#2 A#2 E3 - -','A#3 C#4 E4',38,56)
# the key: celesta plays the theme while the lock turns
arp(3,0,['C2','G2','Bb3','D4','F4','G4'],42); pad(3,0,'Bb3 D4 F4 G4',66,'C2'); K0=bar[4,0][0]
for i,n in enumerate('A5 E6 D6 C6'.split()): cel.append((K0-1.06+i*.262,1.1,p(n),50+i*3))
cel.append((K0,2.4,p('G6'),64))
# Lucie in the snow, F major
theme(4,0,'A4 E5 D5 C5 G5',58,True); H(4,0,'F2 C3 A3 C4 E4 A3','A3 C4 E4 G4 C5',46,74); H(4,1,'Bb1 F2 D3 A3 C4 F3','Bb3 D4 F4 A4 C5',43,70)
# the hidden room: same waltz heard through the ground, then the sad turn
W(5,0,'D2','F3 A3 C4',44); W(5,1,'Bb1','F3 A3 D4',44); W(5,2,'F2','A3 C4 E4',46); W(5,3,'C2','G3 Bb3 E4',46)
for b,pd,bs in [(0,'A3 C4 F4','D2'),(1,'A3 D4 F4','Bb1'),(2,'A3 C4 E4','F2'),(3,'G3 Bb3 E4','C2')]: pad(5,b,pd,58,bs)
for b,be,n,d in [(2,1,'A4',.95),(2,2,'C5',.95),(2,3,'F5',.95),(3,1,'E5',1.9),(3,3,'D5',.95)]: AC(5,b,be,n,d,54)
H(5,4,'G1 D2 Bb2 F3 - -','Bb3 D4 F4 A4',38,64); H(5,5,'Db2 Ab2 F3 - Bb3 -','Bb3 Db4 F4 G4',36,62)
# midnight: held breath
pad(6,0,'G3 C4 F4 G4',62,'C2'); P(6,0,1,'C3',40,2.5); P(6,0,2,'G4',36,2.); P(6,0,3,'C5',40,1.6)
# her name in light: celesta climbs
for b,lh,pd in [(0,'D2 A2 F3 C4 E4 A4','A3 C4 F4'),(1,'Bb1 F2 D3 A3 C4 F4','A3 D4 F4'),(2,'F2 C3 A3 C4 F4 C4','A3 C4 F4'),(3,'A1 E2 B2 G3 B3 C#4','G3 B3 D4 E4')]: H(7,b,lh,pd,41,66)
for b,be,n,v in [(0,1.5,'A5',32),(0,2.5,'C6',33),(0,3.5,'E6',34),(1,1.5,'F6',36),(1,2.5,'D6',33),(1,3.5,'A5',32),(2,1.5,'C6',35),(2,2.5,'F6',37),(2,3.5,'A6',37),(3,2,'G6',34),(3,3,'E6',32)]: cel.append((at(7,b,be),1.5,p(n),v))
mel+=[(at(7,b,1),bar[7,b][1]*1.03,p(n),v) for b,n,v in [(0,'C5',54),(1,'D5',57),(2,'F5',60),(3,'E5',58)]]
# the dance, D major waltz
for b,r,c in [(0,'D2','F#3 A3 D4'),(1,'B1','F#3 A3 D4'),(2,'G2','B3 D4 F#4'),(3,'A1','G3 C#4 E4'),(4,'D2','F#3 A3 E4')]: W(8,b,r,c,60)
for b,pd,bs in [(0,'F#3 A3 D4 A4','D2'),(1,'F#3 B3 D4 A4','B1'),(2,'G3 B3 D4 F#4','G1'),(3,'G3 C#4 E4 A4','A1'),(4,'F#3 A3 E4','D2')]: pad(8,b,pd,74,bs)
for b,be,n,d in [(0,1,'F#5',.95),(0,2,'C#6',1.95),(1,1,'B5',.95),(1,2,'A5',.95),(1,3,'F#5',.95),(2,1,'G5',.95),(2,2,'D6',1.4),(2,3.5,'C#6',.45),(3,1,'B5',.95),(3,2,'A5',.95),(3,3,'E5',.95),(4,1,'F#5',2.6)]: AC(8,b,be,n,d,70)
for b,n in enumerate(['A4','F#4','B4','C#5','A4']): mel.append((at(8,b,1),bar[8,b][1]*1.02,p(n),60))
# the tower stays
for b,lh,pd in [(0,'G1 D2 B2 F#3 B3 D4','B3 D4 F#4'),(1,'A1 E2 C#3 A3 C#4 E4','A3 C#4 E4'),(2,'B1 F#2 D3 A3 D4 -','A3 D4 F#4'),(3,'G1 D2 B2 F#3 A3 -','B3 D4 A4')]: H(9,b,lh,pd,41,66)
theme(9,2,'F#4 C#5 B4 A4 E5',46)
# her light: the theme finds its home note
H(10,0,'D2 A2 F#3 A3 D4 -','F#3 A3 D4',38,58); H(10,1,'G1 D2 B2 F#3 - -','F#3 B3 D4',38,60); H(10,2,'A1 E2 B2 G3 - -','G3 B3 D4 E4',38,62)
h=bar[11,0][0]
for i,(n,v) in enumerate([('D2',46),('A2',40),('F#3',42),('A3',40),('E4',38),('D5',60),('D6',36)]): piano.append((h+i*.028,2.4,p(n),v))
for n in 'F#3 A3 D4 A4'.split(): strs.append((h-.08,1.9,p(n),72))
bass.append((h,1.8,p('D2'),72))
for i,n in enumerate('F#5 A5 D6 F#6'.split()): cel.append((h+.42+i*.21,1.8,p(n),38-i*2))
# the true part, the last page: the waltz walks home
for b,r,c in [(0,'G2','B3 D4 F#4'),(1,'A2','C#4 E4 G4'),(2,'B1','F#3 A3 D4'),(3,'A1','G3 C#4 E4')]: W(12,b,r,c,56)
for b,be,n,d in [(0,1,'B4',.95),(0,2,'F#5',1.9),(1,1,'E5',.95),(1,2,'C#5',.95),(1,3,'E5',.95),(2,1,'F#5',1.9),(2,3,'D5',.95),(3,1,'C#5',.95),(3,2,'B4',.95),(3,3,'E5',.95)]: AC(12,b,be,n,d,60)
for b,pd,bs in [(0,'B3 D4 F#4','G1'),(1,'A3 C#4 G4','A1'),(2,'A3 D4 F#4','B1'),(3,'G3 C#4 E4','A1')]: pad(12,b,pd,60,bs)
W(13,0,'D2','F#3 A3 D4',58); pad(13,0,'F#3 A3 D4 A4',68,'D2',2); theme(13,0,'F#4 C#5 B4 A4 D5',52,True)
t,L=bar[13,1]
for i,n in enumerate('D2 A2 F#3 A3 D4 F#4'.split()): piano.append((t+L*.55+i*.03,2.,p(n),46))
def render(name,ev,prog,bank=0,cc={}):
    mid=mido.MidiFile(ticks_per_beat=960); tr=mido.MidiTrack(); mid.tracks.append(tr); tr.append(mido.MetaMessage('set_tempo',tempo=500000))
    m=[(0,0,mido.Message('control_change',control=0,value=bank)),(0,1,mido.Message('program_change',program=prog))]+[(0,2,mido.Message('control_change',control=k,value=v)) for k,v in cc.items()]
    for t,d,n,v in ev: m+=[(t,4,mido.Message('note_on',note=n,velocity=int(v))),(min(t+d,END+2),3,mido.Message('note_off',note=n))]
    if name=='piano':                              # half-pedal: change just after every harmony
        for (s,b),(t,L) in sorted(bar.items()):
            m+=[(t+.05 if t else 0,1,mido.Message('control_change',control=64,value=0)),(t+.12,5,mido.Message('control_change',control=64,value=100))]
    last=0
    for t,_,x in sorted(m,key=lambda z:(z[0],z[1])): k=int(round(t*1920)); tr.append(x.copy(time=k-last)); last=k
    os.makedirs(B+'midi',exist_ok=True); f=B+f'midi/{name}.mid'; mid.save(f); w=B+f'midi/{name}.wav'
    subprocess.run(['fluidsynth','-ni','-q','-R','0','-C','0','-g','0.6','-r',str(SR),'-T','wav','-O','float','-F',w,SF,f],check=True,capture_output=True)
    x,_=sf.read(w); o=np.zeros((N,2)); k=min(N,len(x)); o[:k]=x[:k]; return o
def filt(x,lo=None,hi=None,o=1):
    if lo: x=sosfiltfilt(butter(o,lo,'high',fs=SR,output='sos'),x,axis=0)
    if hi: x=sosfiltfilt(butter(o,hi,'low',fs=SR,output='sos'),x,axis=0)
    return x
def make_ir(rt_lo,rt_hi,pre,seed,length=3.2,er=()):
    r=np.random.default_rng(seed); n=int(length*SR); t=np.arange(n)/SR; ir=np.zeros((n,2)); ed=[60,250,500,1000,2000,4000,8000,16000]
    for i in range(len(ed)-1):
        rt=rt_lo+(rt_hi-rt_lo)*(i/(len(ed)-2))**1.2; b=butter(2,[ed[i],ed[i+1]],'band',fs=SR,output='sos')
        ir+=sosfiltfilt(b,r.standard_normal((n,2)),axis=0)*(np.exp(-6.91*t/rt)*(1-np.exp(-t/.012)))[:,None]*(.8**max(0,i-3))
    for d,g,pn in er: ir[int(d*SR),0]+=g*(1-pn)*6; ir[int(d*SR),1]+=g*(1+pn)*6
    ir=np.vstack([np.zeros((int(pre*SR),2)),ir]); return ir/np.sqrt((ir**2).sum(0).mean())
def rev(x,ir): return np.stack([fftconvolve(x[:,c],ir[:,c])[:len(x)] for c in (0,1)],1)
def auto(pts): t,g=zip(*pts); return (10**(nd.gaussian_filter1d(np.interp(np.arange(N)/SR,t,g),SR*.05)/20))[:,None]
if __name__=='__main__':
    pn=render('piano',piano,0); st=render('strings',strs,49); ml=render('mel',mel,49); bs=render('bass',bass,49); ce=render('celesta',cel,8)
    # felt piano: damp hammers, keep body, faint felt/key noise
    pn=filt(filt(pn,lo=45),hi=2600)+.10*filt(pn,hi=6500); body=filt(filt(pn,lo=140),hi=420); pn=pn+.25*body
    k=np.abs(pn).max(); pn=np.tanh(pn/k*1.3)/1.3*k
    fn=np.zeros((N,2))
    for t,d,n,v in piano:
        i=int(t*SR); m=int(.05*SR)
        if i+m<N: fn[i:i+m]+=(rng.standard_normal(m)*np.exp(-np.arange(m)/(.009*SR)))[:,None]*v/60
    pn+=filt(filt(fn,lo=150),hi=900,o=2)*.02*k
    st=filt(filt(st,lo=140),hi=4200); ml=filt(ml,lo=250,hi=4500); bs=filt(bs,lo=38,hi=700); ce=filt(ce,lo=400,hi=5500)
    ac=filt(render('accordion',acc,21),lo=220,hi=4800); pz=filt(render('pizz',piz,45),lo=60,hi=5000)
    rms=lambda x:np.sqrt((x**2)[(x**2).sum(1)>1e-7].mean())
    pn*=.085/rms(pn); st*=.05/rms(st); ml*=.02/rms(ml); bs*=.03/rms(bs); ce*=.022/rms(ce); ac*=.030/rms(ac); pz*=.022/rms(pz)
    S={q['shot']:q['start'] for q in T}
    sa=auto([(0,-14),(3.4,-8),(S[3],-4),(S[4],2.5),(S[4]+1.8,0),(S[5],-3),(S[6],0),(S[7],1.5),(S[8]-.2,0),(S[8],3),(S[9]-.3,1.5),(S[9],-1),(S[10],-3),(S[11],-2),(S[12],-1),(END-1.4,-1.5),(END-.1,-14)])
    st,ml,bs=st*sa,ml*sa,bs*sa
    hall=make_ir(2.7,1.0,.022,11)
    dry=pn*.9+st*.62+ml*.6+bs*.75+ce*.7+ac*.8+pz*.8
    wet=rev(pn*.42+st*.45+ml*.6+bs*.15+ce*.85+ac*.5+pz*.4,hall)
    m=dry+filt(wet,lo=120)
    m*=auto([(0,0),(END-.9,0),(END-.02,-45)])
    m[:480]*=np.linspace(0,1,480)[:,None]; m[-960:]*=np.linspace(1,0,960)[:,None]
    sf.write(B+'music_raw.wav',m,SR,subtype='FLOAT')
    print('peak',abs(m).max(),[ (q['shot'],round(20*np.log10(np.sqrt((m[int(q['start']*SR):int(q['end']*SR)]**2).mean())+1e-9),1)) for q in T])
