"""ALT-UI-01: native input/touch boundaries, modal intent, PNG pixels; synthetic only."""
import asyncio,base64,csv,hashlib,io,json,mimetypes,os,subprocess,sys
from datetime import datetime,timezone
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit
from PIL import Image
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[1]
OUT=Path(os.environ.get('MLA_REPORT_EVIDENCE_DIR',str(ROOT/'docs/alt-ui-01')));OUT.mkdir(parents=True,exist_ok=True)
BASE=os.environ.get('MLA_ALT_BASE_REF','0e1b49f31ea4048689f86701c7823e886cb3e3d1');ORIGIN='https://alt-ui-test.invalid'
SEED=r'''lang=>{const c=document.createElement('canvas');c.width=c.height=24;const x=c.getContext('2d');x.fillStyle='#97c4ce';x.fillRect(0,0,24,24);x.fillStyle='#e08aa1';x.fillRect(4,4,8,8);const photo=c.toDataURL();const rows=Array.from({length:65},(_,i)=>({entryId:'alt-'+i,id:'synthetic-'+i,title:i===0?'マリアード・ベイビー 長い日本語の作品名':'Synthetic Album '+i,artist:'Synthetic Artist '+i%12,date:'2026-12-08',release:'2026',rating:i%19===0?'':String(i%11),photo,memo:'Synthetic only'}));localStorage.setItem('my-music-archive-pilot-v03',JSON.stringify({version:3,listening:rows.concat(rows.slice(0,12).map(r=>({...r,entryId:'past-'+r.entryId,title:'2025 '+r.title,date:'2025-12-08',release:'2025'}))),collection:rows.slice(0,3).map(r=>({...r,entryId:'collection-'+r.entryId})),live:[{entryId:'live-alt',title:'Synthetic Live',date:'2026-12-08',venue:'Synthetic Hall',artists:['Synthetic Artist'],rating:'4',memo:'Synthetic only',photo:''}]}));localStorage.setItem('mma-ui-language',lang);localStorage.setItem('umami.disabled','1');window.calls=[];window.shareCase='resolve';window.setShareCase=s=>{shareCase=s;Object.defineProperty(navigator,'canShare',{configurable:true,value:()=>s!=='unsupported'});Object.defineProperty(navigator,'share',{configurable:true,value:data=>{calls.push({file:data.files[0],active:navigator.userActivation.isActive});return s==='resolve'?Promise.resolve():Promise.reject(new DOMException('Synthetic',s))}})};setShareCase('resolve');window.renders=0;let renderer;Object.defineProperty(window,'MLAReportsRenderer',{configurable:true,get:()=>renderer,set:r=>{const render=r.render;r.render=(...a)=>{renders++;return render(...a)};renderer=r}})}'''
@lru_cache(maxsize=None)
def old(name):return subprocess.check_output(['git','show',BASE+':'+name],cwd=ROOT)
async def setup(browser,lang,mobile,baseline=False,standalone=False):
 opts={'viewport':{'width':1280,'height':900},'has_touch':False}
 if mobile:opts={'viewport':{'width':412,'height':915},'screen':{'width':412,'height':915},'is_mobile':True,'has_touch':True}
 c=await browser.new_context(**opts,service_workers='block');p=await c.new_page();errors=[];net=[];p.on('pageerror',lambda e:errors.append(str(e)))
 async def route(r):
  u=urlsplit(r.request.url)
  if u.scheme+'://'+u.netloc!=ORIGIN:net.append(r.request.url);await r.abort();return
  name=u.path.lstrip('/') or 'index.html';f=ROOT/name
  if not f.is_file():await r.fulfill(status=404,body='local missing');return
  data=old(name) if baseline else f.read_bytes()
  if name=='reports.js':data=data.replace(b'url=nextURL;prepared=result.file;',b'window.testReport={file:result.file,model,snapshot,trace:result.trace};url=nextURL;prepared=result.file;')
  await r.fulfill(body=data,content_type=mimetypes.guess_type(name)[0] or 'application/octet-stream')
 await c.route('**/*',route);await c.add_init_script('('+SEED+')('+json.dumps(lang)+')')
 if standalone:await c.add_init_script("const native=matchMedia;window.matchMedia=q=>{const m=native(q);if(q==='(display-mode: standalone)')Object.defineProperty(m,'matches',{value:true});return m}")
 await p.clock.set_fixed_time(datetime(2026,12,13,12,tzinfo=timezone.utc));await p.goto(ORIGIN);await p.evaluate('MLAReady');return c,p,errors,net
