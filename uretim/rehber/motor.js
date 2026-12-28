// Rehber oynatıcısı: render(t) t saniyesindeki kareyi çizer. Şehre özel her şey bölümün sahneler.js, sayfalar.html ve bolum.yml dosyalarındadır.
// TL (zaman çizelgesi ve metinler) uret.py tarafından sayfaya yazılır.
const $=i=>document.getElementById(i),cl=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),ease=x=>(x=cl(x),1-Math.pow(1-x,3)),io=x=>(x=cl(x),x*x*(3-2*x)),pr=(t,a,d)=>cl((t-a)/d);
const INK=TL.renk.krem,RED=TL.renk.kirmizi,BR=TL.renk.pirinc,CREAM=TL.renk.krem,GOLD=TL.renk.pirinc;
// Aiona: sprite sheets rendered from chars.blend. walk side/front 24 frames, back 12 (looks up), key 14 (raises the key)
const SP={side:[24,336,600,.576],front:[24,201,360,.576],key:[14,448,800,.576],back:[12,448,800,.576]};let FIG=[];
for(const k in SP){const i=new Image();i.src=`${TL.figur}/${k}.webp`;i.id='sp_'+k;i.style.display='none';document.body.appendChild(i)}
const fig=(sheet,frame,x,y,h,flip=0,glow=.5)=>FIG.push({sheet,frame,x,y,h,flip,glow});      // feet at (x,y), body height h
const L=TL.lines,S=TL.subs,sub=s=>S.find(x=>x.en.startsWith(s)).a;
const im=(id,x,y,w)=>{const e=$(id);e.style.width=w+'px';e.style.transform=`translate(${x}px,${y}px)`};
// line that draws itself: d = path, p = progress 0..1
const ln=(d,p,c=INK,w=3,extra='')=>p<=0?'':`<path d="${d}" fill="none" stroke="${c}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round" pathLength="1000" stroke-dasharray="1000" stroke-dashoffset="${1000*(1-cl(p))}" ${extra}/>`;
const tx=(x,y,s,o={})=>`<text x="${x}" y="${y}" font-size="${o.s||30}" fill="${o.c||INK}" text-anchor="${o.a||'start'}" opacity="${cl(o.o??1)}" style="font-weight:${o.w||600};letter-spacing:${o.ls||0}px;${o.f?`font-family:${o.f};font-weight:400`:''}">${s}</text>`;
const seg=(...p)=>'M'+p.map(q=>q.join(' ')).join('L');
const P=TL.sayfalar,COVER=3/24; // kapak ilk üç kareyi doldurur
// Son sayfa: ekran görüntüsü alınacak özet kart, altında kaydet, takip et, beğen
function ozetKarti(id,t){
 fig('key',ease(pr(t,.5,.8))*13,912,440,240); const o=(i)=>ease(pr(t,.05+i*.12,.35)); let s=''; const row=(y,i,n,h,e,r)=>`<g opacity="${o(i)}">${ln(seg([72,y],[1008,y]),o(i),INK,2)}${tx(72,y+58,n,{f:'A',s:42,c:RED})}${tx(300,y+58,h,{f:'A',s:52,ls:.5})}${tx(300,y+98,e,{s:29,w:500})}${tx(300,y+133,r,{s:27,w:600,c:BR})}</g>`;
 const Z=TL.ozet,n=Z.satirlar.length;
 s+=`<g opacity="${o(0)}">${tx(66,404,Z.ad,{f:'A',s:Z.ad_boy||230})}${tx(Z.yer_x,312,Z.yer,{f:'A',s:46,ls:1})}${tx(Z.yer_x,356,Z.alt_en,{s:29,w:500})}${tx(Z.yer_x,396,Z.alt_tr,{s:27,c:BR})}</g>`;
 Z.satirlar.forEach((r,i)=>s+=row(440+148*i,i+1,...r)); s+=ln(seg([72,440+148*n],[1008,440+148*n]),o(n),INK,2);
 const ic=[['SAVE','Kaydet','M-24 -32H24V34L0 14L-24 34Z'],['FOLLOW','Takip et','M0 -30V30M-30 0H30'],['LIKE','Beğen','M0 32C-52 -4 -36 -36 -14 -34C-6 -33 -2 -28 0 -22C2 -28 6 -33 14 -34C36 -36 52 -4 0 32Z']];
 ic.forEach((c,i)=>{const X=[72,400,720][i],k=ease(pr(t,.9+i*.22,.4)),sv=i==0; s+=`<g opacity="${k}" transform="translate(${X} ${538+148*n})"><circle cx="50" cy="0" r="50" fill="${sv?RED:'none'}" stroke="${sv?RED:INK}" stroke-width="3"/><path d="${c[2]}" transform="translate(50 0) scale(.76)" fill="none" stroke="${sv?CREAM:INK}" stroke-width="6" stroke-linejoin="round" stroke-linecap="round"/>${tx(118,2,c[0],{f:'A',s:44,ls:1})}${tx(118,38,c[1],{s:27,c:BR})}</g>`});
 $(id).innerHTML=s;
}
