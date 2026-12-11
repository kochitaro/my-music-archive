/* Report modal: presentation preferences only; no archive writes or telemetry. */
(()=>{'use strict';
let active=null,sessionPreferences=null;
const VERSION=1;
function open({mode='weekly',getRecords,getLanguage,now=()=>new Date()}){
 if(active){active.focus();return}
 const M=globalThis.MLAReportsModel,R=globalThis.MLAReportsRenderer;
 const language=()=>getLanguage()==='ja'?'ja':'en',t=(ja,en)=>language()==='ja'?ja:en;
 if(M?.VERSION!==VERSION||R?.VERSION!==VERSION||!globalThis.MLAInsights?.aggregate){alert(t('レポート機能を読み込めません。ページを再読み込みしてください。','Reports could not be loaded. Please reload the page.'));return}
 const el=(tag,cls,value)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(value!==undefined)n.textContent=value;return n};
 function readPreferences(){if(sessionPreferences)return M.settings(sessionPreferences);try{return M.settings(JSON.parse(localStorage.getItem(M.SETTINGS_KEY)))}catch{return M.settings(null)}}
 let preferences=readPreferences(),anchor=M.today(now()),range=M.period(mode,anchor,anchor),epoch=0,timer=0,abort=null,prepared=null,url=null,sharing=false,closed=false,resources=R.createResources(),preferenceFailure=!!sessionPreferences;
 const previousFocus=document.activeElement,scroll={x:scrollX,y:scrollY},shell=document.querySelector('main.shell'),wasInert=shell?.inert;
 const bodyStyle={position:document.body.style.position,top:document.body.style.top,width:document.body.style.width};
 const modal=el('div','modal open report-modal'),dialog=el('div','dialog report-dialog'),heading=el('div','report-heading'),title=el('h2'),closeButton=el('button','btn ghost');
 title.id='report-title';modal.setAttribute('role','dialog');modal.setAttribute('aria-modal','true');modal.setAttribute('aria-labelledby',title.id);dialog.tabIndex=-1;
 const modes=el('div','report-modes'),weekly=el('button','btn alt'),monthly=el('button','btn alt');modes.setAttribute('role','group');modes.append(weekly,monthly);
 const periods=el('div','report-period-controls'),previous=el('button','btn ghost','←'),picker=el('input','field report-period-picker'),next=el('button','btn ghost','→'),periodText=el('p','report-period-text');periods.append(previous,picker,next);
 const settings=el('div','report-preferences'),scoreLabel=el('label'),score=el('input'),scoreText=el('span'),labelsLabel=el('label'),labels=el('input'),labelsText=el('span');
 score.type=labels.type='checkbox';score.id='report-score';labels.id='report-labels';scoreLabel.append(score,scoreText);labelsLabel.append(labels,labelsText);settings.append(scoreLabel,labelsLabel);
 const preferenceNote=el('p','report-note report-preference-note'),explanation=el('p','report-note'),status=el('p','report-note report-status'),actions=el('div','report-actions'),saveButton=el('button','btn'),retry=el('button','btn alt'),download=el('a','btn ghost'),preview=el('img','report-preview'),details=el('details','report-details'),detailsTitle=el('summary'),listing=el('ul');
 status.setAttribute('role','status');status.setAttribute('aria-live','polite');preferenceNote.setAttribute('role','status');preview.hidden=true;preview.width=1080;preview.height=1350;preview.style.maxWidth='100%';preview.style.height='auto';modal.style.zIndex='30';download.hidden=true;download.dataset.mlaDownload='true';retry.hidden=true;saveButton.disabled=true;details.append(detailsTitle,listing);details.hidden=true;actions.append(saveButton,retry,download);heading.append(title,closeButton);const content=el('div','report-body');content.append(modes,periods,periodText,settings,preferenceNote,explanation,status,actions,preview,details);dialog.append(heading,content);modal.append(dialog);
 for(const button of modal.querySelectorAll('button'))button.type='button';
 const controls=[weekly,monthly,previous,picker,next,score,labels,retry];
 function showLabels(){
  title.textContent=t('リスニングレポート','Listening Reports');closeButton.textContent=t('閉じる','Close');weekly.textContent='Weekly Report';monthly.textContent='Monthly Report';modes.setAttribute('aria-label',t('レポートの種類','Report type'));
  previous.setAttribute('aria-label',t('前の期間','Previous period'));next.setAttribute('aria-label',t('次の期間','Next period'));picker.setAttribute('aria-label',range.mode==='weekly'?t('週に含まれる日を選択','Choose a day in the week'):t('対象の月','Report month'));
  weekly.setAttribute('aria-pressed',String(range.mode==='weekly'));monthly.setAttribute('aria-pressed',String(range.mode==='monthly'));
  picker.type=range.mode==='weekly'?'date':'month';picker.min=range.mode==='weekly'?'0001-01-01':'0001-01';picker.max=range.mode==='weekly'?M.today(now()):M.today(now()).slice(0,7);picker.value=range.mode==='weekly'?anchor:anchor.slice(0,7);
  periodText.textContent=range.start+' — '+range.last+(range.ongoing?t('（集計途中）',' (In progress)'):'');next.disabled=sharing||!range.canNext;previous.disabled=sharing||range.start==='0001-01-01';
  score.checked=preferences.score;labels.checked=preferences.topLabels;scoreText.textContent=t('スコア表示','Show scores');labelsText.textContent=t('Top Labels表示','Show Top Labels');
  preferenceNote.hidden=!preferenceFailure;preferenceNote.textContent=t('表示設定を端末に保存できませんでした。このセッションにのみ適用しています。','Display preferences could not be saved. Applied for this session only.');
  explanation.textContent=t('鑑賞日が年月日まで登録された記録が対象です。Albumsは鑑賞記録件数です。','Only complete listening dates are included. Albums counts listening records.');
  saveButton.textContent=t('保存・共有','Save / Share');retry.textContent=t('再生成','Generate again');download.textContent=t('PNGダウンロード（補助）','Download PNG (alternative)');detailsTitle.textContent=t('掲載内容（省略前）','Report contents (full names)');preview.alt=t('生成したリスニングレポート。長押しで画像保存できる場合があります。','Generated listening report. Your device may offer image saving on long press.');
 }
 function release(){prepared=null;saveButton.disabled=true;download.hidden=true;download.removeAttribute('href');preview.hidden=true;preview.removeAttribute('src');details.hidden=true;if(url){URL.revokeObjectURL(url);url=null}}
 function invalidate(){epoch++;clearTimeout(timer);abort?.abort();release();retry.hidden=true}
 function canShare(file){try{return typeof navigator.share==='function'&&typeof navigator.canShare==='function'&&navigator.canShare({files:[file]})}catch{return false}}
 function fullNames(model,snapshot){listing.replaceChildren();for(const row of model.top){const item=el('li');item.textContent=[row.record.title||t('タイトル未設定','Untitled'),row.record.artist||t('アーティスト不明','Unknown Artist'),...(snapshot.score?[row.score.toFixed(1)+'/5']:[])].join(' / ');listing.append(item)}for(const row of model.genres)listing.append(el('li','',(row.other?t('その他','Others'):row.name)+': '+row.count));if(snapshot.topLabels)for(const row of model.labels)listing.append(el('li','',row.name+': '+row.count));details.hidden=false}
 async function generate(){
  invalidate();const ticket=epoch;abort=new AbortController();const signal=abort.signal,snapshot={...preferences};status.textContent=t('画像を生成しています…','Generating image…');
  try{
   range=M.period(range.mode,anchor,M.today(now()));showLabels();const records=getRecords().slice(),model=M.summarize(records,range);let result;
   const opts={model,lang:language(),score:snapshot.score,labels:snapshot.topLabels,resources,signal};
   try{result=await R.render(opts)}catch(error){if(error.name!=='SecurityError')throw error;resources.dispose();resources=R.createResources();result=await R.render({...opts,resources,external:false})}
   if(closed||signal.aborted||ticket!==epoch)return;
   const nextURL=URL.createObjectURL(result.blob),image=new Image();image.src=nextURL;
   try{await image.decode()}catch(error){URL.revokeObjectURL(nextURL);throw error}
   if(closed||signal.aborted||ticket!==epoch){URL.revokeObjectURL(nextURL);return}
   url=nextURL;prepared=result.file;preview.src=url;preview.hidden=false;saveButton.disabled=sharing;download.href=url;download.download=prepared.name;download.hidden=false;fullNames(model,snapshot);
   status.textContent=canShare(prepared)?t('画像を準備しました。保存・共有からOSの画像保存を選べます。','Image ready. Use Save / Share to open the OS share menu.'):t('ファイル共有を利用できません。画像を長押しして保存をお試しください。写真への保存結果は端末で確認してください。','File sharing is unavailable. Try saving the image by long press and check Photos / Gallery.');
  }catch(error){if(closed||ticket!==epoch||signal.aborted)return;release();retry.hidden=false;status.textContent=t('画像を生成できませんでした。再生成するか、閉じてページを再読み込みしてください。','The image could not be generated. Retry, or close and reload the page.')}
 }
 function schedule(){invalidate();status.textContent=t('画像を更新しています…','Updating image…');timer=setTimeout(generate,100)}
 function changeMode(nextMode){if(sharing)return;range=M.period(nextMode,anchor,M.today(now()));showLabels();schedule()}
 weekly.onclick=()=>changeMode('weekly');monthly.onclick=()=>changeMode('monthly');
 function navigate(delta){if(sharing)return;range=M.move(range,delta,M.today(now()));anchor=range.start;showLabels();schedule()}
 previous.onclick=()=>navigate(-1);next.onclick=()=>navigate(1);
 picker.onchange=()=>{if(sharing)return;const value=picker.value,candidate=range.mode==='monthly'?value+'-01':value;try{const chosen=M.period(range.mode,candidate,M.today(now()));anchor=candidate;range=chosen;picker.setCustomValidity('');showLabels();schedule()}catch{showLabels();status.textContent=t('有効な過去または現在の期間を選択してください。','Choose a valid past or current period.')}};
 function savePreferences(){if(sharing)return;preferences={version:1,score:score.checked,topLabels:labels.checked};try{const value=JSON.stringify(preferences);localStorage.setItem(M.SETTINGS_KEY,value);if(localStorage.getItem(M.SETTINGS_KEY)!==value)throw Error('Readback mismatch');sessionPreferences=null;preferenceFailure=false}catch{sessionPreferences={...preferences};preferenceFailure=true}showLabels();schedule()}
 score.onchange=labels.onchange=savePreferences;retry.onclick=generate;
 saveButton.onclick=async()=>{
  if(!prepared||sharing)return;const file=prepared,data={files:[file]};
  if(!canShare(file)){status.textContent=t('画像を長押しして保存をお試しください。PNGダウンロードは補助手段です。','Try saving the image by long press. PNG download is an alternative.');return}
  sharing=true;saveButton.disabled=true;for(const control of controls)control.disabled=true;
  try{const operation=navigator.share(data);await operation;if(!closed)status.textContent=t('共有操作を終了しました。写真への保存結果は写真アプリで確認してください。','Sharing ended. Check Photos / Gallery to confirm whether the image was saved.')}
  catch(error){if(!closed)status.textContent=error.name==='AbortError'?t('共有を中止したか、共有先を利用できません。画像は保持しています。','Sharing was canceled or no target is available. The image is retained.'):t('共有できませんでした。画像は保持しています。再度操作するか長押し保存をお試しください。','Sharing failed. The image is retained. Retry or try saving by long press.')}
  finally{sharing=false;if(!closed){for(const control of controls)control.disabled=false;showLabels();saveButton.disabled=!prepared}}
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
