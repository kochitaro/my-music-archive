/* Report Canvas renderer, adapted from the validated Stage 2 prototype. No persistence or telemetry. */
(()=>{'use strict';
const BG='#11151b',FG='#f0f1f3',MUTED='#a1adbc',BLUE='#97C4CE';
const STAR_PATH='M12 2.5 14.94 8.47 21.53 9.43 16.77 14.07 17.89 20.63 12 17.53 6.11 20.63 7.23 14.07 2.47 9.43 9.06 8.47Z';

const segments=s=>typeof Intl.Segmenter==='function'?[...new Intl.Segmenter(undefined,{granularity:'grapheme'}).segment(s)].map(x=>x.segment):Array.from(s);
async function loadSafe(src,signal,timeout=6000){return new Promise(resolve=>{const img=new Image();let settled=false;const done=result=>{if(settled)return;settled=true;clearTimeout(timer);signal?.removeEventListener('abort',abort);img.onload=img.onerror=null;if(!result)img.removeAttribute('src');resolve(result)};const abort=()=>done(null),timer=setTimeout(abort,timeout);if(signal?.aborted){abort();return}signal?.addEventListener('abort',abort,{once:true});if(/^https?:/i.test(src)){img.crossOrigin='anonymous';img.referrerPolicy='no-referrer'}img.onload=()=>done(img);img.onerror=abort;img.src=src})}
function createResources(){const cache=new Map();return {async image(src,signal,external=true){if(!external&&/^https?:/i.test(src))return null;if(cache.has(src))return cache.get(src);const img=await loadSafe(src,signal);if(signal?.aborted)return null;if(cache.size>=10){const first=cache.keys().next().value;cache.get(first)?.removeAttribute('src');cache.delete(first)}cache.set(src,img);return img},dispose(){for(const img of cache.values())img?.removeAttribute('src');cache.clear()}}}

let brandPromise;
async function brand(){if(!brandPromise)brandPromise=(async()=>{const font=new FontFace('Josefin Sans','url(josefin-sans.woff2)',{weight:'400'});await font.load();document.fonts.add(font);await document.fonts.load('400 39px "Josefin Sans"');await document.fonts.ready;const img=await loadSafe('B-4.svg');if(!img)throw Error('Official B-4 unavailable');return img})();return brandPromise.catch(error=>{brandPromise=null;throw error})}
async function render({model,lang='ja',score=true,labels=true,resources,signal,external=true}){
 const monthly=model.range.mode==='monthly',mode=monthly?'Monthly':'Weekly',symbol=await brand(),c=document.createElement('canvas');c.width=1080;c.height=1350;const x=c.getContext('2d');
 const check=()=>{if(signal?.aborted)throw new DOMException('Aborted','AbortError')};check();
 const graphTop=score?910:862;
 const trace={geometry:{topAlbums:{x:70,y:350,width:940,height:graphTop-350},graphs:{x:70,y:graphTop,width:940,height:310+(910-graphTop)}}};
 try{
 x.fillStyle=BG;x.fillRect(0,0,1080,1350);
 const txt=(s,px,py,size=26,color=FG,family='sans-serif')=>{x.font=`400 ${size}px ${family}`;x.fillStyle=color;x.fillText(s,px,py)};
 const wrap=(s,px,py,w,size,lines=2,color=FG,keepTail=false)=>{x.font=`400 ${size}px sans-serif`;const chars=segments(String(s)),tail=keepTail?segments(String(s)).slice(-16).join(''):'';let used=0;for(let row=0;row<lines&&chars.length;row++){let units=[];while(chars.length&&x.measureText(units.join('')+chars[0]).width<=w)units.push(chars.shift());
  // Prefer English word boundaries, retaining grapheme safety for Japanese/emoji.
  if(chars.length&&row<lines-1&&/[A-Za-z]/.test(chars[0])&&/[A-Za-z]$/.test(units.join(''))){const last=units.lastIndexOf(' ');if(last>0){chars.unshift(...units.splice(last+1));units.pop()}}
  if(row===lines-1&&chars.length){const suffix='…'+tail;while(units.length&&x.measureText(units.join('')+suffix).width>w)units.pop();units.push(suffix)}
  txt(units.join('').trimEnd(),px,py+row*(size+5),size,color);while(chars[0]===' ')chars.shift();used++}return used};
 const rule=y=>{x.strokeStyle='#414d5d';x.lineWidth=1.5;x.beginPath();x.moveTo(70,y);x.lineTo(1010,y);x.stroke()};
 const stars=(value,px,py,size)=>{const color=value>=4.3?'#E08AA1':'#e9bc78';for(let k=0;k<5;k++){x.save();x.translate(px+k*size,py);x.scale(size/24,size/24);const path=new Path2D(STAR_PATH);x.fillStyle='#596675';x.fill(path);x.save();x.beginPath();x.rect(0,0,24*Math.max(0,Math.min(1,value-k)),24);x.clip();x.fillStyle=color;x.fill(path);x.restore();x.restore()}};
 txt(mode+' Listening Report',70,106,50);txt(model.range.start+' — '+model.range.last,70,155,27,MUTED);if(model.range.ongoing)txt(lang==='ja'?'集計途中':'In progress',800,155,25,BLUE);rule(193);
 for(const [px,n,label] of [[70,model.total,'Albums'],[570,model.artists,'Artists']]){txt(String(n),px,302,94);const offset=x.measureText(String(n)).width;txt(label,px+offset+24,300,32,MUTED)}
 txt('Top Albums',70,385,32);
 const ratings=[];
 const count=monthly?5:3,gap=monthly?18:26,w=(940-gap*(count-1))/count;
 for(const [i,row] of model.top.entries()){const r=row.record,px=70+i*(w+gap),py=420;let src=r.photo;if(!src&&external&&r.id)src='https://coverartarchive.org/release-group/'+encodeURIComponent(r.id)+'/front-250';check();const img=src?await resources.image(src,signal,external):null;check();
  x.fillStyle='#303b49';x.fillRect(px,py,w,w);if(img){const side=Math.min(img.naturalWidth,img.naturalHeight);x.drawImage(img,(img.naturalWidth-side)/2,(img.naturalHeight-side)/2,side,side,px,py,w,w)}else{txt('♫',px+w*.4,py+w*.6,40,MUTED)}

  const titleY=py+w+34,titleSize=monthly?25:29,titleLines=monthly?(score?3:4):2;
  // Keep title/artist close; only long text consumes the additional line budget.
  const used=wrap(r.title||(lang==='ja'?'タイトル未設定':'Untitled'),px,titleY,w,titleSize,titleLines);
  const artistY=titleY+used*(titleSize+5)+10;
  const artistSize=monthly?22:24,artistLines=monthly?(score?3:3):2;
  const artistUsed=wrap(r.artist||(lang==='ja'?'アーティスト不明':'Unknown Artist'),px,artistY,w,artistSize,Math.max(1,Math.min(artistLines,Math.floor((graphTop-55-artistY)/(artistSize+5))+1)),MUTED);
  if(score)ratings.push({value:row.score,x:px,y:Math.min(graphTop-(monthly?65:40),artistY+(artistUsed-1)*(artistSize+5)+22)});

 }
 const ratingY=Math.max(0,...ratings.map(r=>r.y));for(const r of ratings){const sz=monthly?28:32;stars(r.value,r.x,ratingY,sz);if(monthly)txt(r.value.toFixed(1)+'/5',r.x,ratingY+55,24);else txt(r.value.toFixed(1)+'/5',r.x+5*sz+10,ratingY+27,26)}
 if(!model.top.length)txt(lang==='ja'?'評価済み作品なし':'No rated albums',70,520,30,MUTED);
 rule(graphTop);txt('Genres',70,graphTop+43,30);if(labels)txt('Top Labels',570,graphTop+43,30);
 const total=model.genreTotal,slices=model.genres;
 const colors=globalThis.MLAInsights.colors,cx=labels?165:265,cy=(graphTop+1220)/2+10,radius=labels?80:96,line=labels?35:38;let angle=-Math.PI/2;
 for(const [i,r] of slices.entries()){const next=angle+r.count/total*Math.PI*2,color=r.other?globalThis.MLAInsights.otherColor:colors[i];x.beginPath();x.arc(cx,cy,radius,angle,next);x.lineWidth=line;x.strokeStyle=color;x.stroke();angle=next;
  const lx=labels?290:470,yy=graphTop+81+i*36;x.fillStyle=color;x.fillRect(lx,yy-17,18,18);const percentage=(r.count/total*100).toFixed(1)+'%';wrap(r.other?(lang==='ja'?'その他':'Others'):r.name,lx+30,yy,labels?130:330,22,1);txt(percentage,labels?460:860,yy,22,MUTED)}
 if(!total)txt(lang==='ja'?'データなし':'No data',70,graphTop+150,24,MUTED);
 if(labels){const rows=model.labels,max=rows[0]?.count||1;for(const [i,r] of rows.entries()){const yy=graphTop+69+i*48;x.font='400 22px sans-serif';const long=x.measureText(r.name).width>392;wrap(r.name,570,yy,392,long?18:22,long?2:1,FG,true);txt(String(r.count),985,yy,22,MUTED);x.fillStyle=BLUE;x.fillRect(570,yy+(long?30:9),440*r.count/max,long?4:8)}if(!rows.length)txt(lang==='ja'?'データなし':'No data',570,graphTop+150,24,MUTED)}
 rule(1220);x.font='400 39px "Josefin Sans"';const brandText='My Listening Archive',tw=x.measureText(brandText).width,bh=38,bw=bh*137.863/211.133,left=(1080-tw-bw-16)/2;
 txt(brandText,left,1283,39,FG,'"Josefin Sans"');x.drawImage(symbol,left+tw+16,1251,bw,bh);x.font='400 23px sans-serif';const domain='mylisteningarchive.com';txt(domain,(1080-x.measureText(domain).width)/2,1323,23,MUTED);check();

 const blob=await new Promise((resolve,reject)=>{try{c.toBlob(b=>b?resolve(b):reject(Error('PNG encode returned null')),'image/png')}catch(e){reject(e)}});
 const file=new File([blob],`mla-${mode.toLowerCase()}-${model.range.start}.png`,{type:'image/png'});
 return {blob,file,trace};
 }finally{c.width=c.height=1}
}
globalThis.MLAReportsRenderer={VERSION:1,render,createResources,STAR_PATH};
})();
