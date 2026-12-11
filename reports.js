/* Report modal: one read-only model, separate reading view and prepared PNG. */
(()=>{'use strict';
let active=null,sessionPreferences=null;
const VERSION=2;
function open({mode='weekly',getRecords,getLanguage,now=()=>new Date()}){
 if(active){active.focus();return}
 const M=globalThis.MLAReportsModel,R=globalThis.MLAReportsRenderer;
 const language=()=>getLanguage()==='ja'?'ja':'en',t=(ja,en)=>language()==='ja'?ja:en;
 if(M?.VERSION!==1||R?.VERSION!==VERSION||!globalThis.MLAInsights?.aggregate){alert(t('レポート機能を読み込めません。ページを再読み込みしてください。','Reports could not be loaded. Please reload the page.'));return}
 const el=(tag,cls,value)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(value!==undefined)n.textContent=value;return n};
 const svg=(tag,attrs={})=>{const n=document.createElementNS('http://www.w3.org/2000/svg',tag);for(const [key,value] of Object.entries(attrs))n.setAttribute(key,value);return n};
 function icon(path){const n=svg('svg',{viewBox:'0 0 24 24',fill:'none',stroke:'currentColor','stroke-width':1.7,'stroke-linecap':'round','stroke-linejoin':'round','aria-hidden':'true',focusable:'false'});n.append(svg('path',{d:path}));return n}
 function readPreferences(){if(sessionPreferences)return M.settings(sessionPreferences);try{return M.settings(JSON.parse(localStorage.getItem(M.SETTINGS_KEY)))}catch{return M.settings(null)}}
 let preferences=readPreferences(),anchor=M.today(now()),range=M.period(mode,anchor,anchor),epoch=0,timer=0,abort=null,prepared=null,url=null,sharing=false,closed=false,resources=R.createResources(),preferenceFailure=!!sessionPreferences;
 const previousFocus=document.activeElement,scroll={x:scrollX,y:scrollY},shell=document.querySelector('main.shell'),wasInert=shell?.inert;
 const bodyStyle={position:document.body.style.position,top:document.body.style.top,width:document.body.style.width};
 const modal=el('div','modal open report-modal'),dialog=el('div','dialog report-dialog'),heading=el('div','report-heading'),title=el('h2'),headerActions=el('div','report-header-actions'),shareButton=el('button','btn ghost report-icon report-share'),closeButton=el('button','btn ghost report-icon report-close');
 title.id='report-title';modal.setAttribute('role','dialog');modal.setAttribute('aria-modal','true');modal.setAttribute('aria-labelledby',title.id);dialog.tabIndex=-1;
 shareButton.append(icon('M12 16V3m-4 4 4-4 4 4M8 10H5v11h14V10h-3'));closeButton.append(icon('m6 6 12 12M18 6 6 18'));headerActions.append(shareButton,closeButton);heading.append(title,headerActions);
 const modes=el('div','report-modes'),weekly=el('button','btn alt'),monthly=el('button','btn alt');modes.setAttribute('role','group');modes.append(weekly,monthly);
 const periods=el('div','report-period-controls'),previous=el('button','btn ghost','←'),picker=el('input','field report-period-picker'),next=el('button','btn ghost','→'),periodText=el('p','report-period-text');periods.append(previous,picker,next);
 const settings=el('div','report-preferences'),scoreLabel=el('label'),score=el('input'),scoreText=el('span'),labelsLabel=el('label'),labels=el('input'),labelsText=el('span');
 score.type=labels.type='checkbox';score.id='report-score';labels.id='report-labels';scoreLabel.append(score,scoreText);labelsLabel.append(labels,labelsText);settings.append(scoreLabel,labelsLabel);
 const preferenceNote=el('p','report-note report-preference-note'),status=el('p','report-note report-status'),retry=el('button','btn alt'),stage=el('div','report-stage'),loading=el('div','report-loading'),spinner=el('span','report-spinner'),loadingText=el('span'),reading=el('article','report-reading'),exportView=el('details','report-export'),exportTitle=el('summary'),preview=el('img','report-preview');
 spinner.setAttribute('aria-hidden','true');loading.setAttribute('role','status');loading.setAttribute('aria-live','polite');loading.append(spinner,loadingText);stage.append(loading,reading);status.setAttribute('role','status');status.setAttribute('aria-live','polite');preferenceNote.setAttribute('role','status');
 preview.hidden=true;preview.width=1080;preview.height=1350;preview.style.maxWidth='100%';preview.style.height='auto';modal.style.zIndex='30';retry.hidden=true;shareButton.disabled=true;status.hidden=true;reading.hidden=true;exportView.hidden=true;exportView.append(exportTitle,preview);
 const content=el('div','report-body');content.append(modes,periods,periodText,settings,preferenceNote,status,retry,stage,exportView);dialog.append(heading,content);modal.append(dialog);
 for(const button of modal.querySelectorAll('button'))button.type='button';
 const controls=[weekly,monthly,previous,picker,next,score,labels,retry];
 function setStatus(message=''){status.textContent=message;status.hidden=!message}
 function showLabels(){
  title.textContent=t('リスニングレポート','Listening Reports');shareButton.setAttribute('aria-label',t('レポートを保存・共有','Save or share report'));closeButton.setAttribute('aria-label',t('閉じる','Close'));shareButton.title=shareButton.getAttribute('aria-label');closeButton.title=closeButton.getAttribute('aria-label');weekly.textContent='Weekly Report';monthly.textContent='Monthly Report';modes.setAttribute('aria-label',t('レポートの種類','Report type'));
  previous.setAttribute('aria-label',t('前の期間','Previous period'));next.setAttribute('aria-label',t('次の期間','Next period'));picker.setAttribute('aria-label',range.mode==='weekly'?t('週に含まれる日を選択','Choose a day in the week'):t('対象の月','Report month'));
  weekly.setAttribute('aria-pressed',String(range.mode==='weekly'));monthly.setAttribute('aria-pressed',String(range.mode==='monthly'));
  picker.type=range.mode==='weekly'?'date':'month';picker.min=range.mode==='weekly'?'0001-01-01':'0001-01';picker.max=range.mode==='weekly'?M.today(now()):M.today(now()).slice(0,7);picker.value=range.mode==='weekly'?anchor:anchor.slice(0,7);
  periodText.textContent=range.start+' — '+range.last+(range.ongoing?t('（集計途中）',' (In progress)'):'');next.disabled=sharing||!range.canNext;previous.disabled=sharing||range.start==='0001-01-01';
  score.checked=preferences.score;labels.checked=preferences.topLabels;scoreText.textContent=t('スコア表示','Show scores');labelsText.textContent=t('Top Labels表示','Show Top Labels');
  preferenceNote.hidden=!preferenceFailure;preferenceNote.textContent=t('表示設定を端末に保存できませんでした。このセッションにのみ適用しています。','Display preferences could not be saved. Applied for this session only.');
  retry.textContent=t('再生成','Generate again');loadingText.textContent=t('レポートを生成しています…','Generating report…');exportTitle.textContent=t('保存用画像を確認','View image for saving');preview.alt=t('保存用リスニングレポート。画像を長押しして保存できます。','Listening report for saving. Touch and hold the image to save it.');
 }
 function release(){prepared=null;shareButton.disabled=true;preview.hidden=true;preview.removeAttribute('src');exportView.hidden=true;reading.hidden=true;reading.replaceChildren();if(url){URL.revokeObjectURL(url);url=null}}
 function invalidate(){epoch++;clearTimeout(timer);abort?.abort();release();retry.hidden=true}
 function busy(){loading.hidden=false;stage.setAttribute('aria-busy','true');setStatus()}
 function canShare(file){try{return typeof navigator.share==='function'&&typeof navigator.canShare==='function'&&navigator.canShare({files:[file]})}catch{return false}}
 function fallback(){exportView.open=true;setStatus(t('共有を利用できません。「保存用画像を確認」の画像を長押しして保存してください。','Sharing is unavailable. Open “View image for saving” and touch and hold the image to save it.'))}
 function rating(value){
  const box=el('span','rating-readout report-rating'),stars=el('span','rating-stars');stars.setAttribute('aria-hidden','true');
  for(let i=0;i<5;i++){const star=el('span','star-symbol'),empty=svg('svg',{viewBox:'0 0 24 24'}),fill=el('span','star-fill'),colored=svg('svg',{viewBox:'0 0 24 24'});empty.append(svg('path',{d:R.STAR_PATH,fill:'#596675'}));colored.append(svg('path',{d:R.STAR_PATH,fill:value>=4.3?'#E08AA1':'#e9bc78'}));fill.style.width=Math.max(0,Math.min(1,value-i))*100+'%';fill.append(colored);star.append(empty,fill);stars.append(star)}
  box.append(stars,el('span','rating-number',value.toFixed(1)+'/5'));return box;
 }
 function renderReading(model,snapshot,artworks){
  const metrics=el('dl','report-metrics');for(const [label,count] of [['Albums',model.total],['Artists',model.artists]]){const group=el('div');group.append(el('dt','',label),el('dd','',String(count)));metrics.append(group)}
  const albums=el('section','report-top-albums'),albumList=el('ol','report-albums');albums.append(el('h3','','Top Albums'),albumList);
  for(const [i,row] of model.top.entries()){
   const r=row.record,item=el('li','report-album'),cover=el('div','report-cover'),meta=el('div','report-album-meta');item.dataset.entryId=r.entryId;item.dataset.rank=String(row.rank);
   const artwork=artworks[i];if(artwork){const thumb=el('canvas');thumb.width=thumb.height=168;thumb.setAttribute('role','img');thumb.setAttribute('aria-label',r.title||t('ジャケット','Album artwork'));const side=Math.min(artwork.naturalWidth,artwork.naturalHeight);thumb.getContext('2d').drawImage(artwork,(artwork.naturalWidth-side)/2,(artwork.naturalHeight-side)/2,side,side,0,0,168,168);cover.append(thumb)}else{cover.textContent='♫';cover.setAttribute('role','img');cover.setAttribute('aria-label',t('ジャケットなし','No album artwork'))}
   meta.append(el('h4','report-album-title',r.title||t('タイトル未設定','Untitled')),el('p','report-album-artist',r.artist||t('アーティスト不明','Unknown Artist')));if(snapshot.score)meta.append(rating(row.score));item.append(cover,meta);albumList.append(item);
  }
  if(!model.top.length)albums.append(el('p','report-empty',t('評価済み作品なし','No rated albums')));
  const genres=el('section','report-genres');genres.append(el('h3','','Genres'));
  if(model.genreTotal){
   const chart=svg('svg',{viewBox:'0 0 180 180',class:'report-donut',role:'img','aria-label':t('ジャンルの構成比','Genre distribution')}),legend=el('ul','report-genre-list'),circumference=2*Math.PI*64;let offset=0;
   for(const [i,row] of model.genres.entries()){const color=row.other?MLAInsights.otherColor:MLAInsights.colors[i],ratio=row.count/model.genreTotal;chart.append(svg('circle',{cx:90,cy:90,r:64,fill:'none',stroke:color,'stroke-width':28,'stroke-dasharray':`${ratio*circumference} ${circumference}`,'stroke-dashoffset':-offset,transform:'rotate(-90 90 90)','aria-hidden':'true'}));offset+=ratio*circumference;
    const item=el('li'),swatch=el('span','report-swatch');swatch.style.backgroundColor=color;swatch.setAttribute('aria-hidden','true');item.append(swatch,el('span','report-genre-name',row.other?t('その他','Others'):row.name),el('span','report-percentage',(ratio*100).toFixed(1)+'%'));legend.append(item);
   }
   const graph=el('div','report-genre-content');graph.append(chart,legend);genres.append(graph);
  }else genres.append(el('p','report-empty',t('データなし','No data')));
  const sections=[metrics,albums,genres];if(snapshot.topLabels){const section=el('section','report-labels');section.append(el('h3','','Top Labels'));const list=el('ol','report-label-list'),max=model.labels[0]?.count||1;for(const row of model.labels){const item=el('li'),line=el('div','report-label-line'),bar=el('div','report-label-bar');line.append(el('span','report-label-name',row.name),el('span','report-label-count',String(row.count)));bar.style.width=(row.count/max*100)+'%';bar.setAttribute('aria-hidden','true');item.append(line,bar);list.append(item)}section.append(list);if(!model.labels.length)section.append(el('p','report-empty',t('データなし','No data')));sections.push(section)}
  const footer=el('footer','report-reading-footer'),brand=el('div','brand report-brand'),symbol=el('img','brand-symbol');symbol.src='B-4.svg';symbol.alt='';symbol.setAttribute('aria-hidden','true');brand.append(el('span','report-wordmark','My Listening Archive'),symbol);
  const rights=el('p','report-note report-rights',t('第三者の著作権を尊重し、SNS公開はご自身の判断と責任で行ってください。','Respect third-party copyrights. Publishing on social media is at your own discretion and responsibility.')),terms=el('a','',t('利用規約','Terms of Service'));terms.href='terms.html?lang='+language()+'#'+language();terms.target='_blank';terms.rel='noopener';rights.append(' ',terms);footer.append(brand,rights);sections.push(footer);reading.replaceChildren(...sections);reading.hidden=false;
 }
 async function generate(){
  invalidate();busy();const ticket=epoch;abort=new AbortController();const signal=abort.signal,snapshot={...preferences};
  try{
   range=M.period(range.mode,anchor,M.today(now()));showLabels();const records=getRecords().slice(),model=M.summarize(records,range);let result;
   const opts={model,lang:language(),score:snapshot.score,labels:snapshot.topLabels,resources,signal};
   try{result=await R.render(opts)}catch(error){if(error.name!=='SecurityError')throw error;resources.dispose();resources=R.createResources();result=await R.render({...opts,resources,external:false})}
   if(closed||signal.aborted||ticket!==epoch)return;
   const nextURL=URL.createObjectURL(result.blob),image=new Image();image.src=nextURL;
   try{await image.decode()}catch(error){URL.revokeObjectURL(nextURL);throw error}
   if(closed||signal.aborted||ticket!==epoch){URL.revokeObjectURL(nextURL);return}
   url=nextURL;prepared=result.file;renderReading(model,snapshot,result.artworks);preview.src=url;preview.hidden=false;exportView.hidden=false;loading.hidden=true;stage.setAttribute('aria-busy','false');shareButton.disabled=sharing;
   setStatus(canShare(prepared)?'':t('共有を利用できません。「保存用画像を確認」を開き、画像を長押しして保存してください。','Sharing is unavailable. Open “View image for saving” and touch and hold the image to save it.'));
  }catch(error){if(closed||ticket!==epoch||signal.aborted)return;release();loading.hidden=true;stage.setAttribute('aria-busy','false');retry.hidden=false;setStatus(t('レポートを生成できませんでした。再生成するか、閉じてページを再読み込みしてください。','The report could not be generated. Retry, or close and reload the page.'))}
 }
 function schedule(){invalidate();busy();timer=setTimeout(generate,100)}
 function changeMode(nextMode){if(sharing)return;range=M.period(nextMode,anchor,M.today(now()));showLabels();schedule()}
 weekly.onclick=()=>changeMode('weekly');monthly.onclick=()=>changeMode('monthly');
 function navigate(delta){if(sharing)return;range=M.move(range,delta,M.today(now()));anchor=range.start;showLabels();schedule()}
 previous.onclick=()=>navigate(-1);next.onclick=()=>navigate(1);
 picker.onchange=()=>{if(sharing)return;const value=picker.value,candidate=range.mode==='monthly'?value+'-01':value;try{const chosen=M.period(range.mode,candidate,M.today(now()));anchor=candidate;range=chosen;picker.setCustomValidity('');showLabels();schedule()}catch{showLabels();setStatus(t('有効な過去または現在の期間を選択してください。','Choose a valid past or current period.'))}};
 function savePreferences(){if(sharing)return;preferences={version:1,score:score.checked,topLabels:labels.checked};try{const value=JSON.stringify(preferences);localStorage.setItem(M.SETTINGS_KEY,value);if(localStorage.getItem(M.SETTINGS_KEY)!==value)throw Error('Readback mismatch');sessionPreferences=null;preferenceFailure=false}catch{sessionPreferences={...preferences};preferenceFailure=true}showLabels();schedule()}
 score.onchange=labels.onchange=savePreferences;retry.onclick=generate;
 shareButton.onclick=async()=>{
  if(!prepared||sharing)return;const file=prepared,data={files:[file]};
  if(!canShare(file)){fallback();return}
  sharing=true;shareButton.disabled=true;for(const control of controls)control.disabled=true;
  try{const operation=navigator.share(data);await operation;if(!closed)setStatus(t('共有操作を終了しました。写真への保存結果は写真アプリで確認してください。','Sharing ended. Check Photos / Gallery to confirm whether the image was saved.'))}
  catch(error){if(!closed){setStatus(error.name==='AbortError'?t('共有を中止したか、共有先を利用できません。画像は保持しています。','Sharing was canceled or no target is available. The image is retained.'):t('共有できませんでした。再度操作するか「保存用画像を確認」の画像を長押しして保存してください。','Sharing failed. Retry, or open “View image for saving” and touch and hold the image to save it.'));if(error.name!=='AbortError')exportView.open=true}}
  finally{sharing=false;if(!closed){for(const control of controls)control.disabled=false;showLabels();shareButton.disabled=!prepared}}
 };
 function close(){if(closed)return;closed=true;invalidate();resources.dispose();modal.remove();document.removeEventListener('keydown',keyboard);window.removeEventListener('storage',storage);languageControl?.removeEventListener('change',languageChanged);if(shell)shell.inert=wasInert;Object.assign(document.body.style,bodyStyle);window.scrollTo({left:scroll.x,top:scroll.y,behavior:'instant'});previousFocus?.focus({preventScroll:true});active=null}
 function keyboard(event){if(event.key==='Escape'){event.preventDefault();event.stopImmediatePropagation();close()}if(event.key==='Tab'){const list=[...modal.querySelectorAll('button:not(:disabled),input:not(:disabled),a[href],summary')].filter(n=>!n.hidden&&!n.closest('[hidden]')),first=list[0],last=list.at(-1);if(event.shiftKey&&document.activeElement===first){event.preventDefault();last?.focus()}else if(!event.shiftKey&&document.activeElement===last){event.preventDefault();first?.focus()}}}
 function storage(event){if(event.key!==null&&event.key!==M.SETTINGS_KEY)return;if(sharing)return;sessionPreferences=null;preferences=readPreferences();preferenceFailure=false;showLabels();schedule()}
 function languageChanged(){if(sharing)return;showLabels();schedule()}
 const languageControl=document.getElementById('ui-language');languageControl?.addEventListener('change',languageChanged);window.addEventListener('storage',storage);document.addEventListener('keydown',keyboard);
 closeButton.onclick=close;modal.onclick=event=>{if(event.target===modal)close()};
 document.body.append(modal);if(shell)shell.inert=true;Object.assign(document.body.style,{position:'fixed',top:-scroll.y+'px',width:'100%'});active=dialog;showLabels();closeButton.focus({preventScroll:true});generate();
}
globalThis.MLAReports={VERSION,open};
})();
