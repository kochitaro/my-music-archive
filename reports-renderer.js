/* Report Canvas renderer, adapted from the validated Stage 2 prototype. No persistence or telemetry. */
(()=>{'use strict';
const BG='#11151b',FG='#f0f1f3',MUTED='#a1adbc';
const STAR_PATH='M12 2.5 14.94 8.47 21.53 9.43 16.77 14.07 17.89 20.63 12 17.53 6.11 20.63 7.23 14.07 2.47 9.43 9.06 8.47Z';

const segments=s=>typeof Intl.Segmenter==='function'?[...new Intl.Segmenter(undefined,{granularity:'grapheme'}).segment(s)].map(x=>x.segment):Array.from(s);
async function loadSafe(src,signal,timeout=6000){return new Promise(resolve=>{const img=new Image();let settled=false;const done=result=>{if(settled)return;settled=true;clearTimeout(timer);signal?.removeEventListener('abort',abort);img.onload=img.onerror=null;if(!result)img.removeAttribute('src');resolve(result)};const abort=()=>done(null),timer=setTimeout(abort,timeout);if(signal?.aborted){abort();return}signal?.addEventListener('abort',abort,{once:true});if(/^https?:/i.test(src)){img.crossOrigin='anonymous';img.referrerPolicy='no-referrer'}img.onload=()=>done(img);img.onerror=abort;img.src=src})}
function createResources(){
 const SOURCE_LIMIT=10,SOURCE_BYTES=16*1024*1024,THUMB_LIMIT=24,THUMB_SIZE=168,LIMIT=2;
 const sources=new Map(),thumbs=new Map(),jobs=new Map(),active=new Set();
 let sourceBytes=0,thumbBytes=0,sequence=0,pumpTimer=0,disposed=false,peak=0;
 const touch=(map,key)=>{const value=map.get(key);map.delete(key);map.set(key,value);return value};
 function remember(map,key,value,bytes,limit,budget){
  if(map.has(key)){const old=map.get(key);if(map===sources)sourceBytes-=old.bytes;else thumbBytes-=old.bytes;map.delete(key)}
  map.set(key,{value,bytes});if(map===sources)sourceBytes+=bytes;else thumbBytes+=bytes;
  while(map.size>limit||(map===sources?sourceBytes:thumbBytes)>budget){const first=map.keys().next().value,old=map.get(first);map.delete(first);if(map===sources)sourceBytes-=old.bytes;else thumbBytes-=old.bytes}
  // Dropping a cache reference must never invalidate an Image held by another consumer.
 }
 function thumbnail(src,img,refresh=false){
  if(refresh&&thumbs.has(src)){thumbBytes-=thumbs.get(src).bytes;thumbs.delete(src)}
  if(thumbs.has(src))return touch(thumbs,src).value;
  if(disposed)return null;
  let value=null,bytes=0;
  if(img){const c=document.createElement('canvas');c.width=c.height=THUMB_SIZE;const side=Math.min(img.naturalWidth,img.naturalHeight);try{c.getContext('2d').drawImage(img,(img.naturalWidth-side)/2,(img.naturalHeight-side)/2,side,side,0,0,THUMB_SIZE,THUMB_SIZE);value=c;bytes=THUMB_SIZE*THUMB_SIZE*4}catch{c.width=c.height=1}}
  remember(thumbs,src,value,bytes,THUMB_LIMIT,THUMB_LIMIT*THUMB_SIZE*THUMB_SIZE*4);return value;
 }
 function peek(src){
  if(thumbs.has(src)){if(sources.has(src))touch(sources,src);return {image:touch(thumbs,src).value}}
  if(sources.has(src))return {image:thumbnail(src,touch(sources,src).value)};
  return undefined;
 }
 const priority=job=>Math.max(-1,...[...job.users].map(user=>user.priority));
 function later(){if(disposed||pumpTimer)return;pumpTimer=setTimeout(()=>{pumpTimer=0;pump()},0)}
 function stop(job,requeue=false){
  ++job.attempt;active.delete(job);job.controller?.abort();job.controller=null;
  if(requeue&&job.users.size){job.state='queued'}else{job.state='done';if(jobs.get(job.src)===job)jobs.delete(job.src)}
 }
 function completeUser(user,value){if(user.done)return;user.done=true;user.signal?.removeEventListener('abort',user.abort);user.job?.users.delete(user);user.resolve(value)}
 function start(job){
  job.state='running';const attempt=++job.attempt;job.controller=new AbortController();active.add(job);peak=Math.max(peak,active.size);
  loadSafe(job.src,job.controller.signal).then(img=>{
   if(disposed||job.attempt!==attempt)return;
   active.delete(job);jobs.delete(job.src);job.state='done';
   const bytes=img?img.naturalWidth*img.naturalHeight*4:0;remember(sources,job.src,img,bytes,SOURCE_LIMIT,SOURCE_BYTES);thumbnail(job.src,img,true);
   for(const user of [...job.users])completeUser(user,img);later();
  });
 }
 function pump(){
  if(disposed)return;
  const queued=()=>[...jobs.values()].filter(job=>job.state==='queued'&&job.users.size).sort((a,b)=>priority(b)-priority(a)||a.order-b.order);
  let queue=queued();
  // A visible/PNG consumer can preempt a prefetch-only request. Keep its leases queued.
  while(queue.length){const urgent=priority(queue[0]);if(queue.filter(job=>priority(job)===urgent).length<=LIMIT-active.size)break;const victim=[...active].filter(job=>priority(job)<urgent).sort((a,b)=>priority(a)-priority(b))[0];if(!victim)break;stop(victim,true);queue=queued()}
  // Reserve capacity for an arriving visible consumer; at most one prefetch in flight.
  const low=[...active].filter(job=>priority(job)<=0);while(low.length>1)stop(low.pop(),true);
  for(const job of queued()){
   if(active.size>=LIMIT)break;
   if(priority(job)<=0&&[...active].some(running=>priority(running)<=0))continue;
   start(job);
  }
 }
 function acquire(src,signal,external=true,requestedPriority=3){
  if(disposed||signal?.aborted||(!external&&/^https?:/i.test(src)))return {promise:Promise.resolve(null),release(){},setPriority(){}};
  if(sources.has(src))return {promise:Promise.resolve(touch(sources,src).value),release(){},setPriority(){}};
  let job=jobs.get(src);if(!job){job={src,users:new Set(),state:'queued',controller:null,attempt:0,order:sequence++};jobs.set(src,job)}
  let resolve;const promise=new Promise(done=>resolve=done),user={job,resolve,signal,priority:requestedPriority,done:false,abort:null};
  const release=()=>{if(user.done)return;completeUser(user,null);if(!job.users.size)stop(job);later()};user.abort=release;job.users.add(user);signal?.addEventListener('abort',release,{once:true});later();
  return {promise,release,setPriority(value){if(user.done)return;user.priority=value;later()}};
 }
 const api={acquire,image(src,signal,external=true,requestedPriority=3){return api.acquire(src,signal,external,requestedPriority).promise},peek,thumbnail,
  stats(){return {active:active.size,peakActive:peak,pending:jobs.size,decodedCount:sources.size,decodedBytes:sourceBytes,thumbnailCount:thumbs.size,thumbnailBytes:thumbBytes,concurrencyLimit:LIMIT,decodedLimit:SOURCE_LIMIT,decodedByteLimit:SOURCE_BYTES,thumbnailLimit:THUMB_LIMIT}},
  dispose(){if(disposed)return;disposed=true;clearTimeout(pumpTimer);for(const job of [...jobs.values()]){stop(job);for(const user of [...job.users])completeUser(user,null)}jobs.clear();sources.clear();thumbs.clear();sourceBytes=thumbBytes=0}
 };return api;
}

let brandPromise;
async function brand(){if(!brandPromise)brandPromise=(async()=>{const font=new FontFace('Josefin Sans','url(josefin-sans.woff2)',{weight:'400'});await font.load();document.fonts.add(font);await document.fonts.load('400 39px "Josefin Sans"');await document.fonts.ready;const img=await loadSafe('B-4.svg');if(!img)throw Error('Official B-4 unavailable');return img})();return brandPromise.catch(error=>{brandPromise=null;throw error})}
async function render({model,score=true,resources,signal,external=true}){
 const yearly=model.range.mode==='yearly',mode=yearly?'Yearly':model.range.mode==='monthly'?'Monthly':'Weekly',symbol=await brand(),c=document.createElement('canvas');c.width=1080;c.height=yearly?1512:1350;const x=c.getContext('2d');
 const check=()=>{if(signal?.aborted)throw new DOMException('Aborted','AbortError')};check();
 const trace={cards:[],imageSize:[1080,c.height],rowRules:[],summaryVisible:!yearly||!model.releaseOnly};
 try{
 x.fillStyle=BG;x.fillRect(0,0,1080,c.height);
 const txt=(s,px,py,size=26,color=FG,family='sans-serif')=>{x.font=`400 ${size}px ${family}`;x.fillStyle=color;x.fillText(s,px,py)};
 function lines(value,width,size,max){x.font=`400 ${size}px sans-serif`;const chars=segments(String(value)),rows=[];while(chars.length&&rows.length<max){let row=[];while(chars.length&&x.measureText(row.join('')+chars[0]).width<=width)row.push(chars.shift());if(!row.length)row.push(chars.shift());if(chars.length&&rows.length<max-1&&/[A-Za-z]/.test(chars[0])&&/[A-Za-z]$/.test(row.join(''))){const last=row.lastIndexOf(' ');if(last>0){chars.unshift(...row.splice(last+1));row.pop()}}if(rows.length===max-1&&chars.length){while(row.length&&x.measureText(row.join('')+'…').width>width)row.pop();row.push('…')}rows.push(row.join('').trimEnd());while(chars[0]===' ')chars.shift()}return rows}
 // AOTY-only wrapping: keep closing marks off new lines and avoid a one-character tail.
 function aotyLines(value,width,size,max){
  x.font=`400 ${size}px sans-serif`;const chars=segments(String(value)),rows=[];
  const noStart=/^[、。，．・：；？！ー〜～…‥ゝゞ々ヽヾぁぃぅぇぉっゃゅょゎァィゥェォッャュョヮヵヶ)\]）］｝〕〉》」』】〙〗’”｠»,.;:!?]/u,noEnd=/^[([{（［｛〔〈《「『【〘〖‘“｟«]/u,latin=/[A-Za-z0-9]/;
  const fits=row=>x.measureText(row.join('')).width<=width;
  while(chars.length&&rows.length<max){
   while(chars[0]===' ')chars.shift();if(!chars.length)break;
   let row=[];while(chars.length&&fits([...row,chars[0]]))row.push(chars.shift());if(!row.length)row.push(chars.shift());
   if(chars.length&&rows.length<max-1){
    if(latin.test(chars[0])&&latin.test(row.at(-1))){const last=row.lastIndexOf(' ');if(last>0){chars.unshift(...row.splice(last+1));row.pop()}}
    while(row.length>1&&(noStart.test(chars[0])||noEnd.test(row.at(-1))))chars.unshift(row.pop());
    const tail=chars.filter(c=>c!==' ');
    if(tail.length===1&&row.length>1){
     const space=row.lastIndexOf(' '),word=space>0?row.slice(space+1):[];
     if(latin.test(tail[0])&&word.length&&fits([...word,' ',...tail])){row=row.slice(0,space);chars.splice(0,chars.length,...word,' ',...tail)}
     else if(!latin.test(tail[0])||space<0){chars.unshift(row.pop());while(row.length>1&&noStart.test(chars[0]))chars.unshift(row.pop())}
    }
   }
   if(rows.length===max-1&&chars.length){while(row.length&&(!fits([...row,'…'])||noEnd.test(row.at(-1))))row.pop();row.push('…')}
   rows.push(row.join('').trimEnd());
  }
  return rows;
 }
 const aotyDraw=(rows,px,py,size,color,leading)=>rows.forEach((text,i)=>txt(text,px,py+i*(size+leading),size,color));
 const drawLines=(rows,px,py,size,color=FG)=>{rows.forEach((text,i)=>txt(text,px,py+i*(size+6),size,color));return py+(rows.length-1)*(size+6)};
 const rule=y=>{x.strokeStyle='#414d5d';x.lineWidth=1.5;x.beginPath();x.moveTo(yearly?48:70,y);x.lineTo(yearly?1032:1010,y);x.stroke()};
 function summary(){
  const left=yearly?48:70,right=1080-left,numberY=yearly?198:272,labelY=numberY-2,numberSize=yearly?54:76,labelSize=yearly?26:30,gap=yearly?18:20;
  let top=Infinity,bottom=-Infinity;
  for(const [center,count,label] of [[(left+540)/2,model.total,'Albums'],[(540+right)/2,model.artists,'Artists']]){
   x.font=`400 ${numberSize}px sans-serif`;const number=x.measureText(String(count));x.font=`400 ${labelSize}px sans-serif`;const name=x.measureText(label),start=center-(number.width+gap+name.width)/2;
   txt(String(count),start,numberY,numberSize);txt(label,start+number.width+gap,labelY,labelSize,MUTED);
   top=Math.min(top,numberY-number.actualBoundingBoxAscent,labelY-name.actualBoundingBoxAscent);bottom=Math.max(bottom,numberY+number.actualBoundingBoxDescent,labelY+name.actualBoundingBoxDescent);
  }
  rule(yearly?210:291);x.beginPath();x.moveTo(540,Math.floor(top-4));x.lineTo(540,Math.ceil(bottom+4));x.stroke();
 }
 function stars(value,px,py,size){for(let k=0;k<5;k++){x.save();x.translate(px+k*size,py);x.scale(size/24,size/24);const path=new Path2D(STAR_PATH);x.fillStyle='#596675';x.fill(path);x.save();x.beginPath();x.rect(0,0,24*Math.max(0,Math.min(1,value-k)),24);x.clip();x.fillStyle=value>=4.3?'#E08AA1':'#e9bc78';x.fill(path);x.restore();x.restore()}}
 if(yearly){
  if(model.releaseOnly){txt('AOTY '+model.releaseYear,48,100,76);rule(128)}
  else{
   txt('Yearly Listening Report',48,70,48);txt(String(model.releaseYear),48,112,27,MUTED);
   rule(140);summary();
   txt('Top Albums',48,248,32);
  }
 }else{
  txt(mode+' Listening Report',70,96,48);txt(model.range.start+' — '+model.range.last,70,146,27,MUTED);if(model.range.ongoing)txt('In Progress',800,146,25,'#97C4CE');rule(179);
  summary();
  txt(model.topTitle,70,330,32);
 }
 const top=model.top.slice(0,yearly?10:5),solo=top.length===1;
 const aoty=[];
 if(yearly&&top.length){
  const rowCount=top.length>6?3:top.length>3?2:1,filtered=model.releaseOnly,headerShift=filtered?0:10;let artTop=filtered?176:302;
  for(let group=0;group<rowCount;group++){
   const begin=[0,3,6][group],count=Math.min([3,3,4][group],top.length-begin);
   const sizes=group===0?(filtered?Array(count).fill(296):solo?[470]:rowCount===1?[332,304,304]:rowCount===2?[320,296,296]:[280,256,256]):Array(count).fill(group===1?(rowCount===2?(filtered?280:256):(filtered?240:216)):(filtered?212:192));
   const maxSize=Math.max(...sizes.slice(0,count)),size=sizes[0],gap=group===0?(count>1?(984-sizes.slice(0,count).reduce((a,b)=>a+b,0))/(count-1):0):(984-size*(group===1?3:4))/(group===1?2:3),cards=[];
   for(let index=0;index<count;index++){
    const i=begin+index,r=top[i].record,size=sizes[index],px=group===0?48+sizes.slice(0,index).reduce((a,b)=>a+b,0)+index*gap:(1080-count*size-(count-1)*gap)/2+index*(size+gap),py=artTop+maxSize-size;
    const titleSize=[26,24,23][group],artistSize=[23,22,21][group],titleRows=aotyLines(r.title||'Untitled',size,titleSize,2),artistRows=aotyLines(r.artist||'Unknown Artist',size,artistSize,titleRows.length===1?2:1);
    const titleY=artTop+maxSize+titleSize+4,titleEnd=titleY+(titleRows.length-1)*(titleSize+2),artistY=titleEnd+artistSize+2,artistEnd=artistY+(artistRows.length-1)*(artistSize+3);
    cards.push({entryId:r.entryId,x:px,y:py,size,textX:px,width:size,titleY,titleEnd,artistY,artistEnd,group,titleRows,artistRows,titleSize,artistSize,rank:i+1,rankingRank:top[i].rank,rankX:px,rankY:py-(group===0?12:6),rankSize:group===0?32:24});
   }
   const artistEnd=Math.max(...cards.map(card=>card.artistEnd)),scoreY=score?artistEnd+8:null,starSize=group===0?22:20,infoBottom=score?scoreY+starSize+5:artistEnd+8;
   for(const card of cards){card.scoreY=scoreY;card.starSize=starSize;aoty.push(card)}
   if(group<rowCount-1){trace.rowRules.push({afterGroup:group,y:infoBottom+(filtered?8:4)});artTop=infoBottom+40}
   else{
    // Redistribute row whitespace without moving the bottom row or footer.
    const slack=Math.max(0,1398+headerShift-infoBottom),offset=rowCount<3?slack/2-headerShift:0,extra=rowCount===3?Math.min(filtered?58:32,slack/2)-headerShift/2:0;
    for(const card of aoty){const dy=offset+extra*card.group;for(const key of ['y','titleY','titleEnd','artistY','artistEnd','rankY'])card[key]+=dy;if(card.scoreY!==null)card.scoreY+=dy}
    for(const separator of trace.rowRules)separator.y+=offset+extra*separator.afterGroup;
   }
  }
 }
 for(const [i,row] of top.entries()){
  check();const r=row.record;let src=r.photo;if(!src&&external&&r.id)src='https://coverartarchive.org/release-group/'+encodeURIComponent(r.id)+'/front-250';const img=src?await resources.image(src,signal,external):null;check();if(src)resources.thumbnail(src,img);
  if(yearly){
   const card=aoty[i],{x:px,y:py,size,titleRows,artistRows,titleY,artistY,titleSize,artistSize,scoreY,starSize}=card;
   txt(String(card.rank),card.rankX,card.rankY,card.rankSize,'#97C4CE');
   x.fillStyle='#303b49';x.fillRect(px,py,size,size);if(img){const side=Math.min(img.naturalWidth,img.naturalHeight);x.drawImage(img,(img.naturalWidth-side)/2,(img.naturalHeight-side)/2,side,side,px,py,size,size)}else txt('♫',px+size*.4,py+size*.6,40,MUTED);
   aotyDraw(titleRows,px,titleY,titleSize,FG,2);aotyDraw(artistRows,px,artistY,artistSize,MUTED,3);
   if(score){stars(row.score,px,scoreY,starSize);txt(row.score.toFixed(1)+'/5',px+starSize*5+8,scoreY+starSize,22)}
   trace.cards.push(card);
  }else{
  const featured=i===0,n=top.length-1,size=featured?(solo?470:390):217,py=featured?(solo?460:362):796,px=featured?70:70+(940-(n*217+(n-1)*24))/2+(i-1)*241;
  x.fillStyle='#303b49';x.fillRect(px,py,size,size);if(img){const side=Math.min(img.naturalWidth,img.naturalHeight);x.drawImage(img,(img.naturalWidth-side)/2,(img.naturalHeight-side)/2,side,side,px,py,size,size)}else{txt('♫',px+size*.4,py+size*.6,featured?60:40,MUTED)}
  const textX=featured?px+size+40:px,width=featured?1010-textX:size,titleSize=featured?36:25,artistSize=featured?28:22;
  const titleRows=lines(r.title||'Untitled',width,titleSize,featured?3:2),artistRows=lines(r.artist||'Unknown Artist',width,artistSize,featured?3:(score?2:3));
  const blockHeight=titleRows.length*(titleSize+6)+12+artistRows.length*(artistSize+6)+(score?80:0);
  const titleY=featured?py+(size-blockHeight)/2+titleSize:1047;
  const titleEnd=drawLines(titleRows,textX,titleY,titleSize),artistY=titleEnd+titleSize+12,artistEnd=drawLines(artistRows,textX,artistY,artistSize,MUTED);
  let scoreY=null;if(score){scoreY=featured?artistEnd+26:1172;const starSize=featured?34:25;stars(row.score,textX,scoreY,starSize);if(featured)txt(row.score.toFixed(1)+'/5',textX,scoreY+65,28);else txt(row.score.toFixed(1)+'/5',textX+starSize*5+8,scoreY+23,23)}
  trace.cards.push({entryId:r.entryId,x:px,y:py,size,textX,width,titleY,titleEnd,artistY,artistEnd,scoreY});
  }
 }
 if(!top.length){const message='No rated albums';x.font='400 32px sans-serif';txt(message,(1080-x.measureText(message).width)/2,yearly?810:725,32,MUTED)}
 if(yearly)for(const separator of trace.rowRules){x.strokeStyle='#34414f';x.lineWidth=1;x.beginPath();x.moveTo(48,separator.y);x.lineTo(1032,separator.y);x.stroke()}
 rule(yearly?1420:1235);x.font='400 39px "Josefin Sans"';const brandText='My Listening Archive',tw=x.measureText(brandText).width,bh=38,bw=bh*137.863/211.133,left=(1080-tw-bw-16)/2;txt(brandText,left,yearly?1468:1300,39,FG,'"Josefin Sans"');x.drawImage(symbol,left+tw+16,yearly?1436:1268,bw,bh);check();
 const blob=await new Promise((resolve,reject)=>{try{c.toBlob(b=>b?resolve(b):reject(Error('PNG encode returned null')),'image/png')}catch(e){reject(e)}});
 return {blob,file:new File([blob],`mla-${mode.toLowerCase()}-${model.range.start}.png`,{type:'image/png'}),trace};
 }finally{c.width=c.height=1}
}
globalThis.MLAReportsRenderer={VERSION:8,render,createResources,STAR_PATH};
})();
