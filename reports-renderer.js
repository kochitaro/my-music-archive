/* Report Canvas renderer, adapted from the validated Stage 2 prototype. No persistence or telemetry. */
(()=>{'use strict';
const BG='#11151b',FG='#f0f1f3',MUTED='#a1adbc';
const STAR_PATH='M12 2.5 14.94 8.47 21.53 9.43 16.77 14.07 17.89 20.63 12 17.53 6.11 20.63 7.23 14.07 2.47 9.43 9.06 8.47Z';

const segments=s=>typeof Intl.Segmenter==='function'?[...new Intl.Segmenter(undefined,{granularity:'grapheme'}).segment(s)].map(x=>x.segment):Array.from(s);
async function loadSafe(src,signal,timeout=6000){return new Promise(resolve=>{const img=new Image();let settled=false;const done=result=>{if(settled)return;settled=true;clearTimeout(timer);signal?.removeEventListener('abort',abort);img.onload=img.onerror=null;if(!result)img.removeAttribute('src');resolve(result)};const abort=()=>done(null),timer=setTimeout(abort,timeout);if(signal?.aborted){abort();return}signal?.addEventListener('abort',abort,{once:true});if(/^https?:/i.test(src)){img.crossOrigin='anonymous';img.referrerPolicy='no-referrer'}img.onload=()=>done(img);img.onerror=abort;img.src=src})}
function createResources(){const cache=new Map();return {async image(src,signal,external=true){if(!external&&/^https?:/i.test(src))return null;if(cache.has(src))return cache.get(src);const img=await loadSafe(src,signal);if(signal?.aborted)return null;if(cache.size>=10){const first=cache.keys().next().value;cache.get(first)?.removeAttribute('src');cache.delete(first)}cache.set(src,img);return img},dispose(){for(const img of cache.values())img?.removeAttribute('src');cache.clear()}}}

let brandPromise;
async function brand(){if(!brandPromise)brandPromise=(async()=>{const font=new FontFace('Josefin Sans','url(josefin-sans.woff2)',{weight:'400'});await font.load();document.fonts.add(font);await document.fonts.load('400 39px "Josefin Sans"');await document.fonts.ready;const img=await loadSafe('B-4.svg');if(!img)throw Error('Official B-4 unavailable');return img})();return brandPromise.catch(error=>{brandPromise=null;throw error})}
async function render({model,lang='ja',score=true,resources,signal,external=true}){
 const mode=model.range.mode==='monthly'?'Monthly':'Weekly',symbol=await brand(),c=document.createElement('canvas');c.width=1080;c.height=1350;const x=c.getContext('2d');
 const check=()=>{if(signal?.aborted)throw new DOMException('Aborted','AbortError')};check();
 const trace={cards:[],imageSize:[1080,1350]},artworks=[];
 try{
 x.fillStyle=BG;x.fillRect(0,0,1080,1350);
 const txt=(s,px,py,size=26,color=FG,family='sans-serif')=>{x.font=`400 ${size}px ${family}`;x.fillStyle=color;x.fillText(s,px,py)};
 function lines(value,width,size,max){x.font=`400 ${size}px sans-serif`;const chars=segments(String(value)),rows=[];while(chars.length&&rows.length<max){let row=[];while(chars.length&&x.measureText(row.join('')+chars[0]).width<=width)row.push(chars.shift());if(!row.length)row.push(chars.shift());if(chars.length&&rows.length<max-1&&/[A-Za-z]/.test(chars[0])&&/[A-Za-z]$/.test(row.join(''))){const last=row.lastIndexOf(' ');if(last>0){chars.unshift(...row.splice(last+1));row.pop()}}if(rows.length===max-1&&chars.length){while(row.length&&x.measureText(row.join('')+'…').width>width)row.pop();row.push('…')}rows.push(row.join('').trimEnd());while(chars[0]===' ')chars.shift()}return rows}
 const drawLines=(rows,px,py,size,color=FG)=>{rows.forEach((text,i)=>txt(text,px,py+i*(size+6),size,color));return py+(rows.length-1)*(size+6)};
 const rule=y=>{x.strokeStyle='#414d5d';x.lineWidth=1.5;x.beginPath();x.moveTo(70,y);x.lineTo(1010,y);x.stroke()};
 function stars(value,px,py,size){for(let k=0;k<5;k++){x.save();x.translate(px+k*size,py);x.scale(size/24,size/24);const path=new Path2D(STAR_PATH);x.fillStyle='#596675';x.fill(path);x.save();x.beginPath();x.rect(0,0,24*Math.max(0,Math.min(1,value-k)),24);x.clip();x.fillStyle=value>=4.3?'#E08AA1':'#e9bc78';x.fill(path);x.restore();x.restore()}}
 txt(mode+' Listening Report',70,96,48);txt(model.range.start+' — '+model.range.last,70,146,27,MUTED);if(model.range.ongoing)txt(lang==='ja'?'集計途中':'In progress',800,146,25,'#97C4CE');rule(179);
 for(const [px,count,label] of [[70,model.total,'Albums'],[570,model.artists,'Artists']]){txt(String(count),px,272,76);const offset=x.measureText(String(count)).width;txt(label,px+offset+20,270,30,MUTED)}
 txt('Top Albums',70,330,32);
 const top=model.top.slice(0,5),solo=top.length===1;
 for(const [i,row] of top.entries()){
  check();const r=row.record;let src=r.photo;if(!src&&external&&r.id)src='https://coverartarchive.org/release-group/'+encodeURIComponent(r.id)+'/front-250';const img=src?await resources.image(src,signal,external):null;check();artworks.push(img);
  const featured=i===0,n=top.length-1,size=featured?(solo?470:390):217,py=featured?(solo?460:362):796,px=featured?70:70+(940-(n*217+(n-1)*24))/2+(i-1)*241;
  x.fillStyle='#303b49';x.fillRect(px,py,size,size);if(img){const side=Math.min(img.naturalWidth,img.naturalHeight);x.drawImage(img,(img.naturalWidth-side)/2,(img.naturalHeight-side)/2,side,side,px,py,size,size)}else{txt('♫',px+size*.4,py+size*.6,featured?60:40,MUTED)}
  const textX=featured?px+size+40:px,width=featured?1010-textX:size,titleSize=featured?36:25,artistSize=featured?28:22;
  const titleRows=lines(r.title||(lang==='ja'?'タイトル未設定':'Untitled'),width,titleSize,featured?3:2),artistRows=lines(r.artist||(lang==='ja'?'アーティスト不明':'Unknown Artist'),width,artistSize,featured?3:(score?2:3));
  const blockHeight=titleRows.length*(titleSize+6)+12+artistRows.length*(artistSize+6)+(score?80:0);
  const titleY=featured?py+(size-blockHeight)/2+titleSize:1047;
  const titleEnd=drawLines(titleRows,textX,titleY,titleSize),artistY=titleEnd+titleSize+12,artistEnd=drawLines(artistRows,textX,artistY,artistSize,MUTED);
  let scoreY=null;if(score){scoreY=featured?artistEnd+26:1172;const starSize=featured?34:25;stars(row.score,textX,scoreY,starSize);if(featured)txt(row.score.toFixed(1)+'/5',textX,scoreY+65,28);else txt(row.score.toFixed(1)+'/5',textX+starSize*5+8,scoreY+23,23)}
  trace.cards.push({entryId:r.entryId,x:px,y:py,size,textX,width,titleY,titleEnd,artistY,artistEnd,scoreY});
 }
 if(!top.length){const message=lang==='ja'?'評価済み作品なし':'No rated albums';x.font='400 32px sans-serif';txt(message,(1080-x.measureText(message).width)/2,725,32,MUTED)}
 rule(1235);x.font='400 39px "Josefin Sans"';const brandText='My Listening Archive',tw=x.measureText(brandText).width,bh=38,bw=bh*137.863/211.133,left=(1080-tw-bw-16)/2;txt(brandText,left,1300,39,FG,'"Josefin Sans"');x.drawImage(symbol,left+tw+16,1268,bw,bh);check();
 const blob=await new Promise((resolve,reject)=>{try{c.toBlob(b=>b?resolve(b):reject(Error('PNG encode returned null')),'image/png')}catch(e){reject(e)}});
 return {blob,file:new File([blob],`mla-${mode.toLowerCase()}-${model.range.start}.png`,{type:'image/png'}),trace,artworks};
 }finally{c.width=c.height=1}
}
globalThis.MLAReportsRenderer={VERSION:3,render,createResources,STAR_PATH};
})();
