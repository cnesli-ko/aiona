"""Custom lexicon + blended Kokoro voices, renders dry per-sentence takes to lines/raw."""
import sherpa_onnx as so, soundfile as sf, numpy as np, os, sys
B=os.environ['SES_CIKTI']+'/'; K=os.environ['KOKORO']+'/'
src={l.split(maxsplit=1)[0]:l.split(maxsplit=1)[1].strip() for l in open(K+'lexicon-us-en.txt',encoding='utf8') if len(l.split(maxsplit=1))==2}
over={'wall':'w ˈ ɔ ː l','secrets':'s ˈ i k ɹ ə t s','listens':'l ˈ ɪ s ə n z','opens':'ˈ O p ə n z','carries':'k ˈ æ ɹ i z','the':'ð ə','thee':'ð i','a':'ɐ',
 'to':'t ə','and':'æ n d','there\'s':'ð ɛ ɹ z','for':'f ɔ ɹ','him':'h ˌ ɪ m','hymn':'h ˈ ɪ m','was':'w ʌ z','into':'ˌ ɪ n t ə','i\'m':'ˌ I m'}
TXT=dict(
 L1=[("The Eiffel Tower was never meant to stay.",'A'),("It was built to stand for only twenty years, and by the end of nineteen oh nine, its time was up.",'A')],
 L2=[("I went back to that last night, and there, I met Lucie.",'A')],
 L3=[("She was waiting in the snow for Emile, who worked in a radio room under the grass, right beside the tower.",'A'),("They had planned to dance at midnight, but he had to work, and couldn't come up to her.",'A')],
 L4=[("So when midnight came, he made the light at the top of the tower blink.",'A'),("He had taught her Morse code, and she could read it: it was her name.",'A')],
 L5=[("When his work was done, he came up, and they danced under the tower until morning.",'A')],
 L6=[("And the tower was never torn down. Its radio had become too important, so Paris let it stay.",'A')],
 L7=[("Every time I see its light at night, I think of Lucie.",'A')])
over.update({'eiffel':'ˈ I f ə l','lucie':'l ˈ u s i','promised':'p ɹ ˈ ɑ m ə s t','footprints':'f ˈ ʊ t p ɹ ˌ ɪ n t s','emile':'ˈ A m ˌ i l','aiona':'I ˈ O n ə','oh':'ˈ O',"year's":'j ˈ ɪ ɹ z',"it's":'ɪ t s',"isn't":'ˈ ɪ z ə n t',"wasn't":'w ˈ ʌ z ə n t','kilometers':'k ə l ˈ ɑ m ə T ə ɹ z','this':'ð ɪ s'})
os.makedirs(B+'models',exist_ok=True)
words={w.strip(".,:!?").lower() for v in TXT.values() for t,_ in v for w in t.split()}
lex=B+'models/lexicon-ep2.txt'
toks={l.rsplit(' ',1)[0] for l in open(K+'tokens.txt',encoding='utf8')}
with open(lex,'w',encoding='utf8') as f:
    for w in sorted(words):
        p=over.get(w) or src.get(w)
        if not p: raise SystemExit('Okunuşu bilinmeyen kelime: '+w)
        assert all(x in toks for x in p.split()),(w,p); f.write(f'{w} {p}\n')
N='af_alloy af_aoede af_bella af_heart af_jessica af_kore af_nicole af_nova af_river af_sarah af_sky am_adam am_echo am_eric am_fenrir am_liam am_michael am_onyx am_puck am_santa bf_alice bf_emma bf_isabella bf_lily'.split()
v=np.fromfile(K+'voices.bin',np.float32).reshape(54,510,256); s=lambda n:v[N.index(n)].copy()
o=v.copy()
o[40]=s('af_heart')                                  # Aiona
o[41]=.6*s('af_heart')+.4*s('af_nicole')             # Aiona, close & soft
o[42]=.65*s('af_bella')+.35*s('af_nicole')           # Ruth base a
o[43]=.5*s('af_bella')+.5*s('bf_emma')               # Ruth base b
o[44]=.6*s('am_michael')+.4*s('am_puck')             # Danny
o.tofile(B+'models/voices-ep2.bin')
def engine():
    return so.OfflineTts(so.OfflineTtsConfig(model=so.OfflineTtsModelConfig(kokoro=so.OfflineTtsKokoroModelConfig(
     model=K+'model.onnx',voices=B+'models/voices-ep2.bin',tokens=K+'tokens.txt',data_dir=K+'espeak-ng-data',lexicon=lex),num_threads=2)))
SPD={'L7_0':.86}
SID=dict(A=(40,.90),S=(41,.8),R=(42,.92),D=(44,.88),E=(44,.86))
if __name__=='__main__':
    os.makedirs(B+'lines/raw',exist_ok=True); t=engine(); tot=0
    for k,L in TXT.items():
        for i,(x,w) in enumerate(L):
            for sid,tag in ([(42,''),(43,'b')] if w=='R' else [(SID[w][0],'')]):
                a=t.generate(x,sid=sid,speed=SPD.get(f'{k}_{i}',SID[w][1])); y=np.array(a.samples,np.float32)
                on=np.where(abs(y)>.005)[0]; y=y[max(0,on[0]-600):on[-1]+2400]
                sf.write(B+f'lines/raw/{k}_{i}{tag}.wav',y,a.sample_rate)
                d=len(y)/a.sample_rate; tot+=d*(tag=='' and True); print(k,i,tag,round(d,2),x)
    print('speech total',tot)
    import json; json.dump([dict(wav=f'raw/{k}_{i}.wav',metin=x) for k,L in TXT.items() for i,(x,_) in enumerate(L)],open(B+'lines/metin.json','w'))   # uretim/film.py geri dinler
