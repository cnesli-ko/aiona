"""timeline of the love story, plain text version: voices treated and placed, sections, morse, subtitles"""
import json,soundfile as sf,numpy as np
from vproc import aiona,load,B,SR
from voices import TXT
from tl2lib import morse,wordcuts_
place=[];L={}
def say(k,i,t):
    y=aiona(load(f'{k}_{i}'),False); n=f'{k}_aiona_{i}'; sf.write(B+f'lines/{n}.wav',y,SR); place.append((n,round(t,4))); L[k,i]=(t,t+len(y)/SR); return t+len(y)/SR
fr=lambda t:round(t*24)/24
SUB={('L1',0):[("The Eiffel Tower was","Eyfel Kulesi aslında"),("never meant to stay.","kalıcı olsun diye yapılmamıştı.")],
('L1',1):[("It was built to stand","Yalnızca"),("for only twenty years,","yirmi yıl duracaktı"),("and by the end of 1909,","ve 1909'un sonunda"),("its time was up.","süresi doldu.")],
('L2',0):[("I went back to that last night,","O son geceye gittim"),("and there I met Lucie.","ve orada Lucie'yle tanıştım.")],
('L3',0):[("She was waiting in the snow","Karın altında"),("for Émile, who worked","Émile'i bekliyordu. Émile,"),("in a radio room under the grass,","çimlerin altındaki telsiz odasında,"),("right beside the tower.","kulenin hemen yanında çalışıyordu.")],
('L3',1):[("They had planned","Gece yarısı"),("to dance at midnight,","dans edeceklerdi"),("but he had to work,","ama Émile'in çalışması gerekti,"),("and couldn't come up to her.","yanına çıkamadı.")],
('L4',0):[("So when midnight came,","Gece yarısı olunca"),("he made the light","kulenin tepesindeki ışığı"),("at the top of the tower blink.","yakıp söndürdü.")],
('L4',1):[("He had taught her Morse code,","Lucie'ye Mors alfabesini o öğretmişti,"),("and she could read it:","Lucie de okuyabildi:"),("it was her name.","Işık onun adını yazıyordu.")],
('L5',0):[("When his work was done,","İşi bitince"),("he came up,","Émile yukarı çıktı"),("and they danced under the tower","ve kulenin altında"),("until morning.","sabaha kadar dans ettiler.")],
('L6',0):[("And the tower was never torn down.","Kule de hiç yıkılmadı."),("Its radio had become","Telsizi çok önemli"),("too important,","hâle gelmişti,"),("so Paris let it stay.","Paris kalmasına izin verdi.")],
('L7',0):[("Every time I see","Ne zaman"),("its light at night,","gece ışığını görsem,"),("I think of Lucie.","aklıma Lucie gelir.")]}
S={}; S['tower']=0.; t=say('L1',0,.80); S['permit']=fr(t+.15); t=say('L1',1,S['permit']+.15); C={}
c=lambda k,i:[L[k,i][0]+x for x in wordcuts_(B+f'lines/{k}_aiona_{i}.wav',SUB[k,i])]
C['vanish']=c('L1',1)[2]
S['door']=fr(t+.55); t=say('L2',0,S['door']+.35); S['lucie']=fr(c('L2',0)[1]-.06)
t=say('L3',0,t+.55); S['section']=fr(c('L3',0)[1]-.05); t=say('L3',1,t+.40); C['alone']=c('L3',1)[2]
S['midnight']=fr(t+.65); t=say('L4',0,S['midnight']+.45); S['blink']=fr(c('L4',0)[2]+.02); mL,e=morse('LUCIE',S['blink']+.30); t=say('L4',1,t+.45); 
S['waltz']=fr(max(t+1.0,e+.8)); t=say('L5',0,S['waltz']+.9); S['saved']=fr(t+2.2); t=say('L6',0,S['saved']+.30); C['redraw']=c('L6',0)[1]
S['today']=fr(t+.60); t=say('L7',0,S['today']+.55); S['mark']=fr(t+.50); S['true']=fr(S['mark']+1.75); S['card']=fr(S['true']+7.0); END=fr(S['card']+4.0)
n_=list(S); T=[dict(shot=i+1,name=n_[i],start=a,end=b,lines=[dict(who='AIONA',text=TXT[k][n][0],start=x,end=y) for (k,n),(x,y) in L.items() if a<=x<b]) for i,(a,b) in enumerate(zip(list(S.values()),list(S.values())[1:]+[END]))]
R=[]
for (k,i),cs in SUB.items():
    a,b=L[k,i]; q=c(k,i)+[b]; R+=[dict(start=round(q[j],3),end=round(q[j+1],3),en=x,tr=y) for j,(x,y) in enumerate(cs)]
for a,b in zip(R,R[1:]): g=b['start']-a['end']; a['end']=round(a['end']+(g if 0<g<.12 else min(.25,max(0,g-.08))),3)
R[-1]['end']+=.3
if __name__=='__main__':
    json.dump(place,open(B+'lines/place.json','w')); json.dump(T,open(B+'timeline.json','w'),indent=1,ensure_ascii=False); json.dump(dict(S=S,C=C,END=END,LUCIE=mL),open(B+'tl2.json','w'),indent=1); json.dump(R,open(B+'subs.json','w'),indent=1,ensure_ascii=False)
    print({k:round(v,2) for k,v in S.items()},C,'END',END,'morse end',e); print([(x['start'],x['en']) for x in R])