async def ready(p):await p.wait_for_function('document.querySelector(".report-share")&&!document.querySelector(".report-share").disabled')
async def press(p,selector,mobile):
 if mobile:await p.locator(selector).first.tap()
 else:await p.locator(selector).first.click()
async def background(p,mobile):
 if mobile:await p.touchscreen.tap(2,5)
 else:await p.mouse.click(2,5)
async def isopen(p):return await p.locator('.report-modal').count()>0
async def opened(p,mobile,mode='yearly',filtered=False):
 await press(p,'#'+mode+'-report',mobile);await ready(p)
 if await p.locator('#report-release-only').is_checked()!=filtered:await p.locator('#report-release-only').set_checked(filtered);await ready(p)
 await p.evaluate('calls=[];setShareCase("resolve")')
async def close(p,mobile):
 if await isopen(p):await press(p,'.report-close',mobile)
 assert not await isopen(p)
async def valid_file(p):
 assert await p.evaluate('async()=>{const a=new Uint8Array(await testReport.file.arrayBuffer()),b=new Uint8Array(await(await fetch(document.querySelector(".report-preview").src)).arrayBuffer());return a.length===b.length&&a.every((v,i)=>v===b[i])}')
async def main():
 results=[];pixels=[]
 async with async_playwright() as pw:
  browser=await pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
  for lang,mobile,standalone in [('ja',True,False),('en',True,False),('ja',False,False),('en',False,False),('ja',True,True)]:
   label=lang+('-touch' if mobile else '-mouse')+('-standalone-flag' if standalone else '')
   c,p,errors,net=await setup(browser,lang,mobile,standalone=standalone);checks=[]
   def done(name,**data):checks.append({'case':name,**data});print('PASS',label,name,flush=True)
   for filtered in [False,True]:
    for committed in [False,True]:
     await opened(p,mobile,filtered=filtered);await p.evaluate('window.oldFile=testReport.file;calls=[]');await p.locator('.report-period-picker').fill('2025')
     if committed:await p.locator('.report-period-picker').press('Tab');await ready(p)
     await press(p,'.report-share',mobile);assert await isopen(p);await ready(p);assert await p.locator('.report-period-picker').input_value()=='2025';assert await p.evaluate('testReport.model.releaseYear')==2025
     assert await p.evaluate('calls.every(c=>c.file!==oldFile&&c.active)');assert await p.evaluate('testReport.model.total')==12;await valid_file(p);await press(p,'.report-share',mobile);assert await p.evaluate('calls.at(-1).file===testReport.file&&calls.at(-1).active')
     done('year edit/share',filtered=filtered,committed=committed,year=2025);await close(p,mobile)
    for action in ['inside','background','close']:
     await opened(p,mobile,filtered=filtered);await p.locator('.report-period-picker').fill('2025')
     if action=='background':await background(p,mobile);assert not await isopen(p)
     elif action=='close':await press(p,'.report-close',mobile);assert not await isopen(p)
     else:
      await press(p,'.report-modes button:nth-child(2)',mobile);assert await isopen(p);await ready(p);await close(p,mobile)
     done('dirty year/'+action,filtered=filtered)
   for value in ['2026','0','','2027']:
    await opened(p,mobile);await p.locator('.report-period-picker').fill(value);await press(p,'.report-share',mobile);assert await isopen(p);await ready(p);year=await p.evaluate('testReport.model.releaseYear');assert year==2026;assert await p.locator('.report-period-picker').input_value()=='2026';assert await p.evaluate('calls.every(c=>c.file===testReport.file&&c.active)');done('unchanged/invalid year',value=value,selectedYear=year);await close(p,mobile)
   for mode,value in [('weekly','2025-12-30'),('monthly','2025-12')]:
    for committed in [False,True]:
     await opened(p,mobile,mode);await p.locator('.report-period-picker').fill(value)
     if committed:await p.locator('.report-period-picker').press('Tab');await ready(p)
     await press(p,'.report-share',mobile);assert await isopen(p);await ready(p);assert await p.evaluate('testReport.model.range.start.startsWith("2025-")');await press(p,'.report-share',mobile);await valid_file(p);await p.locator('.report-modes button:nth-child(3)').click();await ready(p);await background(p,mobile);assert not await isopen(p);done('period edit/share/switch/background',mode=mode,committed=committed)
   # No-op viewing, cancellation and share failures preserve the prepared image.
   await opened(p,mobile);count=await p.evaluate('renders');await p.evaluate('window.kept=testReport.file');await press(p,'.report-more',mobile);assert await p.locator('.report-album').count()==60
   await press(p,'.report-album:nth-child(40)',mobile);await press(p,'#view-close',mobile);await ready(p);assert await p.evaluate('renders')==count and await p.evaluate('testReport.file===kept');assert await p.locator('.report-album').count()==60
   for scenario in ['AbortError','NotAllowedError','unsupported','resolve']:
    await p.evaluate('s=>setShareCase(s)',scenario);await press(p,'.report-share',mobile);await ready(p);assert await p.evaluate('testReport.file===kept');status=await p.locator('.report-status').inner_text();assert (not status) if scenario=='AbortError' else bool(status);assert await p.evaluate('renders')==count
   done('more/detail/no-op render + share success/cancel/error/fallback');await close(p,mobile)
   # Interrupted/dragged operations cannot authorize the next background click.
   await opened(p,mobile)
   for area in ['.report-modal','.report-dialog']:
    await p.locator(area).dispatch_event('pointerdown',{'isPrimary':True,'button':0,'pointerId':7});await p.locator('.report-modal').dispatch_event('pointerup',{'isPrimary':True,'button':0,'pointerId':7});await p.locator('.report-modal').dispatch_event('pointercancel',{'isPrimary':True,'pointerId':7});await p.locator('.report-modal').dispatch_event('click',{'detail':1});assert await isopen(p)
   rect=await p.locator('.report-heading').bounding_box();await p.mouse.move(rect['x']+30,rect['y']+20);await p.mouse.down();await p.mouse.move(2,5);await p.mouse.up();assert await isopen(p)
   await p.mouse.move(2,5);await p.mouse.down();await p.mouse.move(rect['x']+30,rect['y']+20);await p.mouse.up();assert await isopen(p);await background(p,mobile);assert not await isopen(p);done('cancel, inside↔background drag, next native background')
   await opened(p,mobile);await p.locator('.report-close').focus();await p.keyboard.press('Enter');assert not await isopen(p);await opened(p,mobile);await p.keyboard.press('Escape');assert not await isopen(p);await opened(p,mobile);await p.locator('.report-close').focus();await p.keyboard.press('Space');assert not await isopen(p);done('keyboard close Enter/Space/Escape and reopen')
   # Begin generation deterministically; closing must not retain a stale gesture/result.
   await opened(p,mobile);await p.evaluate('''()=>{const render=MLAReportsRenderer.render;window.hold=true;MLAReportsRenderer.render=async o=>{if(hold){hold=false;await new Promise(ok=>window.releaseOld=ok)}return render(o)}}''');await p.locator('#report-score').uncheck();await p.wait_for_function('typeof releaseOld==="function"');assert await p.locator('.report-share').is_disabled();assert await p.locator('.report-loading').is_visible();await p.evaluate('calls=[];document.querySelector(".report-share").onclick()');assert await p.evaluate('calls.length')==0;await close(p,mobile);await opened(p,mobile,'weekly');await p.evaluate('releaseOld()');await ready(p);assert await p.evaluate('testReport.model.range.mode')=='weekly';await close(p,mobile);done('close during generation, share guard and fresh restart')
   for section in ['listening','collection','live']:
    await press(p,'[data-section='+section+']',mobile);await press(p,'#archive-screen',mobile);await press(p,'#library button[data-entry-id]',mobile);assert await p.locator('#view-modal').evaluate('e=>e.classList.contains("open")');await press(p,'#view-edit',mobile);assert await p.locator('#modal').evaluate('e=>e.classList.contains("open")');await press(p,'#close',mobile);assert not await p.locator('#modal').evaluate('e=>e.classList.contains("open")')
    await press(p,'#library button[data-entry-id]',mobile);await background(p,mobile);assert not await p.locator('#view-modal').evaluate('e=>e.classList.contains("open")');await press(p,'#insights-screen',mobile);assert await p.locator('#insights-content').is_visible();done('existing detail/edit/close/background/Insights',section=section)
   assert not errors and not net,(errors,net);results.append({'profile':label,'checks':checks,'pageErrors':errors,'externalRequests':net,'realDevice':False});(OUT/'backdrop-results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2));await c.close()
  # Exact same inputs before/after; only modal event handling differs.
  for version in ['before','after']:
   c,p,errors,net=await setup(browser,'ja',False,baseline=version=='before')
   for name,mode,filtered in [('Weekly','weekly',False),('Monthly','monthly',False),('Yearly','yearly',False),('AOTY','yearly',True)]:
    await opened(p,False,mode,filtered);raw=base64.b64decode(await p.evaluate('''async()=>{let s='';for(const v of new Uint8Array(await testReport.file.arrayBuffer()))s+=String.fromCharCode(v);return btoa(s)}'''));path=OUT/(name+'-'+version+'.png');path.write_bytes(raw);im=Image.open(io.BytesIO(raw)).convert('RGBA');assert im.size==((1080,1512) if mode=='yearly' else (1080,1350));same=None
    if version=='after':same=im.tobytes()==Image.open(OUT/(name+'-before.png')).convert('RGBA').tobytes();assert same,name
    pixels.append({'version':version,'kind':name,'size':im.size,'pixelSHA256':hashlib.sha256(im.tobytes()).hexdigest(),'samePixels':same});await close(p,False)
   assert not errors and not net;await c.close()
  await browser.close()
 (OUT/'backdrop-pixels.json').write_text(json.dumps(pixels,indent=2));print('COMPLETE',sum(len(r['checks']) for r in results),'groups; PNG all pixels equal',flush=True)
async def touch_gestures():
 results=[]
 async with async_playwright() as pw:
  b=await pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
  for lang in ['ja','en']:
   c,p,errors,net=await setup(b,lang,True,standalone=lang=='ja');await opened(p,True);await p.evaluate("window.pointerEnds=[];document.addEventListener('pointercancel',e=>pointerEnds.push(e.type),true)");session=await c.new_cdp_session(p)
   await session.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':250,'y':700}]})
   for y in [620,540,460,380]:
    await session.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':250,'y':y}]});await asyncio.sleep(.02)
   await session.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});await p.wait_for_function('document.querySelector(".report-dialog").scrollTop>30');assert await isopen(p);assert await p.evaluate('pointerEnds.length')>0
   await p.evaluate('''()=>new Promise(ok=>{const d=document.querySelector('.report-dialog');let last=d.scrollTop,steady=0;function check(){const next=d.scrollTop;steady=Math.abs(next-last)<.1?steady+1:0;last=next;if(steady>=3)ok();else requestAnimationFrame(check)}requestAnimationFrame(check)})''');await p.locator('.report-dialog').evaluate('e=>e.scrollTop=0')
   before=await p.evaluate('renders');await p.evaluate('calls=[];window.gestureFile=testReport.file');await p.locator('.report-period-picker').fill('2026');await p.locator('.report-period-picker').press('Tab');await ready(p)
   for _ in range(3):await press(p,'.report-share',True);await ready(p)
   assert await p.evaluate('calls.length===3&&calls.every(c=>c.file===gestureFile&&c.active)&&renders')==before
   await session.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':40,'y':45}]});await session.send('Input.dispatchTouchEvent',{'type':'touchCancel','touchPoints':[]});await p.locator('.report-modal').dispatch_event('click',{'detail':1});assert await isopen(p);await background(p,True);assert not await isopen(p)
   await opened(p,True);await session.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':2,'y':5}]});await p.keyboard.press('Escape');await session.send('Input.dispatchTouchEvent',{'type':'touchCancel','touchPoints':[]});assert not await isopen(p);await opened(p,True);await p.locator('.report-modal').dispatch_event('click',{'detail':1});assert await isopen(p);await close(p,True)
   assert not errors and not net;results.append({'language':lang,'nativeScrollCanceledPointer':True,'consecutiveShareTaps':3,'unchangedYearNoExtraPNG':True,'touchCancelDoesNotDismiss':True,'freshBackdropWorks':True,'closeMidGestureDoesNotLeak':True,'pageErrors':errors,'externalRequests':net});await c.close()
  await b.close()
 (OUT/'touch-gestures.json').write_text(json.dumps(results,indent=2));print('PASS native touch scroll/cancel/repeated taps/unchanged input/reopen',len(results),'languages')
