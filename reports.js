/* Report modal: one read-only model, separate reading view and prepared PNG. */
(()=>{'use strict';
let active=null,sessionPreferences=null;
const VERSION=9;
function open({mode='weekly',getRecords,getLanguage,openRecord,now=()=>new Date()}){
 if(active){active.focus();return}
 const M=globalThis.MLAReportsModel,R=globalThis.MLAReportsRenderer;
 const language=()=>getLanguage()==='ja'?'ja':'en',t=(ja,en)=>language()==='ja'?ja:en;
 if(M?.VERSION!==5||R?.VERSION!==VERSION||!globalThis.MLAInsights?.aggregate){alert(t('レポート機能を読み込めません。ページを再読み込みしてください。','Reports could not be loaded. Please reload the page.'));return}
 const el=(tag,cls,value)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(value!==undefined)n.textContent=value;return n};
 const svg=(tag,attrs={})=>{const n=document.createElementNS('http://www.w3.org/2000/svg',tag);for(const [key,value] of Object.entries(attrs))n.setAttribute(key,value);return n};
 function icon(path){const n=svg('svg',{viewBox:'0 0 24 24',fill:'none',stroke:'currentColor','stroke-width':1.7,'stroke-linecap':'round','stroke-linejoin':'round','aria-hidden':'true',focusable:'false'});n.append(svg('path',{d:path}));return n}
 function readPreferences(){if(sessionPreferences)return M.settings(sessionPreferences);try{return M.settings(JSON.parse(localStorage.getItem(M.SETTINGS_KEY)))}catch{return M.settings(null)}}
 let coverCleanup=null,coverPause=null,yearlyVisible=30,readingKey=null,renderedModel=null,detailPending=false,detailAbort=null,pendingRestore=null,backdropPointer=null;
 let preferences=readPreferences(),anchor=M.today(now()),range=M.period(mode,anchor,anchor),epoch=0,timer=0,abort=null,prepared=null,url=null,sharing=false,closed=false,resources=R.createResources(),preferenceFailure=!!sessionPreferences;
 const previousFocus=document.activeElement,scroll={x:scrollX,y:scrollY},shell=document.querySelector('main.shell'),wasInert=shell?.inert;
 const bodyStyle={position:document.body.style.position,top:document.body.style.top,width:document.body.style.width};
 const modal=el('div','modal open report-modal'),dialog=el('div','dialog report-dialog'),heading=el('div','report-heading'),title=el('h2'),headerActions=el('div','report-header-actions'),shareButton=el('button','btn ghost report-icon report-share'),closeButton=el('button','btn ghost report-icon report-close');
 title.id='report-title';modal.setAttribute('role','dialog');modal.setAttribute('aria-modal','true');modal.setAttribute('aria-labelledby',title.id);dialog.tabIndex=-1;
 shareButton.append(icon('M12 16V3m-4 4 4-4 4 4M8 10H5v11h14V10h-3'));closeButton.append(icon('m6 6 12 12M18 6 6 18'));headerActions.append(shareButton,closeButton);heading.append(title,headerActions);
 const modes=el('div','report-modes'),weekly=el('button','btn alt'),monthly=el('button','btn alt'),yearly=el('button','btn alt');modes.setAttribute('role','group');modes.append(weekly,monthly,yearly);
 const periods=el('div','report-period-controls'),previous=el('button','btn ghost','←'),picker=el('input','field report-period-picker'),next=el('button','btn ghost','→'),periodText=el('p','report-period-text');periods.append(previous,picker,next);
 const settings=el('div','report-preferences'),scoreLabel=el('label'),score=el('input'),scoreText=el('span');
 const releaseLabel=el('label'),releaseOnly=el('input'),releaseText=el('span');
 score.type='checkbox';score.id='report-score';scoreLabel.append(score,scoreText);releaseOnly.type='checkbox';releaseOnly.id='report-release-only';releaseLabel.append(releaseOnly,releaseText);settings.append(scoreLabel,releaseLabel);
 const preferenceNote=el('p','report-note report-preference-note'),status=el('p','report-note report-status'),retry=el('button','btn alt'),stage=el('div','report-stage'),loading=el('div','report-loading'),spinner=el('span','report-spinner'),loadingText=el('span'),showMore=el('button','btn alt report-more'),reading=el('article','report-reading'),preview=el('img','report-preview');
 spinner.setAttribute('aria-hidden','true');loading.setAttribute('role','status');loading.setAttribute('aria-live','polite');loading.append(spinner,loadingText);stage.append(loading,preview,reading);status.setAttribute('role','status');status.setAttribute('aria-live','polite');preferenceNote.setAttribute('role','status');
 preview.hidden=true;preview.width=1080;preview.height=1350;preview.style.maxWidth='100%';preview.style.height='auto';modal.style.zIndex='30';retry.hidden=true;shareButton.disabled=true;status.hidden=true;reading.hidden=true;
 const content=el('div','report-body');content.append(modes,periods,periodText,settings,preferenceNote,status,retry,stage);dialog.append(heading,content);modal.append(dialog);
 for(const button of modal.querySelectorAll('button'))button.type='button';
 showMore.type='button';const controls=[weekly,monthly,yearly,previous,picker,next,score,releaseOnly,retry,showMore];
 function setStatus(message=''){status.textContent=message;status.hidden=!message}
 function showLabels(){
  title.textContent=t('リスニングレポート','Listening Reports');shareButton.setAttribute('aria-label',t('レポートを保存・共有','Save or share report'));closeButton.setAttribute('aria-label',t('閉じる','Close'));shareButton.title=shareButton.getAttribute('aria-label');closeButton.title=closeButton.getAttribute('aria-label');weekly.textContent='Weekly';monthly.textContent='Monthly';yearly.textContent='Yearly';showMore.textContent=t('さらに表示','Show more');modes.setAttribute('aria-label',t('レポートの種類','Report type'));
  previous.setAttribute('aria-label',t('前の期間','Previous period'));next.setAttribute('aria-label',t('次の期間','Next period'));picker.setAttribute('aria-label',range.mode==='weekly'?t('週に含まれる日を選択','Choose a day in the week'):range.mode==='yearly'?t('対象年','Report year'):t('対象の月','Report month'));
  weekly.setAttribute('aria-pressed',String(range.mode==='weekly'));monthly.setAttribute('aria-pressed',String(range.mode==='monthly'));yearly.setAttribute('aria-pressed',String(range.mode==='yearly'));
  picker.type=range.mode==='yearly'?'number':range.mode==='weekly'?'date':'month';picker.min=range.mode==='yearly'?'1':range.mode==='weekly'?'0001-01-01':'0001-01';picker.max=range.mode==='yearly'?M.today(now()).slice(0,4):range.mode==='weekly'?M.today(now()):M.today(now()).slice(0,7);picker.step='1';picker.value=range.mode==='yearly'?String(M.targetYear(range)):range.mode==='weekly'?anchor:anchor.slice(0,7);if(range.mode==='yearly')picker.inputMode='numeric';else picker.removeAttribute('inputmode');
  periodText.textContent=range.start+' — '+range.last+(range.ongoing?t('（集計途中）',' (In progress)'):'');next.disabled=sharing||!range.canNext;previous.disabled=sharing||range.start==='0001-01-01';
  score.checked=preferences.score;scoreText.textContent=t('スコア表示','Show scores');
  releaseOnly.checked=preferences.releaseOnly;const year=M.targetYear(range);releaseText.textContent=t(year+'年リリースのみ',year+' Releases Only');
  preferenceNote.hidden=!preferenceFailure;preferenceNote.textContent=t('表示設定を端末に保存できませんでした。このセッションにのみ適用しています。','Display preferences could not be saved. Applied for this session only.');
  retry.textContent=t('再生成','Generate again');loadingText.textContent=t('レポートを生成しています…','Generating report…');preview.alt=t('保存用リスニングレポート。画像を長押しして保存できます。','Listening report for saving. Touch and hold the image to save it.');
 }
 function release(){coverCleanup?.();coverCleanup=null;coverPause=null;for(const c of reading.querySelectorAll('canvas'))c.width=c.height=1;prepared=null;shareButton.disabled=true;preview.hidden=true;preview.removeAttribute('src');reading.hidden=true;reading.replaceChildren();if(url){URL.revokeObjectURL(url);url=null}}
 function invalidate(){epoch++;clearTimeout(timer);abort?.abort();release();retry.hidden=true}
 function busy(){loading.hidden=false;stage.setAttribute('aria-busy','true');setStatus()}
 function canShare(file){try{return typeof navigator.share==='function'&&typeof navigator.canShare==='function'&&navigator.canShare({files:[file]})}catch{return false}}
 function fallback(){preview.scrollIntoView({block:'center'});setStatus(t('共有を利用できません。画像を長押しして保存してください。','Sharing is unavailable. Touch and hold the image to save it.'))}
 function rating(value){
  if(value===null){const empty=el('span','report-rating report-unrated','—');empty.setAttribute('aria-label',t('未評価','Unrated'));return empty}
  const box=el('span','rating-readout report-rating'),stars=el('span','rating-stars');stars.setAttribute('aria-hidden','true');
  for(let i=0;i<5;i++){const star=el('span','star-symbol'),empty=svg('svg',{viewBox:'0 0 24 24'}),fill=el('span','star-fill'),colored=svg('svg',{viewBox:'0 0 24 24'});empty.append(svg('path',{d:R.STAR_PATH,fill:'#596675'}));colored.append(svg('path',{d:R.STAR_PATH,fill:value>=4.3?'#E08AA1':'#e9bc78'}));fill.style.width=Math.max(0,Math.min(1,value-i))*100+'%';fill.append(colored);star.append(empty,fill);stars.append(star)}
  box.append(stars,el('span','rating-number',value.toFixed(1)+'/5'));return box;
 }
 function observeCovers(items){
  const ticket=epoch,near=new Set(),lookup=new Map(items.map(item=>[item.cover,item]));let frame=0,closedCovers=false,paused=false,observer=null;
  const source=r=>r.photo||(r.id?'https://coverartarchive.org/release-group/'+encodeURIComponent(r.id)+'/front-250':null);
  const paint=(item,thumb)=>{if(closedCovers||closed||ticket!==epoch||!item.near)return;if(!thumb){item.cover.textContent='♫';item.painted=true;return}const c=el('canvas');c.width=c.height=168;c.getContext('2d').drawImage(thumb,0,0);item.cover.replaceChildren(c);item.painted=true};
  function update(){frame=0;if(paused||closedCovers||closed||ticket!==epoch)return;if(!observer){const bounds=dialog.getBoundingClientRect();for(const item of items){const rect=item.cover.getBoundingClientRect(),inside=rect.bottom>bounds.top-160&&rect.top<bounds.bottom+160;if(inside){item.near=true;near.add(item)}else leave(item)}}const top=heading.getBoundingClientRect().bottom,bottom=dialog.getBoundingClientRect().bottom;
   for(const item of near){const rect=item.cover.getBoundingClientRect(),visible=rect.bottom>top&&rect.top<bottom,src=source(item.record);if(item.painted)continue;if(!src){if(!item.painted)paint(item,null);continue}
    // Cached drawing never waits behind a network slot, even while another image stalls.
    const cached=resources.peek(src);if(cached){item.lease?.release();item.lease=null;if(!item.painted)paint(item,cached.image);continue}
    if(item.lease){item.lease.setPriority(visible?2:0);continue}
    const lease=resources.acquire(src,abort.signal,true,visible?2:0);item.lease=lease;lease.promise.then(img=>{if(item.lease!==lease||closedCovers||closed||ticket!==epoch||!item.near)return;item.lease=null;paint(item,resources.thumbnail(src,img))});
   }
  }
  const schedule=()=>{if(!frame)frame=requestAnimationFrame(update)};
  function leave(item){item.near=false;near.delete(item);item.lease?.release();item.lease=null;item.painted=false;for(const c of item.cover.querySelectorAll('canvas'))c.width=c.height=1;item.cover.textContent='♫'}
  if(typeof IntersectionObserver==='function')observer=new IntersectionObserver(entries=>{if(paused||closedCovers||closed||ticket!==epoch)return;for(const entry of entries){const item=lookup.get(entry.target);if(entry.isIntersecting){item.near=true;near.add(item)}else leave(item)}schedule()},{root:dialog,rootMargin:'160px 0px'});
  if(observer)for(const item of items)observer.observe(item.cover);else schedule();dialog.addEventListener('scroll',schedule,{passive:true});
  coverPause=value=>{paused=value;if(value){observer?.disconnect();cancelAnimationFrame(frame);frame=0;for(const item of items){item.lease?.release();item.lease=null}}else{if(observer)for(const item of items)observer.observe(item.cover);schedule()}};
  coverCleanup=()=>{closedCovers=true;observer?.disconnect();dialog.removeEventListener('scroll',schedule);cancelAnimationFrame(frame);for(const item of items){item.near=false;item.lease?.release();item.lease=null}near.clear()};
  return added=>{if(closedCovers||closed||ticket!==epoch)return;for(const item of added){items.push(item);lookup.set(item.cover,item);observer?.observe(item.cover)}schedule()};
 }
 function renderReading(model,snapshot){
  renderedModel=model;
  const metrics=el('dl','report-metrics');for(const [label,count] of [['Albums',model.total],['Artists',model.artists]]){const group=el('div');group.append(el('dt','',label),el('dd','',String(count)));metrics.append(group)}
  const albums=el('section','report-top-albums'),albumList=el('ol','report-albums');albums.append(el('h3','',model.topTitle),albumList);albumList.id='report-album-list';showMore.setAttribute('aria-controls',albumList.id);
  function appendRows(limit){
   const added=[],fragment=document.createDocumentFragment();
   for(const row of model.rows.slice(albumList.childElementCount,limit)){
    const r=row.record,item=el('li','report-album'),cover=el('div','report-cover'),meta=el('div','report-album-meta');item.dataset.entryId=r.entryId;if(row.rank!==null)item.dataset.rank=String(row.rank);if(typeof openRecord==='function'){item.tabIndex=0;item.setAttribute('role','button');item.setAttribute('aria-label',t((r.title||'アルバム')+'の詳細を開く','Open details: '+(r.title||'album')))}
    cover.setAttribute('role','img');cover.setAttribute('aria-label',r.title||t('ジャケット','Album artwork'));cover.textContent='♫';added.push({cover,record:r});
    meta.append(el('h4','report-album-title',r.title||t('タイトル未設定','Untitled')),el('p','report-album-artist',r.artist||t('アーティスト不明','Unknown Artist')));if(snapshot.score)meta.append(rating(row.score));item.append(cover,meta);fragment.append(item);
   }
   albumList.append(fragment);showMore.hidden=model.range.mode!=='yearly'||albumList.childElementCount>=model.rows.length;return added;
  }
  if(typeof openRecord==='function'){
   let gesture=null;
   albumList.onpointerdown=event=>{if(event.isPrimary&&event.button===0)gesture={id:event.target.closest('.report-album')?.dataset.entryId,x:event.clientX,y:event.clientY,moved:false}};
   albumList.onpointermove=event=>{if(gesture&&Math.hypot(event.clientX-gesture.x,event.clientY-gesture.y)>10)gesture.moved=true};albumList.onpointercancel=()=>{if(gesture)gesture.moved=true};
   albumList.onclick=event=>{const item=event.target.closest('.report-album');if(!item)return;const drag=event.detail!==0&&gesture&&(gesture.moved||gesture.id!==item.dataset.entryId);gesture=null;if(!drag)openDetail(item.dataset.entryId)};
   albumList.onkeydown=event=>{const item=event.target.closest('.report-album');if(item&&['Enter',' '].includes(event.key)){event.preventDefault();event.stopPropagation();openDetail(item.dataset.entryId)}};
  }
  const covers=appendRows(model.range.mode==='yearly'?yearlyVisible:model.rows.length);
  if(!model.rows.length)albums.append(el('p','report-empty',t('鑑賞記録なし','No listening records')));
  reading.replaceChildren(metrics,albums,showMore);reading.hidden=false;const register=observeCovers(covers);
  showMore.onclick=()=>{if(sharing||closed||showMore.hidden)return;yearlyVisible=Math.min(model.rows.length,albumList.childElementCount+30);register(appendRows(yearlyVisible))};
 }
 const artworkKey=record=>record.photo||(record.id?'https://coverartarchive.org/release-group/'+encodeURIComponent(record.id)+'/front-250':'');
 function sameRows(a,b,showScore=true,includeRank=false){return a.length===b.length&&a.every((row,i)=>{const next=b[i],r=row.record,n=next.record;return r.entryId===n.entryId&&r.title===n.title&&r.artist===n.artist&&artworkKey(r)===artworkKey(n)&&(!showScore||row.score===next.score)&&(!includeRank||row.rank===next.rank)})}
 function samePNG(a,b){return a&&a.topTitle===b.topTitle&&a.releaseYear===b.releaseYear&&a.releaseOnly===b.releaseOnly&&(b.range.mode==='yearly'&&b.releaseOnly||a.total===b.total&&a.artists===b.artists)&&sameRows(a.top,b.top,preferences.score)}
 function captureReturn(id){
  const top=heading.getBoundingClientRect().bottom,bottom=dialog.getBoundingClientRect().bottom;
  const visible=[...reading.querySelectorAll('.report-album')].map(item=>({id:item.dataset.entryId,offset:item.getBoundingClientRect().top-top,bottom:item.getBoundingClientRect().bottom})).filter(item=>item.bottom>top&&item.offset<bottom-top);
  return {scroll:dialog.scrollTop,id,anchors:[...visible.filter(item=>item.id!==id),...visible.filter(item=>item.id===id)]};
 }
 function restoreReturn(state){
  if(!state||closed)return;dialog.scrollTop=state.scroll;const items=[...reading.querySelectorAll('.report-album')];let anchor=null;
  for(const saved of state.anchors){const item=items.find(item=>item.dataset.entryId===saved.id);if(item){dialog.scrollTop+=item.getBoundingClientRect().top-heading.getBoundingClientRect().bottom-saved.offset;anchor=item;break}}
  const selected=items.find(item=>item.dataset.entryId===state.id),bounds=dialog.getBoundingClientRect(),rect=selected?.getBoundingClientRect();
  (selected&&rect.bottom>heading.getBoundingClientRect().bottom&&rect.top<bounds.bottom?selected:anchor||dialog).focus({preventScroll:true});
 }
 function createDetailArtwork(record){
  const src=artworkKey(record),holder=el('div','art placeholder','♫'),signal=detailAbort.signal;let lease=null,disposed=false;
  const image=thumb=>{if(!thumb)return null;try{const img=el('img','art');img.src=thumb.toDataURL('image/png');img.alt=t('ジャケット','Album artwork');return img}catch{return null}};
  if(src){const cached=resources.peek(src);if(cached){return {element:image(cached.image)||holder,dispose(){}}}
   lease=resources.acquire(src,signal,true,3);lease.promise.then(img=>{if(disposed||signal.aborted||closed)return;const cover=image(resources.thumbnail(src,img));if(cover&&holder.isConnected)holder.replaceWith(cover)});
  }
  return {element:holder,dispose(){disposed=true;lease?.release()}};
 }
 function refreshAfterDetail(state){
  let next;try{next=M.summarize(getRecords().slice(),range,preferences)}catch{pendingRestore=state;generate();return}
  if(!samePNG(renderedModel,next)){pendingRestore=state;generate();return}
  if(renderedModel.total!==next.total||renderedModel.artists!==next.artists||!sameRows(renderedModel.rows,next.rows,true,true)){
   coverCleanup?.();coverCleanup=null;coverPause=null;for(const canvas of reading.querySelectorAll('canvas'))canvas.width=canvas.height=1;renderReading(next,preferences);
  }else renderedModel=next;
  coverPause?.(false);restoreReturn(state);shareButton.disabled=!prepared;
 }
 async function openDetail(id){
  if(closed||detailPending||sharing||!prepared||typeof openRecord!=='function')return;
  const state=captureReturn(id),visibility=modal.style.visibility;detailPending=true;detailAbort=new AbortController();shareButton.disabled=true;let result,error;
  try{
   // Create a detail lease before pausing list leases, so a shared request survives.
   const operation=openRecord(id,{createArtwork:createDetailArtwork});coverPause?.(true);modal.inert=true;modal.setAttribute('aria-hidden','true');modal.style.visibility='hidden';result=await operation;
  }catch(reason){error=reason}
  finally{detailAbort.abort();detailAbort=null;detailPending=false;if(!closed){modal.style.visibility=visibility;modal.inert=false;modal.removeAttribute('aria-hidden')}}
  if(closed)return;
  if(result?.changed||error)refreshAfterDetail(state);else{coverPause?.(false);restoreReturn(state);shareButton.disabled=!prepared}
  if(error)setStatus(t('作品の詳細を開けませんでした。閉じて記録の状態を確認してください。','Record details could not be opened. Close the report and check the record.'));
 }
 async function generate(){
  invalidate();busy();const restore=pendingRestore;pendingRestore=null;const ticket=epoch;abort=new AbortController();const signal=abort.signal,snapshot={...preferences};
  try{
   range=M.period(range.mode,anchor,M.today(now()));const nextKey=range.mode+':'+range.start+':'+snapshot.releaseOnly;if(nextKey!==readingKey)yearlyVisible=30;readingKey=nextKey;showLabels();const records=getRecords().slice(),model=M.summarize(records,range,snapshot);let result;
   const opts={model,lang:language(),score:snapshot.score,resources,signal};
   try{result=await R.render(opts)}catch(error){if(error.name!=='SecurityError')throw error;resources.dispose();resources=R.createResources();result=await R.render({...opts,resources,external:false})}
   if(closed||signal.aborted||ticket!==epoch)return;
   const nextURL=URL.createObjectURL(result.blob),image=new Image();image.src=nextURL;
   try{await image.decode()}catch(error){URL.revokeObjectURL(nextURL);throw error}
   if(closed||signal.aborted||ticket!==epoch){URL.revokeObjectURL(nextURL);return}
   url=nextURL;prepared=result.file;renderReading(model,snapshot);preview.src=url;[preview.width,preview.height]=result.trace.imageSize;preview.style.aspectRatio=preview.width+'/'+preview.height;preview.hidden=false;loading.hidden=true;stage.setAttribute('aria-busy','false');restoreReturn(restore);shareButton.disabled=sharing||detailPending;
   setStatus(canShare(prepared)?'':t('共有を利用できません。画像を長押しして保存してください。','Sharing is unavailable. Touch and hold the image to save it.'));
  }catch(error){if(closed||ticket!==epoch||signal.aborted)return;release();loading.hidden=true;stage.setAttribute('aria-busy','false');retry.hidden=false;setStatus(t('レポートを生成できませんでした。再生成するか、閉じてページを再読み込みしてください。','The report could not be generated. Retry, or close and reload the page.'))}
 }
 function schedule(){invalidate();busy();timer=setTimeout(generate,100)}
 function changeMode(nextMode){if(sharing)return;range=M.period(nextMode,anchor,M.today(now()));showLabels();schedule()}
 weekly.onclick=()=>changeMode('weekly');monthly.onclick=()=>changeMode('monthly');yearly.onclick=()=>changeMode('yearly');
 function navigate(delta){if(sharing)return;range=M.move(range,delta,M.today(now()));anchor=range.start;showLabels();schedule()}
 previous.onclick=()=>navigate(-1);next.onclick=()=>navigate(1);
 picker.onchange=()=>{if(sharing)return;const value=picker.value,candidate=range.mode==='yearly'&&/^\d{1,4}$/.test(value)?value.padStart(4,'0')+'-01-01':range.mode==='monthly'?value+'-01':value;try{const chosen=M.period(range.mode,candidate,M.today(now()));anchor=candidate;range=chosen;picker.setCustomValidity('');showLabels();schedule()}catch{showLabels();setStatus(t('有効な過去または現在の期間を選択してください。','Choose a valid past or current period.'))}};
 function savePreferences(){if(sharing)return;preferences={version:1,score:score.checked,releaseOnly:releaseOnly.checked};try{const value=JSON.stringify(preferences);localStorage.setItem(M.SETTINGS_KEY,value);if(localStorage.getItem(M.SETTINGS_KEY)!==value)throw Error('Readback mismatch');sessionPreferences=null;preferenceFailure=false}catch{sessionPreferences={...preferences};preferenceFailure=true}showLabels();schedule()}
 score.onchange=releaseOnly.onchange=savePreferences;retry.onclick=generate;
 shareButton.onclick=async()=>{
  if(!prepared||sharing||detailPending)return;const file=prepared,data={files:[file]};
  if(!canShare(file)){fallback();return}
  sharing=true;shareButton.disabled=true;setStatus();for(const control of controls)control.disabled=true;
  try{const operation=navigator.share(data);await operation;if(!closed)setStatus(t('共有操作を終了しました。写真への保存結果は写真アプリで確認してください。','Sharing ended. Check Photos / Gallery to confirm whether the image was saved.'))}
  catch(error){if(!closed){if(error.name==='AbortError')setStatus();else{setStatus(t('共有できませんでした。再度操作するか画像を長押しして保存してください。','Sharing failed. Retry, or touch and hold the image to save it.'));preview.scrollIntoView({block:'center'})}}}
  finally{sharing=false;if(!closed){for(const control of controls)control.disabled=false;showLabels();shareButton.disabled=!prepared}}
 };
 function close(){if(closed||detailPending)return;backdropPointer=null;closed=true;invalidate();resources.dispose();modal.remove();document.removeEventListener('keydown',keyboard);window.removeEventListener('storage',storage);languageControl?.removeEventListener('change',languageChanged);if(shell)shell.inert=wasInert;Object.assign(document.body.style,bodyStyle);window.scrollTo({left:scroll.x,top:scroll.y,behavior:'instant'});previousFocus?.focus({preventScroll:true});active=null}
 function keyboard(event){if(detailPending)return;if(event.key==='Escape'){event.preventDefault();event.stopImmediatePropagation();close()}if(event.key==='Tab'){const list=[...modal.querySelectorAll('button:not(:disabled),input:not(:disabled),a[href],summary,[tabindex="0"]')].filter(n=>!n.hidden&&!n.closest('[hidden]')),first=list[0],last=list.at(-1);if(event.shiftKey&&document.activeElement===first){event.preventDefault();last?.focus()}else if(!event.shiftKey&&document.activeElement===last){event.preventDefault();first?.focus()}}}
 function storage(event){if(event.key!==null&&event.key!==M.SETTINGS_KEY)return;if(sharing||detailPending)return;sessionPreferences=null;preferences=readPreferences();preferenceFailure=false;showLabels();schedule()}
 function languageChanged(){if(sharing||detailPending)return;showLabels();schedule()}
 const languageControl=document.getElementById('ui-language');languageControl?.addEventListener('change',languageChanged);window.addEventListener('storage',storage);document.addEventListener('keydown',keyboard);
 // Committing a period can move the dialog between pointerup and click. A
 // retargeted click must keep the original intent, not dismiss an inside tap.
 const pointerArea=target=>target===modal?'backdrop':target.closest?.('.report-close')===closeButton?'close':'inside';
 modal.onpointerdown=event=>{backdropPointer=event.isPrimary&&event.button===0?{id:event.pointerId,start:pointerArea(event.target),end:null,x:event.clientX,y:event.clientY,moved:false}:null};
 const trackBackdropMove=event=>{if(backdropPointer?.id===event.pointerId&&Math.hypot(event.clientX-backdropPointer.x,event.clientY-backdropPointer.y)>10)backdropPointer.moved=true};
 modal.onpointermove=trackBackdropMove;
 modal.onpointerup=event=>{if(backdropPointer?.id===event.pointerId){trackBackdropMove(event);backdropPointer.end=pointerArea(event.target)}else backdropPointer=null};
 modal.onpointercancel=()=>{backdropPointer=null};
 closeButton.onclick=close;
 modal.onclick=event=>{
  const gesture=backdropPointer;backdropPointer=null;
  if(event.target===modal&&gesture&&!gesture.moved&&(gesture.start==='close'||gesture.start==='backdrop'&&gesture.end==='backdrop'))close();
 };
 document.body.append(modal);if(shell)shell.inert=true;Object.assign(document.body.style,{position:'fixed',top:-scroll.y+'px',width:'100%'});active=dialog;showLabels();closeButton.focus({preventScroll:true});generate();
}
globalThis.MLAReports={VERSION,open};
})();
