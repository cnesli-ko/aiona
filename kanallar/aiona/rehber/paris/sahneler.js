// Paris rehberinin sayfaları. Ölçüler bu fotoğraflara göre elle alındı, başka şehirde yeniden ölçülür.
// measured on the photographs: frieze top/bottom (in image widths), bridge vanishing point, lines that lead to it
const NAMEY=[.5168,.5558],BR_R=1737/3090,BV=[.490,.962],BL=[[.329,0],[.699,0],[0,.08],[1,.13],[0,.40],[1,.42]];
const SAHNELER=[
t=>{ // 1 cover plate: the name stands behind the tower
 const z=1.05-.05*io(t/5),w=1080*z,x=-(w-1080)/2,y=-(1240*z-1240)*.8; im('h1',x,y,w);im('h2',x,y,w);fig('back',cl((t-.5)/1.6)*11,262,1226,372);
 const e=$('paris'),k=ease(pr(t,-.35,.8)); e.style.cssText=`left:0;width:1080px;text-align:center;top:${330+(1-k)*130}px;font-size:428px;letter-spacing:.012em;color:${CREAM};opacity:${k}`;
 const a=pr(t,1.3,1.3),x0=1040,T=y+90*z,B=y+1012*z;
 $('s1').innerHTML=ln(seg([x0,B],[x0,T]),io(a),CREAM,3)+ln(seg([x0-18,B],[x0+18,B]),a*4,CREAM,3)+ln(seg([x0-18,T],[x0+18,T]),(a-.8)*6,CREAM,3)+ln(seg([570,T],[x0-30,T]),(a-.75)*4,CREAM,2)
  +`<g opacity="${pr(t,2.3,.3)}" transform="translate(${x0-22} ${y+840*z}) rotate(-90)">${tx(0,0,'330 m',{c:CREAM,s:38,f:'A',ls:2})}</g>`;
},
t=>{ // 2 the axis walk
 const z=1.09-.06*io(t/6); const w=1080*z,x=-(w-1080)*.5,y=-(1240*z-1240); im('x1',x,y,w);
 const q=(u,v)=>[x+u*z,y+(v-354)*1.08*z]; const pts=[q(542,930),q(537,1120),q(536,1290),q(527,1440)];
 const r0=sub('and walk')-P[1][0],a=io(pr(t,r0,2.6)); const d=seg(...pts); const id='<path id="ax" d="'+d+'" fill="none"/>';
 $('s2').innerHTML=id; const pth=document.getElementById('ax'),len=pth.getTotalLength(),pt=pth.getPointAtLength(len*a);
 fig('front',a>0&&a<1?t*22:5,pt.x,pt.y+8,96+120*a); const s=pts[0]; $('s2').innerHTML=id+`<path d="${d}" fill="none" stroke="${CREAM}" stroke-width="4" stroke-dasharray="2 16" stroke-linecap="round" opacity="${pr(t,.5,.5)}"/>`+(a>0?`<path d="${d}" fill="none" stroke="${RED}" stroke-width="8" stroke-linecap="round" stroke-dasharray="${len*a} ${len}"/>`:'')
  +ln(seg([s[0]+34,s[1]],[s[0]+230,s[1]]),pr(t,.7,.5),CREAM,3)+tx(s[0]+246,s[1]+11,'Champ de Mars',{c:CREAM,s:32,o:pr(t,1,.4)});
 $('t2').style.clipPath=`inset(0 ${100-100*ease(pr(t,.1,.8))}% 0 0)`; $('t2').style.fontSize='246px';
},
t=>{ // 3 photograph becomes an elevation drawing
 fig('key',ease(pr(t,sub("but it's")-P[2][0]-.2,.7))*13,388,1050,168); const k=1-io(pr(t,.9,1.1)); im('a1',0,0,1080); $('a1').style.opacity=k;
 const f=(u,v)=>[(1800+2.5*u-1500)*.27,(5800+2.5*v-4650)*.27]; const g=(u,v)=>{const q=f(u,v);return[+q[0].toFixed(1),+q[1].toFixed(1)]};
 const a=pr(t,.25,1.9),G=1100,C=673; let s=''; const M=u=>2*C-u; const both=(fn,p,c,w)=>{s+=ln(fn(u=>u),p,c,w)+ln(fn(M),p,c,w)};
 const t1=sub("but it's")-P[2][0],t2=sub('and the four')-P[2][0],arc=pr(t,t1,.7),leg=pr(t,t2,.7);
 // four legs: filled when they do the work
 for(const m of[u=>u,M]) s+=`<path d="${seg(g(m(318),606),g(m(275),700),g(m(175),885),g(m(52),G),g(m(300),G),g(m(372),940),g(m(478),606))}Z" fill="${RED}" opacity="${.16*leg}"/>`;
 // upper stage
 both(m=>seg(g(m(385),470),g(m(440),300),g(m(496),110),g(m(508),40)),a*1.6,INK,4); both(m=>seg(g(m(555),470),g(m(604),190)),a*1.6,INK,3); s+=ln(seg(g(604,190),g(M(604),190)),a*1.4,INK,3)+ln(seg(g(496,130),g(M(496),130)),a*1.4,INK,3)+ln(seg(g(500,92),g(M(500),92)),a*1.4,INK,2);
 s+=ln(seg(g(484,40),g(M(484),40)),a*1.4,INK,4)+ln(seg(g(476,-10),g(M(476),-10)),a*1.4,INK,4);
 for(let i=0;i<7;i++){const v0=470-i*48,v1=v0-48,o=v=>385+(470-v)*.31,n=v=>555+(470-v)*.175; both(m=>seg(g(m(o(v0)),v0),g(m(n(v1)),v1)),a*2-.4-i*.08,INK,1.6);both(m=>seg(g(m(n(v0)),v0),g(m(o(v1)),v1)),a*2-.4-i*.08,INK,1.6);}
 // first floor
 s+=ln(seg(g(318,472),g(M(318),472)),a*1.8,INK,5)+ln(seg(g(316,540),g(M(316),540)),a*1.8,INK,4)+ln(seg(g(320,606),g(M(320),606)),a*1.8,INK,4)+ln(seg(g(318,472),g(316,540),g(320,606)),a*1.8,INK,4)+ln(seg(g(M(318),472),g(M(316),540),g(M(320),606)),a*1.8,INK,4);
 for(let i=1;i<18;i++){const u=318+i*710/18; s+=ln(seg(g(u,541),g(u,605)),a*2.4-.6-i*.05,INK,1.8);}
 s+=ln(seg(g(278,692),g(M(278),692)),a*1.6-.3,INK,2);
 for(let i=0;i<20;i++){const w=(M(300)-300)/20,u=300+i*w; const inside=Math.abs(u+w/2-C)<400; s+=ln(seg(g(u,608),g(u+w,690)),a*2.6-.8-i*.04,INK,1.4)+ln(seg(g(u+w,608),g(u,690)),a*2.6-.8-i*.04,INK,1.4);}
 // legs
 both(m=>seg(g(m(320),606),g(m(275),706),g(m(175),885),g(m(52),G)),a*1.5-.2,leg>0?RED:INK,4+3*leg); both(m=>seg(g(m(478),606),g(m(372),940),g(m(300),G)),a*1.5-.2,leg>0?RED:INK,4+2*leg);
 const oX=v=>v<885?275-(v-706)*.559:175-(v-885)*.572,iX=v=>478-(v-606)*.36; for(let i=0;i<5;i++){const v0=700+i*80,v1=v0+80; both(m=>seg(g(m(oX(v0)),v0),g(m(iX(v1)),v1)),a*2-.7-i*.08,INK,1.8);both(m=>seg(g(m(iX(v0)),v0),g(m(oX(v1)),v1)),a*2-.7-i*.08,INK,1.8);both(m=>seg(g(m(oX(v0)),v0),g(m(iX(v0)),v0)),a*2-.7-i*.08,INK,1.8);}
 // arch: a band of small panels
 const cy=1025,arcd=(R,c0)=>{let q=[];for(let i=0;i<=60;i++){const th=Math.PI*(1-i/60)*(c0)+Math.PI*(1-c0)/2;q.push(g(C+R*Math.cos(th),cy-R*Math.sin(th)));}return seg(...q)},cc=arc>0?BR:INK;
 s+=`<g>`; const hl=1+arc*.0; for(const[R,w]of[[345,4],[310,4],[290,2]]) s+=ln(arcd(R,.93),a*1.5-.3,cc,w+2*arc);
 for(let i=0;i<=44;i++){const th=Math.PI*(.04+.92*i/44); s+=ln(seg(g(C+310*Math.cos(th),cy-310*Math.sin(th)),g(C+345*Math.cos(th),cy-345*Math.sin(th))),a*2.6-1-i*.012,cc,1.8);} s+='</g>';
 s+=ln(seg([40,g(0,G)[1]],[1040,g(0,G)[1]]),a*1.4,INK,3);
 // notes
 const top=g(C,790); s+=`<g opacity="${arc}">${tx(458,top[1]+62,'THE ARCH',{c:BR,s:44,f:'A',ls:2})}${tx(458,top[1]+102,'mostly for beauty',{c:BR,s:27})}${tx(458,top[1]+137,'daha çok güzellik',{c:BR,s:24,w:500})}</g>`;
 for(const sd of[-1,1]){const q=g(sd<0?205:M(205),1010),y0=q[1]-150,y1=q[1]+78*io(leg)-40; if(leg>0)s+=`<g opacity="${leg}">${ln(seg([q[0]+(sd<0?60:-60),y0-60],[q[0]+(sd<0?-6:6),y1]),leg,RED,9)}<path d="M-20 -26L0 0L20 -26" transform="translate(${q[0]+(sd<0?-6:6)} ${y1}) rotate(${sd<0?18:-18})" fill="none" stroke="${RED}" stroke-width="9" stroke-linecap="round"/></g>`;}
 s+=`<g opacity="${leg}">${tx(72,560,'FOUR LEGS',{c:RED,s:44,f:'A',ls:2})}${tx(72,602,'carry the weight',{c:RED,s:28})}${tx(72,638,'yükü taşır',{c:RED,s:26,w:500})}</g>`;
 $('s3').innerHTML=s;
},
t=>{ // 4 the names, straightened like an elevation
 const D=P[3][1]-P[3][0],u=io(t/D),w=3400,x=-30-(w-1130)*u,y=-790; im('n1',x,y,w);
 const n0=sub('seventy')-P[3][0]; const k=pr(t,n0-.9,.8);
 const yn=y+NAMEY[0]*w,yb=y+NAMEY[1]*w; $('s4').innerHTML=ln(seg([-10,yn],[1090,yn]),k,GOLD,4)+ln(seg([1090,yb],[-10,yb]),k,GOLD,4);
 fig('side',t*20,170+t*62,yn+2,205); $('n72').style.opacity=ease(pr(t,n0-.15,.35));$('n72').style.transform=`translateY(${(1-ease(pr(t,n0-.15,.6)))*60}px)`;$('n72b').style.opacity=ease(pr(t,n0+.35,.4));
},
t=>{ // 5 map
 const D=P[4][1]-P[4][0],z=1.24-.0*t,w=1080*z,cx=560,cy=560,x=540-cx*z,y=690-cy*z; im('m1',x,y,w); const q=(a,b)=>[x+a*z,y+b*z];
 const R=[[741,447],[622,336],[600,362],[548,424],[482,500],[430,585],[398,680],[380,755],[362,797],[290,722]].map(p=>q(...p)),d=seg(...R);
 const a=io(pr(t,.5,D-1.1)); $('s5').innerHTML=`<path id="rt" d="${d}" fill="none"/>`; const p=$('rt'),len=p.getTotalLength(),pt=p.getPointAtLength(len*a);
 const T=q(741,447),B=q(290,722),r=62; let s=`<rect x="0" y="0" width="1080" height="215" fill="#140D09"/><path d="${d}" fill="none" stroke="${CREAM}" stroke-width="18" stroke-linejoin="round" stroke-linecap="round"/><path d="${d}" fill="none" stroke="${RED}" stroke-width="9" stroke-linejoin="round" stroke-linecap="round" stroke-dasharray="${len*a} ${len}"/>`;
 // tower plan: four piers
 s+=`<g transform="translate(${T[0]} ${T[1]}) rotate(44)">${[[-1,-1],[1,-1],[1,1],[-1,1]].map(c=>`<rect x="${c[0]*50-17}" y="${c[1]*50-17}" width="34" height="34" fill="${INK}"/>`).join('')}<rect x="-50" y="-50" width="100" height="100" fill="none" stroke="${INK}" stroke-width="4"/></g>`;
 const lab=(X,Y,h,s2,an,o)=>{const W=Math.max(h.length*22.5,s2.length*14)+44,x0=an=='end'?X-W:X;return`<g opacity="${o}"><rect x="${x0}" y="${Y}" width="${W}" height="104" fill="#140D09"/>${tx(x0+22,Y+52,h,{s:42,f:'A',ls:1.5})}${tx(x0+22,Y+88,s2,{s:25,w:500})}</g>`};
 s+=lab(1050,T[1]-262,'EIFFEL TOWER','start / başlangıç','end',pr(t,.1,.4)>0&&pr(t,.1,.4))+lab(B[0]-10,B[1]+90,'BIR-HAKEIM','bridge / köprü','start',pr(t,D*.45,.4));
 fig('side',a>0&&a<1?t*20:5,pt.x,pt.y+6,205,1);
 $('s5').innerHTML=`<path id="rt" d="${d}" fill="none"/><g>${s}</g><rect x="0" y="1240" width="1080" height="680" fill="#140D09"/>`+`<g opacity="${pr(t,.7,.4)}"><rect x="0" y="215" width="500" height="232" fill="#140D09"/>${tx(66,410,'10 MIN',{f:'A',s:176})}</g>`;
},
t=>{ // 6 bridge: perspective lines meet at one point
 const D=P[5][1]-P[5][0],z=1.0+.07*io(t/D),h=1921*z,w=h*BR_R,vx=BV[0],vy=BV[1],x=540-vx*w,y=1240-1921+(1921*vy-vy*h); fig('back',0,540,1216,Math.round(400-t*14)); im('b1',x,y,w); const q=(a,b)=>[x+a*w,y+b*h],V=q(vx,vy),a=io(pr(t,.25,1.3)); let s='';
 for(const p of BL) s+=ln(seg(q(...p),V),a,CREAM,2.5,'opacity=".85"'); $('s6').innerHTML=s; $('t6').style.clipPath=`inset(0 ${100-100*ease(pr(t,.05,.7))}% 0 0)`;
},
t=>{ // 7 the tower between the columns
 const z=1.0+.05*io(t/3); im('d1',-(1080*z-1080)*.5,-(1240*z-1240)*.4,1080*z);
},
t=>ozetKarti('s8',t)   // 8 kaydedilecek özet kart
];
