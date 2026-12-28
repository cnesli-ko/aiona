const DUST=[...Array(90)].map((_,i)=>{const r=n=>{const x=Math.sin(i*127.1+n*311.7)*43758.5453;return x-Math.floor(x)};return[r(1),r(2),.25+r(3)**2*.9,r(4)*6.28]});
function people(g,list,y0,y1){ // Aiona, with a soft pool of light and a shadow, between two heights of the frame
 g.save();g.beginPath();g.rect(0,y0,1080,y1-y0);g.clip();
 for(const f of list){const[n,w,h,c]=SP[f.sheet],k=f.h/(h*.86),W=w*k,H=h*k,fr=((Math.floor(f.frame)%n)+n)%n;
  const r=f.h*.75,q=g.createRadialGradient(f.x,f.y-f.h*.5,0,f.x,f.y-f.h*.5,r);q.addColorStop(0,`rgba(255,178,92,${.30*f.glow})`);q.addColorStop(1,'rgba(255,178,92,0)');g.fillStyle=q;g.fillRect(f.x-r,f.y-f.h*.5-r,2*r,2*r);
  g.fillStyle='rgba(0,0,0,.35)';g.beginPath();g.ellipse(f.x,f.y,f.h*.17,f.h*.025,0,0,7);g.fill();
  g.save();g.translate(f.x,f.y-H*.96);if(f.flip)g.scale(-1,1);g.drawImage($('sp_'+f.sheet),fr*w,0,w,h,-W/2,0,W,H);g.restore();}
 g.restore();}
function render(t){
 const cov=t<COVER-.001;$('cov').style.display=cov?'block':'none';$('sub').style.display=cov?'none':'block';if(cov)t=5;
 let i=P.findIndex(p=>t<p[1]); const T=t-P[i][0],tr=i>0&&T<.42,k=tr?100-100*io(T/.42):0;
 SAHNELER.forEach((_,n)=>{const e=$('p'+(n+1));e.style.display=(n==i||(n==i-1&&tr))?'block':'none';e.style.zIndex=n==i?2:1;e.style.clipPath=''});
 const g=$('dust').getContext('2d');g.clearRect(0,0,1080,1920);
 if(tr){FIG=[];SAHNELER[i-1](P[i-1][1]-P[i-1][0]+T);people(g,FIG,0,1920*k/100);$('p'+(i+1)).style.clipPath=`inset(${k}% 0 0 0)`}   // each page is pulled up over the last
 FIG=[];SAHNELER[i](T);people(g,FIG,1920*k/100,1920);
 for(const[x,y,z,p]of DUST){const X=((x+.02*Math.sin(t*.9+p)*z+.012*t*z)%1)*1080,Y=((y+t*.035*(.4+z))%1)*1920,a=(.25+.5*z)*(.7+.3*Math.sin(t*2+p));g.fillStyle=`rgba(255,214,150,${a})`;g.beginPath();g.arc(X,Y,1.2+3.4*z,0,7);g.fill()}
 $('head').style.zIndex=5;$('sub').style.zIndex=5;$('head').style.color=CREAM;
 const s=S.find(x=>t>=x.a&&t<x.b); $('en').textContent=s?s.en:'';$('tr').textContent=s?s.tr:'';$('en').style.color='#FFF6E4';$('tr').style.color=BR;$('sub').style.opacity=s?cl((t-s.a)/.1):0;
 for(const [id,z] of [['en',60],['tr',43]]){const e=$(id);e.style.whiteSpace='nowrap';e.style.fontSize=z+'px';e.style.display='inline-block';const w=e.offsetWidth;if(w>950)e.style.fontSize=z*950/w+'px';e.style.display='block'}
}
