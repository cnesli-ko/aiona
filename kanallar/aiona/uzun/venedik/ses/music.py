"""Six original connected pieces, 'A night in a room above the Grand Canal'. Score as text -> MIDI -> fluidsynth -> soft treatment -> hall."""
from common import *
import mido, itertools, json, subprocess
A432=round(8192*1200*np.log2(432/440)/200)      # whole score tuned to A = 432 Hz (bend range is 2 semitones)
SF='/usr/share/sounds/sf3/MuseScore_General_Full.sf3'; rng=np.random.default_rng(1849)
NM={'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}
def pc(s):
    k=NM[s[0]]
    for ch in s[1:]: k+=1 if ch=='#' else -1
    return k%12
def pit(s):
    i=1
    while s[i] in '#b': i+=1
    return 12*(int(s[i:])+1)+NM[s[0]]+s[1:i].count('#')-s[1:i].count('b')
Q={'':[0,4,7],'m':[0,3,7],'maj7':[0,4,7,11],'m7':[0,3,7,10],'7':[0,4,7,10],'7sus':[0,5,7,10],'sus':[0,5,7],'add9':[0,2,4,7],'m9':[0,2,3,7,10],'5':[0,2,7],'6':[0,4,7,9]}
def chord(s):
    r,_,b=s.partition('/'); i=2 if len(r)>1 and r[1] in '#b' else 1
    root=pc(r[:i]); return root,[(root+x)%12 for x in Q[r[i:]]],pc(b) if b else root
def voice(ch,prev,lo,hi,n,jit,avoid=()):
    root,pcs,_=ch; c0=[x for x in range(lo,hi+1) if x%12 in pcs]; c=[x for x in c0 if not any((x-y)%12 in (1,11) for y in avoid)]; best=None
    must=set(pcs[1:2] if len(pcs)==3 else [pcs[1],pcs[-1]])
    for k in itertools.combinations(c,n):
        g=np.diff(k)
        if n==3 and any((y-x)%12 in (1,) for x in k for y in k if y>x): continue
        if any(d<3 and k[i]<55 for i,d in enumerate(g)) or g.min()<2 or g.max()>9: continue
        cost=(np.abs(np.array(k)-np.array(prev)).sum() if prev else abs(np.mean(k)-(lo+hi)/2)*n)+4*len(must-{x%12 for x in k})+3*(len({x%12 for x in k})<min(n,len(pcs)))+rng.uniform(0,jit)
        if best is None or cost<best[0]: best=(cost,k)
    if not best and avoid: return voice(ch,prev,lo,hi,n,jit)
    assert best,(ch,lo,hi,n,c)
    return list(best[1])
def mel(s): return [[(a.split(':')[0],float(a.split(':')[1])) for a in b.split()] for b in s.split('|')]
# ---- the score ------------------------------------------------------------------------------------------------
# layers: G guitar arpeggio, P piano melody, M mandolin melody (single notes), T same + a breath of tremolo on long notes,
#         L guitar melody an octave down, S strings, A accordion pad, C melody shadowed by low strings, a = thinner guitar, r = rolled chords only
PIECES=[
dict(name='Crepuscolo',key='D major',metre='6/8',t0=1.2,t1=151,pat=['0-2314','0-2-32','012-43','0-3-21','0-123-'],
 ph=dict(
  I=('Dadd9|Gmaj7/D|Dadd9|A7sus/D',None),
  A=('Dmaj7|Gmaj7|Em7|A7sus|D/F#|Gmaj7|A7|Dadd9','F#4:2 C#5:4|B4:2 A4:1 E5:3|D5:3 B4:3|A4:6|F#4:2 C#5:4|B4:2 A4:1 D5:3|G4:3 E4:3|F#4:6'),
  B=('Bm7|F#m7|Gmaj7|D/F#|Em7|F#m7|Gmaj7|A7sus','D5:3 C#5:3|A4:6|B4:3 D5:3|A4:6|G4:3 B4:3|A4:4 F#4:2|G4:3 B4:3|A4:3 E5:3'),
  A2=('Bm7|Gmaj7|Em7|A7sus|D/F#|Gmaj7|A7|Dadd9','F#4:2 C#5:4|B4:2 A4:1 E5:3|G4:3 B4:3|A4:6|F#4:2 A4:4|B4:2 A4:1 F#4:3|E4:3 G4:3|D4:6'),
  J=('Gmaj7|D/F#|Em7|A7sus',None),O=('Gmaj7|D/F#|Gadd9|G5|G5',None)),
 form=[('I','G'),('A','GP'),('A2','GPS'),('J','GS'),('B','GPSA'),('A','GMS'),('J','GSA'),('B','GLS'),('A2','GPSC'),('O','rS')]),
dict(name='Barcarola della sera',key='G major',metre='6/8',t0=141.5,t1=291,pat=['0-2413','0-2-3-','0-342-','0-21-3','0-2413'],
 ph=dict(
  I=('Gadd9|G/D|Gadd9|D7sus',None),
  A=('G|D/F#|Em7|Cmaj7|Am7|D7|Gadd9|G','D5:3 B4:2 C5:1|D5:3 A4:3|G4:3 B4:2 A4:1|G4:3 E4:3|C5:3 A4:2 B4:1|C5:3 F#4:3|A4:3 G4:3|D4:3 -:3'),
  A2=('G|D/F#|Em7|Cmaj7|Am7|D7|Gadd9|G','B4:3 D5:2 C5:1|B4:3 A4:3|G4:3 B4:2 D5:1|E5:6|E5:3 C5:3|B4:2 A4:1 F#4:3|G4:6|-:6'),
  B=('Cmaj7|G/B|Am7|Em7|Cmaj7|G/B|A7|D7sus','E5:3 D5:2 C5:1|D5:3 B4:3|C5:3 B4:2 A4:1|B4:6|E5:3 C5:3|D5:2 C5:1 B4:3|C#5:3 B4:2 A4:1|A4:6'),
  J=('Cmaj7|G/B|Am7|D7sus',None),O=('Cmaj7|G/B|Em7|Em7|Em7',None)),
 form=[('I','G'),('A','GM'),('A2','GMA'),('B','GPS'),('J','GS'),('A','GLSA'),('B','GTSA'),('A2','GMSC'),('J','aS'),('O','rS')]),
dict(name='Notte sul canale',key='E minor',metre='3/4',t0=281,t1=429,pat=['0---2-','0-2---','0---3-','0-1-3-','0---1-'],
 ph=dict(
  I=('Em9|Em7|Cmaj7/E|B7sus',None),
  A=('Em7|Cmaj7|G|D/F#|Am7|Em7/G|B7sus|Em7','B4:4 G4:2|E4:6|D5:4 B4:2|A4:6|C5:4 B4:2|B4:2 A4:1 G4:3|F#4:4 A4:2|E4:6'),
  B=('Cmaj7|G|Am7|Em7|Cmaj7|G/B|Am7|B7','G4:2 E5:4|D5:2 B4:4|C5:2 A4:4|B4:6|G4:2 E5:4|D5:2 C5:1 B4:3|A4:4 C5:2|B4:6'),
  T=('Em7|Am7|Cmaj7|G|Em7|Am7|B7sus|Em7','G4:2 D5:4|C5:2 B4:2 E5:2|-:2 G4:4|D4:6|G4:2 D5:4|C5:2 B4:2 A4:2|F#4:6|G4:6'),
  J=('Am7|Em7/G|Cmaj7|B7sus',None),O=('Am7|Em7|Cmaj7|Cmaj7|Cmaj7',None)),
 form=[('I','aS'),('A','aPS'),('B','aPS'),('T','aPSA'),('J','aS'),('A','aLSC'),('O','rS')]),
dict(name='Pioggia leggera',key='C major',metre='3/4',t0=419,t1=571,pat=['012343','0123-2','0-2342','021324','012-32','0132-3'],
 ph=dict(
  I=('Cmaj7|Cadd9|Fmaj7/C|G7sus',None),
  A=('Cadd9|Em7|Fmaj7|C/E|Dm7|G7sus|Cadd9|C','G4:4 E5:2|D5:2 B4:4|C5:4 A4:2|G4:6|F4:2 A4:2 D5:2|C5:6|D5:2 C5:4|G4:6'),
  B=('Am7|Em7|Fmaj7|C/E|Dm7|Am7|Bbmaj7|G7sus','E5:4 C5:2|B4:6|A4:2 C5:4|G4:6|A4:2 D5:4|C5:2 A4:4|D5:4 C5:1 Bb4:1|A4:2 C5:4'),
  A2=('Am7|Em7|Fmaj7|C/E|Dm7|G7|Fmaj7|Cadd9','C5:4 E5:2|D5:2 B4:4|A4:4 C5:2|G4:4 E4:2|F4:2 A4:4|G4:2 B4:2 D5:2|C5:4 A4:2|G4:6'),
  J=('Fmaj7|C/E|Dm7|G7sus',None),O=('Fmaj7|Cadd9|Fmaj7|Fadd9|Fadd9',None)),
 form=[('I','G'),('A','GP'),('J','GSA'),('B','GPS'),('A2','GMSA'),('J','GS'),('A2','GPSC'),('O','rSA')]),
dict(name='Ninna nanna per la laguna',key='F major',metre='6/8',t0=561.5,t1=705,pat=['0-2-3-','0-2-31','0-3-2-','0--2-3','0-1-3-'],
 ph=dict(
  I=('Fadd9|F|Bbmaj7/F|C7sus',None),
  A=('F|Dm7|Gm7|C|Gm7|C7|Fadd9|F','A4:2 C5:1 A4:3|A4:2 D5:1 A4:3|Bb4:2 A4:1 G4:3|G4:6|Bb4:2 D5:1 Bb4:3|Bb4:2 A4:1 G4:3|A4:2 G4:1 F4:3|-:6'),
  B=('Bbmaj7|F/A|Gm7|Dm7|Bbmaj7|F/A|Gm7|C7sus','D5:3 C5:2 Bb4:1|C5:3 A4:3|Bb4:3 A4:2 G4:1|A4:6|D5:3 Bb4:3|C5:3 A4:2 F4:1|G4:3 Bb4:3|C5:3 G4:3'),
  A2=('Dm7|Bbmaj7|Gm7|C7sus|Bbmaj7|C7|Fadd9|F','A4:2 C5:1 A4:3|F4:2 A4:1 D5:3|Bb4:2 A4:1 G4:3|G4:6|D5:2 C5:1 Bb4:3|G4:3 E4:3|F4:6|-:6'),
  J=('Bbmaj7|F/A|Gm7|C7sus',None),O=('Bbmaj7|Gm7|D5|D5|D5',None)),
 form=[('I','G'),('A','GM'),('A2','GPS'),('J','GSA'),('B','GPSA'),('A','GLS'),('J','aS'),('A2','aPSC'),('O','rS')]),
dict(name='Prima luce',key='D major',metre='6/8',t0=692,t1=829,pat=['0-2-3-','0--3-2','0-1-4-','0-2---','0-3-4-'],
 ph=dict(
  I=('D5|Dadd9|Gmaj7/D|A7sus',None),
  A=('Dmaj7|Gmaj7|Em7|A7sus|D/F#|Gmaj7|A7sus|Dadd9','F#4:3 C#5:3|B4:3 A4:3|E5:6|-:6|F#4:3 C#5:3|B4:3 A4:3|E4:6|D5:6'),
  B=('Bm7|Gmaj7|D/F#|A7sus|Gmaj7|D/F#|Em7|A7sus','F#4:3 D5:3|B4:6|A4:3 F#4:3|E4:6|B4:3 D5:3|A4:6|G4:3 E4:3|A4:6'),
  J=('Gmaj7|D/F#|Em7|A7sus',None),O=('Gmaj7|Dadd9|Gmaj7/D|Dadd9|D5',None)),
 form=[('I','aS'),('A','aPS'),('B','GLSA'),('A','GMS'),('J','aSA'),('A','aPSC'),('O','rS')]),
]
ev={k:[] for k in ('guitar','lead','piano','mand','mand2','pad','cello','accord')}     # (t,dur,pitch,vel)
cues=[]; pianoped=[]; padruns={'pad':[],'accord':[],'cello':[]}
def add(k,t,d,n,v): ev[k].append((max(0,t),d,int(n),int(np.clip(round(v),8,100))))
for pi,P in enumerate(PIECES):
    bars=[(ph,i,c,m,lay) for ph,lay in P['form'] for (i,c),m in zip(enumerate(P['ph'][ph][0].split('|')),(mel(P['ph'][ph][1]) if P['ph'][ph][1] else [None]*99))]
    nb=len(bars); P['t0']=P['t0'] if pi==0 else pivot; w=np.ones(nb); x=0
    for j,(ph,i,c,m,lay) in enumerate(bars):               # breathing tempo: slow drift + small ritard on every phrase end
        x=.8*x+rng.normal(0,.008); w[j]+=x+(.035 if i==7 or (ph in 'IJ' and i==3) else 0)+(.10+.05*i if ph=='O' else 0)
    w*=(P['t1']-P['t0'])/w.sum(); st=P['t0']+np.r_[0,np.cumsum(w)]; pivot=float(st[-4]); P['bar']=float(np.median(w)); used=[]
    gv=pv=None; last=None; mw=1.0; seen={}
    for j,(ph,i,c,m,lay) in enumerate(bars):
        t,L=st[j],w[j]; u=L/6; ch=chord(c); hum=lambda s=.011: rng.normal(0,s)
        av=[pit(a)%12 for a,d in (m or []) if a!='-' and d>=3]; breath=np.sin(np.pi*(i+.5)/8) if m else .35       # phrase swell
        gv=voice(ch,gv,50,66,4,7,av); b=min([n for n in range(40,53) if n%12==ch[2]]); bas=b if b>=40 else b+12
        # guitar ---------------------------------------------------------------
        if 'r' in lay:
            for k,n in enumerate([bas]+gv[:3]): add('guitar',t+k*(.085+.02*k)+hum(),L*1.25,n,34-2*k-2*i)
        else:
            pats=[q for q in P['pat'] if q!=last]; last=pats[int(rng.integers(len(pats)))]; thin='a' in lay
            for k,q in enumerate(last):
                if q=='-' or (thin and k in (1,3) ) or (k and rng.random()<(.10 if not thin else .2)): continue
                n=bas if q=='0' else gv[int(q)-1]; v=(42 if k==0 else 33+2.5*np.cos(2*np.pi*k/6)+(2 if k==3 else 0))+4*breath-(5 if thin else 0)+rng.normal(0,2.2)
                add('guitar',t+k*u+hum(.013)+(.006 if k%2 else 0),(6-k)*u+(.35 if k else .1),n,v)
        # melody ---------------------------------------------------------------
        if m:
            q=[list(a) for a in m]; key=(ph,i); seen[key]=seen.get(key,0)+1
            if seen[key]>1 and len(q)>=3 and rng.random()<.45: k=int(rng.integers(1,len(q)-1)) if len(q)>3 else 1; q[k-1][1]+=q[k][1]; q.pop(k)     # later statements simplify
            be=0
            for k,(n,d) in enumerate(q):
                if n!='-':
                    tt=t+be*u+hum(.014)+(.018 if k==0 else 0); n_=pit(n); dd=d*u; acc=(3 if k==0 else 0)+(1.5 if d>=3 else -3)+.35*(n_-69)+5*breath
                    if 'P' in lay: add('piano',tt,dd+.4*u,n_,43+acc+rng.normal(0,2))
                    if 'P' in lay and k==0 and rng.random()<.22: add('piano',tt+.02,L*.9,next(x for x in range(n_-9,n_-2) if x%12 in ch[1]),30)
                    if 'L' in lay: add('lead',tt,dd+.5*u,n_-12,50+acc+rng.normal(0,2))
                    if 'M' in lay or 'T' in lay:
                        v=38+acc+rng.normal(0,2); add('mand',tt,dd+u,n_,v); add('mand2',tt+.009+abs(hum(.004)),dd+u,n_,v-5)
                        if 'T' in lay and d>=3 and rng.random()<.6:       # tremolo: starts late, barely there, dissolves
                            s=tt+1.1*u; e=tt+dd-.35*u; k2=0
                            while s<e:
                                z=(s-tt-1.1*u)/(e-tt-1.1*u); add('mand' if k2%2 else 'mand2',s,.16,n_,12+13*np.sin(np.pi*z)+rng.normal(0,1.5)); s+=rng.normal(.092,.006); k2+=1
                    if 'C' in lay and d>=2: padruns['pad'].append([tt-.12,tt+dd+.25,n_-12,46])
                be+=d
        # strings / accordion: held common tones, only moving voices re-enter --
        for lab,rg,nn,lyr in (('pad',(50,65),3,'S'),('accord',(57,72),3,'A')):
            if lyr in lay:
                pv2=voice(ch,used[-1][1] if used and used[-1][0]==lab else None,*rg,nn,1.5,av) if lab=='pad' else voice(ch,None,*rg,nn,3,av)
                if lab=='pad': used.append((lab,pv2))
                for n in pv2:
                    r=next((r for r in padruns[lab] if r[2]==n and abs(r[1]-t-.35)<.12 and r[1]-r[0]<4.6*L and r[3]!=46),None)
                    if r: r[1]=t+L+.35
                    else: padruns[lab].append([t-.12+hum(.05),t+L+.35,n,50 if lab=='pad' else 44])
        if 'S' in lay:
            n=bas if bas>=43 else bas; r=next((r for r in padruns['cello'] if r[2]==n and abs(r[1]-t-.3)<.12),None)
            if r: r[1]=t+L+.3
            else: padruns['cello'].append([t-.1,t+L+.3,n,50])
        pianoped.append(t)
    if pi==5:                                                # final chord rings right through the fade
        for r in padruns['pad']+padruns['cello']:
            if r[1]>st[-1]-.1: r[1]=839
        ev['guitar']=[(a,b if a<st[-2]-.2 else 12,n,v) for a,b,n,v in ev['guitar']]
    if pi<5:                                                 # last harmony hangs over the start of the next piece
        for r in padruns['pad']+padruns['cello']:
            if abs(r[1]-st[-1]-.35)<.15: r[1]+=3.5
    secs=[]; j=0
    for ph,lay in P['form']: secs.append(dict(phrase=ph,layers=lay,start=round(float(st[j]),2))); j+=len(P['ph'][ph][0].split('|'))
    cues.append(dict(n=pi+1,title=P['name'],key=P['key'],metre=P['metre'],start=round(float(st[0]),2),end=round(float(st[-1])+(4 if pi<5 else 3),2),bar_s=round(P['bar'],3),pulse_bpm=round(60/(P['bar']/(2 if P['metre']=='6/8' else 3)),1),sections=secs))
for k,rs in padruns.items():
    for a,b,n,v in rs: ev[k].append((max(0,a),b-a,n,int(v)))
def fixoverlap(e):                                            # same pitch retriggered: shorten the earlier one so note_off never kills the later
    out=[]; nxt={}
    for t,d,n,v in sorted(e,reverse=True):
        if n in nxt: d=min(d,max(.05,nxt[n]-t-.012))
        nxt[n]=t; out.append((t,d,n,v))
    return out[::-1]
def render(name,e,prog,bank=0,cc={},bend=0,rel=None):
    mid=mido.MidiFile(ticks_per_beat=960); tr=mido.MidiTrack(); mid.tracks.append(tr); tr.append(mido.MetaMessage('set_tempo',tempo=500000)); M=mido.Message
    m=[(0,0,M('control_change',control=0,value=bank)),(0,1,M('program_change',program=prog)),(0,2,M('pitchwheel',pitch=bend+A432))]+[(0,2,M('control_change',control=k,value=v)) for k,v in cc.items()]
    for t,d,n,v in fixoverlap(e): m+=[(t,4,M('note_on',note=n,velocity=v)),(min(t+d,DUR-1),3,M('note_off',note=n))]
    last=0
    for t,_,x in sorted(m,key=lambda z:(z[0],z[1])): k=int(round(t*1920)); tr.append(x.copy(time=k-last)); last=k
    f=B+f'midi/{name}.mid'; mid.save(f); w=W+f'{name}.wav'
    subprocess.run(['nice','-n','15','fluidsynth','-ni','-q','-R','0','-C','0','-g','0.6','-r',str(SR),'-T','wav','-O','float','-F',w,SF,f],check=True,capture_output=True)
    x,_=sf.read(w,dtype='float32'); os.remove(w); o=np.zeros((N,2),np.float32); k=min(N,len(x)); o[:k]=x[:k]; return o
if __name__=='__main__':
    json.dump(cues,open(W+'pieces.json','w'),indent=1)
    for c in cues: print(c['title'],c['start'],c['end'],'bar',c['bar_s'],'bpm',c['pulse_bpm'])
    print({k:len(v) for k,v in ev.items()})
    def width(x,pan,wd=.6):                                   # narrow then place
        m=x.mean(1); s=(x[:,0]-x[:,1])/2*wd; th=(pan+1)*np.pi/4; return np.stack([(m+s)*np.cos(th)*1.414,(m-s)*np.sin(th)*1.414],1).astype(np.float32)
    def norm(x,db): e=(x**2).sum(1); e=e[::16]; a=e[e>e.max()*1e-5]; return x*np.float32(10**(db/20)/np.sqrt(a.mean()/2))
    dry=np.zeros((N,2),np.float32); snd=dry.copy()
    # name: events, prog, bank, (lo,hi,order), level dB, pan, reverb send
    J=[('guitar',24,0,(65,3400,1),-24.8,-.16,.42),('lead',24,0,(70,2800,1),-24,.10,.55),('piano',0,8,(60,1900,1),-24,.06,.62),
       ('mand',25,16,(170,2900,2),-25.5,.26,.85),('mand2',25,16,(170,2700,2),-27.5,.32,.9),
       ('pad',49,0,(110,1500,1),-30.5,0,.8),('cello',49,0,(45,650,1),-31,.05,.4),('accord',21,8,(170,1000,2),-39,-.25,1.0)]
    for name,prog,bank,(lo,hi,o),lv,pan,sd in J:
        x=render(name,ev[name],prog,bank,cc={7:100},bend={'mand2':230}.get(name,0)); x=filt(filt(x,lo=lo),hi=hi,o=o); x=filt(x,hi=5000)
        if name=='piano': k=np.abs(x).max(); x=np.tanh(x/k*1.4)/1.4*k; x+=.3*filt(x,lo=130,hi=420)      # felt: round the hammer, keep the wood
        if name[:4]=='mand': k=np.abs(x).max()*.45; x=np.tanh(x/k)*k                                      # take the pick off
        if name=='guitar' or name=='lead': x+=.25*filt(x,lo=90,hi=260)
        x=width(norm(x,lv),pan,1.0 if name in('pad','accord') else .6)
        if name in ('pad','cello','accord'):                  # bows never hold still
            r=np.random.default_rng(len(name)*7); h=np.arange(0,DUR+1.5,1.5); g=np.interp(np.arange(N)/SR,h,np.convolve(r.normal(0,1.6,len(h)+4),np.ones(5)/3,'valid')); x*=(10**(g/20)).astype(np.float32)[:,None]
        print(name,'peak %.3f'%np.abs(x).max(),'nan',np.isnan(x).any(),flush=True)
        sf.write(W+f'stem_{name}.wav',x[::1],SR,subtype='PCM_24')
        dry+=x; snd+=x*sd; del x
    hall=make_ir(4.4,1.3,.028,11,5.0)
    m=dry*.85+filt(rev(snd,hall),lo=150,hi=3800)*.62
    m=filt(m,lo=35); sf.write(W+'music_raw.wav',m,SR,subtype='FLOAT'); print('music peak',np.abs(m).max(),'rms/min',[round(float(20*np.log10(np.sqrt((m[i*60*SR:(i+1)*60*SR]**2).mean()))),1) for i in range(14)])
