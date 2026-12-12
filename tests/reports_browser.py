"""Current PR #71 report acceptance; synthetic data and intercepted HTTP only."""
import base64,hashlib,io,json,mimetypes,subprocess,os
from pathlib import Path
from datetime import datetime,timezone
from urllib.parse import urlsplit
from PIL import Image,ImageChops
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1];OUT=Path(os.environ.get('MLA_REPORT_EVIDENCE_DIR',str(ROOT/'docs/reports-detail-final')));OUT.mkdir(parents=True,exist_ok=True)
ORIGIN='https://mylisteningarchive.com';KEY='my-music-archive-pilot-v03';source=(ROOT/'reports.js').read_text();seam='url=nextURL;prepared=result.file;';assert source.count(seam)==1
source=source.replace(seam,'window.__reportTest={file:result.file,model,snapshot,trace:result.trace};'+seam)
results=[];errors=[];unexpected=[];caa=[];collector=[]
def done(name):results.append(name);print('PASS',name,flush=True)
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 def context(lang='ja',variant='normal',width=393,legacy=False,excluded=True):
  c=browser.new_context(viewport={'width':width,'height':852},has_touch=width<600,service_workers='block')
  def route(r):
   u=urlsplit(r.request.url)
   if u.hostname=='coverartarchive.org':caa.append(r.request.url);r.fulfill(status=404,body='synthetic missing');return
   if u.hostname=='gateway.umami.is':collector.append(r.request.url);r.fulfill(status=204,body='');return
   if u.scheme+'://'+u.netloc!=ORIGIN:unexpected.append(r.request.url);r.abort();return
   name=u.path.lstrip('/') or 'index.html'
   if name=='seed':r.fulfill(body='<html></html>',content_type='text/html');return
   f=ROOT/name
   if not f.is_file():r.fulfill(status=404,body='missing');return
   data=source if name=='reports.js' else (subprocess.check_output(['git','show','4946106:index.html'],cwd=ROOT) if legacy and name=='index.html' else f.read_bytes())
   r.fulfill(body=data,content_type=mimetypes.guess_type(name)[0] or 'application/octet-stream')
  c.route('**/*',route);p=c.new_page();p.on('pageerror',lambda e:errors.append(str(e)))
  p.clock.set_fixed_time(datetime(2026,12,6,12,tzinfo=timezone.utc));p.goto(ORIGIN+'/seed');p.add_script_tag(content=(ROOT/'tests/report-fixtures.js').read_text())
  p.evaluate("""([lang,variant,key,excluded])=>{let rows=fixtures(variant==='long');if(variant.startsWith('count'))rows=Array.from({length:Number(variant.slice(5))},(_,i)=>({...rows[i%rows.length],entryId:'count-'+i,date:'2026-12-02',rating:String(10-i)}));if(variant==='unrated')rows=rows.map(r=>({...r,rating:''}));if(variant==='caa')rows[0]={...rows[0],photo:'',id:'synthetic-id'};if(variant==='many'){const small=document.createElement('canvas');small.width=small.height=8;small.getContext('2d').fillRect(0,0,8,8);rows=Array.from({length:240},(_,i)=>({entryId:'many-'+i,date:'2026-12-02',artist:'Artist '+i%8,title:'Work '+i,rating:i%9===0?'':String(i%11),photo:small.toDataURL()}))}localStorage.setItem(key,JSON.stringify({version:3,listening:rows,collection:rows.slice(0,2),live:[]}));localStorage.setItem('mma-ui-language',lang);if(excluded)localStorage.setItem('umami.disabled','1');localStorage.setItem('mla-report-display-v1',JSON.stringify({version:1,score:true,topLabels:false}))}""",[lang,variant,KEY,excluded])
  p.goto(ORIGIN+'/');p.evaluate('MLAReady');p.evaluate("""()=>{window.shareCalls=[];window.drawn=[];const fill=CanvasRenderingContext2D.prototype.fillText;CanvasRenderingContext2D.prototype.fillText=function(text,x,y,...args){if(this.canvas.width===1080&&this.canvas.height===1350)drawn.push({text:String(text),x,y,width:this.measureText(text).width,font:this.font});return fill.call(this,text,x,y,...args)};Object.defineProperty(navigator,'canShare',{configurable:true,value:()=>true});Object.defineProperty(navigator,'share',{configurable:true,value:({files})=>{shareCalls.push({file:files[0],active:navigator.userActivation.isActive});return Promise.resolve()}});window.reportWrites=0;for(const name of ['add','put','delete','clear']){const fn=IDBObjectStore.prototype[name];IDBObjectStore.prototype[name]=function(...args){reportWrites++;return fn.apply(this,args)}}}""")
  return c,p
 def ready(p):p.wait_for_function("document.querySelector('.report-reading')&&!document.querySelector('.report-reading').hidden&&!document.querySelector('.report-share').disabled");p.wait_for_timeout(70)
 def open_report(p,mode='weekly'):
  p.locator('#archive-screen').click();p.locator('#'+mode+'-report').click();ready(p)
 def check_model(p):
  m=p.evaluate('__reportTest.model');flag=p.evaluate('__reportTest.snapshot.score');assert p.locator('.report-metrics dd').all_text_contents()==[str(m['total']),str(m['artists'])]
  assert p.locator('.report-album').evaluate_all('(rows)=>rows.map(r=>r.dataset.entryId)')==[r['record']['entryId'] for r in m['rows']]
  assert p.locator('.report-album-title').all_text_contents()==[r['record']['title'] for r in m['rows']]
  assert p.locator('.report-rating').count()==(len(m['rows']) if flag else 0)
  if flag:assert p.locator('.report-rating .rating-number').all_text_contents()==[f"{r['score']:.1f}/5" for r in m['rows'] if r['score'] is not None]
  assert p.locator('.report-preview').is_visible();assert p.locator('.report-stage').evaluate('(e)=>e.children[1].className')=='report-preview';assert not p.locator('.report-export,.report-reading .brand').count()
  assert not p.locator('.report-genres,.report-labels,#report-labels,.report-rights,.report-reading a').count()
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth') and p.locator('.report-dialog').evaluate('(e)=>e.scrollWidth<=e.clientWidth')
  trace=p.evaluate('__reportTest.trace');cards=trace['cards'];assert len(cards)==len(m['top'])<=5
  if len(cards)>1:
   assert cards[0]['size']>cards[1]['size'] and len(set(c['size'] for c in cards[1:]))==1
   assert len(set(c['y'] for c in cards[1:]))==1
  for card in cards:
   assert card['x']>=70 and card['x']+card['size']<=1011
   assert card['artistY']>card['titleEnd'] and card['artistEnd']<1235
   if card['scoreY'] is not None:assert card['artistEnd']<card['scoreY'] and card['scoreY']+(65 if card['size']>217 else 25)<1235
  for row in p.evaluate('drawn'):
   assert row['x']>=0 and row['x']+row['width']<=1081 and 0<row['y']<1350,row
   assert row['text'] not in ['Genres','Top Labels','mylisteningarchive.com']
  return m
 def png(p,name):
  data=base64.b64decode(p.evaluate("async()=>{let s='';for(const b of new Uint8Array(await __reportTest.file.arrayBuffer()))s+=String.fromCharCode(b);return btoa(s)}"));assert Image.open(io.BytesIO(data)).size==(1080,1350);(OUT/name).write_bytes(data);baseline=ROOT/'docs/reports-summary-design'/name
  if baseline.exists():
   a,b=Image.open(io.BytesIO(data)).convert('RGB'),Image.open(baseline).convert('RGB')
   assert ImageChops.difference(a,b).getbbox() is None,'Weekly/Monthly PNG changed: '+name
  assert p.evaluate("async()=>{const a=new Uint8Array(await __reportTest.file.arrayBuffer()),b=new Uint8Array(await(await fetch(document.querySelector('.report-preview').src)).arrayBuffer());return a.length===b.length&&a.every((v,i)=>v===b[i])}")
 def full_capture(p,name):
  p.locator('.report-dialog').evaluate('(e)=>{e.style.maxHeight="none";e.style.overflow="visible"}');p.locator('.report-modal').evaluate('(e)=>{e.style.position="absolute";e.style.alignItems="start"}');p.locator('.report-dialog').screenshot(path=str(OUT/name));p.locator('.report-dialog').evaluate('(e)=>{e.style.maxHeight="";e.style.overflow=""}');p.locator('.report-modal').evaluate('(e)=>{e.style.position="";e.style.alignItems=""}')
 for lang,width in [('ja',393),('en',1280)]:
  c,p=context(lang,width=width);p.locator('#insights-screen').click();p.wait_for_timeout(100);stats=p.locator('#listening-insights').inner_html()
  oldc,old=context(lang,width=width,legacy=True);old.locator('#insights-screen').click();
  comparable="e=>{const c=e.cloneNode(true);for(const n of c.querySelectorAll('.insight-score-row'))for(const a of ['data-entry-id','tabindex','role','aria-label'])n.removeAttribute(a);return c.innerHTML}"
  assert old.locator('#listening-insights').evaluate(comparable)==p.locator('#listening-insights').evaluate(comparable);oldc.close()
  card=p.locator('#listening-report-actions');assert card.get_attribute('class')=='panel report-entry-card';assert not p.locator('#listening-insights #listening-report-actions').count()
  assert p.locator('#listening-report-actions').is_hidden();p.locator('#archive-screen').click();assert p.locator('#listening-report-title').inner_text()==('リスニングレポート' if lang=='ja' else 'Listening Report')
  assert p.evaluate("document.getElementById('archive-panel').compareDocumentPosition(document.getElementById('listening-report-actions'))&Node.DOCUMENT_POSITION_FOLLOWING")
  if lang=='ja':card.scroll_into_view_if_needed();p.screenshot(path=str(OUT/'archive-report-card.png'))
  archive=p.evaluate('(k)=>localStorage.getItem(k)',KEY)
  for mode in ['weekly','monthly']:
   p.locator('#'+mode+'-report').click();ready(p);before=check_model(p);assert len(before['rows'])==(6 if mode=='weekly' else 7) and len(before['top'])==5
   if lang=='ja':png(p,mode+'.png');p.screenshot(path=str(OUT/(mode+'-reading.png')));full_capture(p,mode+'-reading-full.png')
   else:png(p,mode+'-en.png');p.screenshot(path=str(OUT/(mode+'-reading-en.png')))
   p.locator('#report-score').uncheck();ready(p);after=check_model(p);assert [r['record']['entryId'] for r in before['rows']]==[r['record']['entryId'] for r in after['rows']];png(p,mode+'-'+lang+'-score-off.png')
   assert p.evaluate('reportWrites')==0 and p.evaluate('(k)=>localStorage.getItem(k)',KEY)==archive
   p.locator('.report-close').click();assert p.locator('#listening-insights').inner_html()==stats
   p.locator('#'+mode+'-report').click();ready(p);assert not p.locator('#report-score').is_checked();p.locator('#report-score').check();ready(p);p.locator('.report-modes button').nth(int(mode=='weekly')).click();ready(p);check_model(p);p.locator('.report-close').click()
  for area in ['collection','live']:
   p.locator(f'[data-section={area}]').click();p.locator('#insights-screen').click();expect(card).to_be_hidden()
  done(lang+': existing Insights exact DOM, Archive-only card, both direct entries, all rows vs top5, mode/settings/persistence');c.close()
 for variant in ['count0','count1','count2','count3','count4','count5','count6','unrated','long','caa']:
  c,p=context(variant=variant,width=320 if variant=='long' else 393);open_report(p);m=check_model(p)
  if variant.startswith('count'):assert m['total']==int(variant[5:]) and len(m['top'])==min(5,m['total'])
  if variant=='unrated':assert m['rows'] and not m['top'] and p.locator('.report-unrated').count()==len(m['rows'])
  if variant=='caa':p.locator('.report-cover').first.scroll_into_view_if_needed();p.wait_for_timeout(100);assert p.locator('.report-cover').first.inner_text()=='♫';before=len(caa);p.locator('#report-score').uncheck();ready(p);assert len(caa)==before
  png(p,variant+'.png');p.locator('#report-score').uncheck();ready(p);check_model(p);done(variant+': natural PNG layout and score toggle');c.close()
 c,p=context(variant='many');open_report(p);m=check_model(p);assert len(m['rows'])==240 and len(m['top'])==5
 for y in [500,20000,1000000,0]:p.locator('.report-dialog').evaluate('(e,y)=>e.scrollTop=y',y);p.wait_for_timeout(70);assert p.locator('.report-reading canvas').count()<30
 p.locator('.report-dialog').evaluate('(e)=>e.scrollTop=e.scrollHeight');assert p.locator('.report-heading').bounding_box()['y']<100;p.screenshot(path=str(OUT/'many-bottom.png'));done('240 records remain in score order, scrollable, visible thumbnail canvases bounded');c.close()
 c,p=context();p.evaluate("""()=>{const render=MLAReportsRenderer.render;let first=true;MLAReportsRenderer.render=opts=>{if(first){first=false;return new Promise((resolve,reject)=>window.releaseOld=()=>render(opts).then(resolve,reject))}return render(opts)}}""");p.locator('#archive-screen').click();p.locator('#weekly-report').click();p.wait_for_function('()=>typeof releaseOld==="function"');expect(p.locator('.report-loading')).to_be_visible();assert p.locator('.report-share').is_disabled();p.screenshot(path=str(OUT/'generating.png'));p.locator('.report-share').evaluate('(e)=>e.onclick()');assert not p.evaluate('shareCalls.length');p.locator('.report-modes button').nth(1).click();ready(p);p.evaluate('releaseOld()');p.wait_for_timeout(70);assert p.evaluate('__reportTest.model.range.mode')=='monthly'
 for scenario in ['resolve','AbortError','NotAllowedError','DataError','InvalidStateError','unsupported']:
  p.evaluate("""scenario=>{shareCalls=[];Object.defineProperty(navigator,'canShare',{configurable:true,value:()=>scenario!=='unsupported'});Object.defineProperty(navigator,'share',{configurable:true,value:({files})=>{shareCalls.push({file:files[0],active:navigator.userActivation.isActive});return scenario==='resolve'?Promise.resolve():Promise.reject(new DOMException('synthetic',scenario))}})}""",scenario)
  p.locator('.report-share').click();p.wait_for_timeout(30);assert not p.locator('.report-share').is_disabled();text=p.locator('.report-status').inner_text();assert '保存完了' not in text and '保存しました' not in text
  if scenario=='AbortError':assert p.locator('.report-status').is_hidden()
  if scenario=='unsupported':assert not p.evaluate('shareCalls.length') and p.locator('.report-preview').is_visible()
  else:assert p.evaluate('shareCalls[0].active&&shareCalls[0].file===__reportTest.file')
 for name in ['report-share','report-close']:
  r=p.locator('.'+name).bounding_box();assert r['height']>=44 and r['width']>=44 and p.locator('.'+name).get_attribute('aria-label')
 p.locator('.report-close').click();done('spinner, stale result discard, fixed icons, six share outcomes preserve activation and File, long press fallback');c.close()
 c,p=context(excluded=False);initial=len(collector);assert initial>0;open_report(p);p.locator('#report-score').uncheck();ready(p);assert len(collector)==initial;done('formal-origin mocked analytics positive control: no report events added');c.close()
 browser.close()
assert not errors and not unexpected,(errors,unexpected)
protected={}
for name in ['terms.html','privacy.html','analytics.js','legal.js','legal.css','archive-store.js','photo-store.js','photo-lifecycle.js','recovery-export.js','brand.css','B-4.svg','josefin-sans.woff2']:
 data=(ROOT/name).read_bytes();assert data==subprocess.check_output(['git','show','4946106:'+name],cwd=ROOT);protected[name]=hashlib.sha256(data).hexdigest()
report={'status':'passed','groups':results,'scope':'Chromium mobile-size/desktop mocks; not iPhone Safari/WebKit or Android device acceptance','protected':protected,'pageErrors':errors,'unexpectedExternalRequests':unexpected,'CAARequestsMocked':True,'collectorMocked':True};(OUT/'results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('Groups passed:',len(results))
