/* Legal documents never read or write archive storage. Both translations are in HTML. */
(()=>{'use strict';
 const languages=['ja','en'];
 const valid=value=>languages.includes(value)?value:null;
 function show(language){
  for(const code of languages)document.getElementById(code).hidden=code!==language;
  for(const link of document.querySelectorAll('[data-language]')){
   if(link.dataset.language===language)link.setAttribute('aria-current','true');
   else link.removeAttribute('aria-current');
  }
  document.documentElement.lang=language;
 }
 const initial=valid(location.hash.slice(1))||valid(new URLSearchParams(location.search).get('lang'))||((navigator.language||'').toLowerCase().startsWith('ja')?'ja':'en');
 show(initial);
 window.addEventListener('hashchange',()=>{const language=valid(location.hash.slice(1));if(language)show(language)});

 // Operator convenience only, not authentication. This helper may read/write
 // only the exclusion flag; the analytics adapter remains read-only.
 function ownerContext(){
  try{return location.origin==='https://mylisteningarchive.com'&&
   ['/privacy','/privacy.html'].includes(location.pathname)&&
   (navigator.standalone===true||window.matchMedia('(display-mode: standalone)').matches);
  }catch{return false}
 }
 if(!ownerContext())return;
 const key='umami.disabled';
 const titles=['title-ja','title-en'].map(id=>document.getElementById(id));
 const text={
  ja:{title:'運営者用の計測除外設定',notice:'このホーム画面アプリのみに適用します。非表示操作は本人認証ではありません。',
   excluded:'現在：除外中',included:'現在：除外なし（通常の計測条件が適用されます）',unknown:'現在：設定を確認できません',
   set:'除外する',unset:'除外を解除',cancel:'キャンセル',close:'閉じる',setOK:'除外設定を保存し、読み戻しを確認しました。',
   unsetOK:'除外設定の解除を確認しました。次のトップページ表示から通常の計測条件が適用されます。',
   failed:'変更の成功を確認できませんでした。閉じてから、もう一度状態を確認してください。',unsupported:'この環境では設定ダイアログを表示できません。'},
  en:{title:'Operator analytics exclusion',notice:'Applies only to this Home Screen web app. The hidden action does not authenticate the operator.',
   excluded:'Current status: Excluded',included:'Current status: Not excluded (normal analytics rules apply)',unknown:'Current status: Unable to read the setting',
   set:'Exclude',unset:'Remove exclusion',cancel:'Cancel',close:'Close',setOK:'The exclusion setting was saved and read back successfully.',
   unsetOK:'Removal was verified. Normal analytics rules apply on the next top-page load.',
   failed:'The change could not be verified. Close this dialog and check the status again.',unsupported:'The settings dialog is not supported in this environment.'}
 };
 let taps=0,lastTap=0,dialog=null;
 const reset=()=>{taps=0;lastTap=0};
 function openSettings(){
  if(dialog||!ownerContext())return;
  const language=valid(document.documentElement.lang)||'en',t=text[language];
  const box=document.createElement('dialog');
  if(typeof box.showModal!=='function'){window.alert(t.unsupported);return}
  box.lang=language;box.id='mla-owner-exclusion';
  box.setAttribute('aria-labelledby','mla-owner-exclusion-title');
  box.setAttribute('aria-describedby','mla-owner-exclusion-notice mla-owner-exclusion-state');
  box.style.cssText='box-sizing:border-box;max-width:90vw;width:440px;max-height:90vh;overflow:auto;padding:20px;border:1px solid #536171;border-radius:12px;background:#1c222b;color:#f0f1f3;font:inherit';
  function element(tag,value,id){const node=document.createElement(tag);node.textContent=value;if(id)node.id=id;return node}
  const heading=element('h2',t.title,'mla-owner-exclusion-title');
  const notice=element('p',t.notice,'mla-owner-exclusion-notice');
  const state=element('p','','mla-owner-exclusion-state');
  const result=element('p','','mla-owner-exclusion-result');result.setAttribute('role','status');result.setAttribute('aria-live','polite');
  const actions=document.createElement('div');actions.style.cssText='display:flex;gap:10px;flex-wrap:wrap';
  function button(label,action){const node=element('button',label);node.type='button';node.dataset.ownerAction=action;node.style.cssText='font:inherit;min-height:44px;padding:8px 12px';actions.append(node);return node}
  const set=button(t.set,'set'),unset=button(t.unset,'unset'),cancel=button(t.cancel,'cancel');cancel.autofocus=true;
  function status(value,readable=true){state.textContent=readable?(value?t.excluded:t.included):t.unknown;set.disabled=unset.disabled=!readable}
  function perform(action){
   if(!ownerContext()){box.close();return}
   try{
    const storage=localStorage;
    if(action==='set')storage.setItem(key,'1');else storage.removeItem(key);
    const value=storage.getItem(key),ok=action==='set'?value==='1':value===null;
    status(Boolean(value));result.textContent=ok?(action==='set'?t.setOK:t.unsetOK):t.failed;
   }catch{status(false,false);result.textContent=t.failed}
   cancel.textContent=t.close;
  }
  set.addEventListener('click',()=>perform('set'));
  unset.addEventListener('click',()=>perform('unset'));
  cancel.addEventListener('click',()=>box.close());
  const previousFocus=document.activeElement;
  box.addEventListener('close',()=>{box.remove();dialog=null;reset();if(previousFocus?.isConnected)previousFocus.focus({preventScroll:true})},{once:true});
  box.append(heading,notice,state,result,actions);document.body.append(box);
  try{box.showModal();dialog=box;cancel.focus()}catch{box.remove();window.alert(t.unsupported);return}
  try{status(Boolean(localStorage.getItem(key)))}catch{status(false,false)}
 }
 // Preserve pinch zoom while preventing double-tap zoom from swallowing taps.
 for(const title of titles)if(title)title.style.touchAction='manipulation';
 document.addEventListener('click',event=>{
  if(dialog)return;
  if(!ownerContext()){reset();return}
  const title=titles.find(node=>node&&node.id==='title-'+document.documentElement.lang&&node.contains(event.target));
  if(!title){reset();return}
  const now=performance.now();taps=now-lastTap<=1000?taps+1:1;lastTap=now;
  if(taps===5){reset();openSettings()}
 });
 window.addEventListener('hashchange',reset);
 window.addEventListener('blur',reset);
})();