async def related_modals():
 results=[]
 async with async_playwright() as pw:
  b=await pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
  for lang,mobile in [('ja',True),('en',False)]:
   c,p,errors,net=await setup(b,lang,mobile)
   # Observe only global handlers added after startup; no event behavior changes.
   await p.evaluate('''()=>{window.liveHandlers=new Map();const add=EventTarget.prototype.addEventListener,remove=EventTarget.prototype.removeEventListener;const watched=(t,n)=>(t===document&&n==='keydown')||(t===window&&n==='storage')||(t===document.getElementById('ui-language')&&n==='change');EventTarget.prototype.addEventListener=function(n,f,...rest){if(watched(this,n)){if(!liveHandlers.has(f))liveHandlers.set(f,new Set());liveHandlers.get(f).add(n)}return add.call(this,n,f,...rest)};EventTarget.prototype.removeEventListener=function(n,f,...rest){if(watched(this,n)){liveHandlers.get(f)?.delete(n);if(liveHandlers.get(f)?.size===0)liveHandlers.delete(f)}return remove.call(this,n,f,...rest)}}''')
   for _ in range(10):await opened(p,mobile);await close(p,mobile)
   assert await p.evaluate('liveHandlers.size')==0
   for section in ['listening','collection','live']:
    await press(p,'[data-section='+section+']',mobile);await press(p,'#archive-screen',mobile);await press(p,'#library button[data-entry-id]',mobile);await press(p,'#view-edit',mobile);await background(p,mobile);assert not await p.locator('#modal').evaluate('e=>e.classList.contains("open")')
    await press(p,'#library button[data-entry-id]',mobile);await press(p,'#view-close',mobile)
   await press(p,'[data-section=listening]',mobile);await press(p,'#insights-screen',mobile);await press(p,'.insight-score-row',mobile);assert await p.locator('#view-modal').evaluate('e=>e.classList.contains("open")');await press(p,'#view-close',mobile);assert await p.locator('#insights-content').is_visible();assert await p.evaluate('liveHandlers.size')==0
   assert not errors and not net;results.append({'language':lang,'reportOpenCloseCycles':10,'globalHandlerResidue':0,'otherEditBackdropAreas':['Listening','Collection','Live'],'InsightsDetailReturn':True,'pageErrors':errors,'externalRequests':net});await c.close()
  await b.close()
 (OUT/'related-modals.json').write_text(json.dumps(results,indent=2));print('PASS related modals and global handler cleanup',len(results),'profiles')
if __name__=='__main__':asyncio.run(related_modals() if '--modals-only' in sys.argv else touch_gestures() if '--gestures-only' in sys.argv else main())


