"""Final report UI scope only. Synthetic profiles, all requests mocked or blocked."""
import base64,hashlib,io,json,mimetypes,subprocess
from pathlib import Path
from datetime import datetime,timezone
from urllib.parse import urlsplit
from PIL import Image,ImageChops
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'docs/reports-ui-final';OUT.mkdir(parents=True,exist_ok=True)
ORIGIN='https://mylisteningarchive.com';KEY='my-music-archive-pilot-v03'
source=(ROOT/'reports.js').read_text();seam='url=nextURL;prepared=result.file;';assert source.count(seam)==1
source=source.replace(seam,'window.__reportTest={file:result.file,model,snapshot,trace:result.trace};'+seam)
results=[];errors=[];unexpected=[];caa=[]
def done(name):results.append(name);print('PASS',name,flush=True)
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 def context(lang='ja',variant=None,width=393):
  c=browser.new_context(viewport={'width':width,'height':852},has_touch=width<600,service_workers='block')
  def route(r):
   u=urlsplit(r.request.url)
   if u.hostname=='coverartarchive.org':caa.append(r.request.url);r.fulfill(status=404,body='synthetic missing');return
   if u.scheme+'://'+u.netloc!=ORIGIN:unexpected.append(r.request.url);r.abort();return
   name=u.path.lstrip('/') or 'index.html'
   if name=='seed':r.fulfill(body='<html></html>',content_type='text/html');return
   f=ROOT/name
   if not f.is_file():r.fulfill(status=404,body='missing');return
   r.fulfill(body=source if name=='reports.js' else f.read_bytes(),content_type=mimetypes.guess_type(name)[0] or 'application/octet-stream')
  c.route('**/*',route);p=c.new_page();p.on('pageerror',lambda e:errors.append(str(e)))
  p.clock.set_fixed_time(datetime(2026,12,6,12,tzinfo=timezone.utc));p.goto(ORIGIN+'/seed');p.add_script_tag(content=(ROOT/'tests/report-fixtures.js').read_text())
  p.evaluate("""([lang,variant,key])=>{let rows=fixtures(variant==='long');if(variant==='empty')rows=[];if(variant==='caa')rows[0]={...rows[0],photo:'',id:'synthetic-id'};localStorage.setItem(key,JSON.stringify({version:3,listening:rows,collection:[],live:[]}));localStorage.setItem('mma-ui-language',lang);localStorage.setItem('umami.disabled','1')}""",[lang,variant,KEY])
  p.goto(ORIGIN+'/');p.evaluate('MLAReady');p.evaluate("""()=>{window.shareCalls=[];Object.defineProperty(navigator,'canShare',{configurable:true,value:()=>true});Object.defineProperty(navigator,'share',{configurable:true,value:data=>{shareCalls.push({active:navigator.userActivation.isActive,file:data.files[0]});return Promise.resolve()}});window.reportWrites=0;for(const name of ['add','put','delete','clear']){const fn=IDBObjectStore.prototype[name];IDBObjectStore.prototype[name]=function(...args){reportWrites++;return fn.apply(this,args)}}}""")
  return c,p
 def ready(p):p.wait_for_function("document.querySelector('.report-reading')&&!document.querySelector('.report-reading').hidden&&!document.querySelector('.report-share').disabled")
 def open_report(p,mode='weekly'):
  p.locator('#insights-screen').click();p.locator('#'+mode+'-report').click();ready(p)
 def check_model(p):
  m=p.evaluate('__reportTest.model');prefs=p.evaluate('__reportTest.snapshot')
  assert p.locator('.report-metrics dd').all_text_contents()==[str(m['total']),str(m['artists'])]
  assert p.locator('.report-album').evaluate_all('(rows)=>rows.map(r=>r.dataset.entryId)')==[r['record']['entryId'] for r in m['top']]
  assert p.locator('.report-album-title').all_text_contents()==[r['record']['title'] for r in m['top']]
  assert p.locator('.report-album-artist').all_text_contents()==[r['record']['artist'] for r in m['top']]
  assert p.locator('.report-rating').count()==(len(m['top']) if prefs['score'] else 0)
  if prefs['score']:assert p.locator('.report-rating .rating-number').all_text_contents()==[f"{r['score']:.1f}/5" for r in m['top']]
  assert p.locator('.report-percentage').all_text_contents()==[f"{r['count']/m['genreTotal']*100:.1f}%" for r in m['genres']]
  assert p.locator('.report-labels').count()==int(prefs['topLabels'])
  if prefs['topLabels']:assert p.locator('.report-label-name').all_text_contents()==[r['name'] for r in m['labels']]
  assert p.locator('.report-swatch').count()==len(m['genres'])
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
  assert p.locator('.report-dialog').evaluate('(e)=>e.scrollWidth<=e.clientWidth')
  assert p.locator('.report-rights a').get_attribute('target')=='_blank'
  return m
 def png(p,name=None):
  raw=base64.b64decode(p.evaluate("async()=>{let s='';for(const b of new Uint8Array(await __reportTest.file.arrayBuffer()))s+=String.fromCharCode(b);return btoa(s)}"))
  assert p.evaluate("async()=>{const a=new Uint8Array(await __reportTest.file.arrayBuffer()),b=new Uint8Array(await(await fetch(document.querySelector('.report-preview').src)).arrayBuffer());return a.length===b.length&&a.every((v,i)=>v===b[i])}")
  if name:(OUT/name).write_bytes(raw)
  return raw
 pixel_checks=[]
 for lang in ['ja','en']:
  c,p=context(lang);open_report(p);archive=p.evaluate('(key)=>localStorage.getItem(key)',KEY);ranking={}
  for mode in ['weekly','monthly']:
   for score in [True,False]:
    for labels in [True,False]:
     p.locator('.report-modes button').nth(int(mode=='monthly')).click();p.locator('#report-score').set_checked(score);p.locator('#report-labels').set_checked(labels);ready(p)
     m=check_model(p);ids=[r['record']['entryId'] for r in m['top']]
     if mode in ranking:assert ranking[mode]==ids
     ranking[mode]=ids
     assert len(ids)==(3 if mode=='weekly' else 5)
     assert p.locator('.report-loading').is_hidden() and p.locator('.report-status').is_hidden()
     assert not p.locator('.report-export').evaluate('(e)=>e.open')
     assert p.locator('.report-details,.report-actions,a[download]').count()==0
     assert 'Albumsは' not in p.locator('.report-body').inner_text()
     new=png(p);old=ROOT/f'docs/reports-evidence/{mode}-{lang}-score{int(score)}-labels{int(labels)}.png'
     im=Image.open(io.BytesIO(new)).convert('RGB');previous=Image.open(old).convert('RGB');assert im.size==(1080,1350)
     bbox=ImageChops.difference(im,previous).getbbox();assert bbox and bbox[1]>=1300 and bbox[3]<=1340,bbox
     assert im.crop((0,1300,1080,1350)).getextrema()==((17,17),(21,21),(27,27))
     pixel_checks.append({'mode':mode,'lang':lang,'score':score,'labels':labels,'changedPixelsBounds':bbox})
     if score and labels:
      (OUT/f'{mode}-{lang}.png').write_bytes(new)
      p.locator('.report-dialog').evaluate('(e)=>e.scrollTop=0');p.screenshot(path=str(OUT/f'{mode}-{lang}-reading.png'))
      p.locator('.report-dialog').screenshot(path=str(OUT/f'{mode}-{lang}-reading-viewport.png'))
      # Capture a complete reading view without changing its actual responsive width.
      p.locator('.report-dialog').evaluate('(e)=>{e.style.maxHeight="none";e.style.overflow="visible"}');p.locator('.report-modal').evaluate('(e)=>{e.style.position="absolute";e.style.alignItems="start"}');p.locator('.report-dialog').screenshot(path=str(OUT/f'{mode}-{lang}-reading-full.png'))
      p.locator('.report-dialog').evaluate('(e)=>{e.style.maxHeight="";e.style.overflow=""}');p.locator('.report-modal').evaluate('(e)=>{e.style.position="";e.style.alignItems=""}')
   done(lang+' '+mode+': settings, same model/ranking/File, only PNG domain pixels removed')
  assert p.evaluate('(key)=>localStorage.getItem(key)',KEY)==archive and p.evaluate('reportWrites')==0
  p.locator('.report-close').click();p.reload();p.evaluate('MLAReady');open_report(p,'monthly');assert not p.locator('#report-score').is_checked() and not p.locator('#report-labels').is_checked()
  p.locator('.report-close').click();c.close()
 (OUT/'matrix-results.json').write_text(json.dumps({'pixels':pixel_checks,'groups':results},ensure_ascii=False,indent=2)+'\n')
 # Initial and replacement generations, including a deliberately stale renderer promise.
 c,p=context();p.evaluate("""()=>{const render=MLAReportsRenderer.render;let first=true;MLAReportsRenderer.render=opts=>{if(first){first=false;return new Promise((resolve,reject)=>window.releaseOld=()=>render(opts).then(resolve,reject))}return render(opts)}}""")
 p.locator('#insights-screen').click();p.locator('#weekly-report').click();p.wait_for_function('() => typeof window.releaseOld === "function"');expect(p.locator('.report-loading')).to_be_visible();assert p.locator('.report-share').is_disabled();assert p.locator('.report-reading').is_hidden()
 p.locator('.report-share').evaluate('(e)=>e.onclick()');assert p.evaluate('shareCalls.length')==0;p.screenshot(path=str(OUT/'generating-ja.png'))
 p.locator('.report-modes button').nth(1).click();assert p.locator('.report-share').is_disabled();ready(p);assert check_model(p)['range']['mode']=='monthly';p.evaluate('releaseOld()');p.wait_for_timeout(50);assert p.evaluate('__reportTest.model.range.mode')=='monthly'
 p.locator('#report-score').uncheck();assert p.locator('.report-share').is_disabled();expect(p.locator('.report-loading')).to_be_visible();ready(p);assert not p.locator('.report-rating').count();done('initial/change spinner; share blocked before ready; stale Weekly cannot replace Monthly')
 # Header hit testing and real user activation at share invocation.
 head=p.locator('.report-heading').bounding_box()
 for y in [200,100000,0]:
  p.locator('.report-dialog').evaluate('(e,y)=>e.scrollTop=y',y);assert abs(p.locator('.report-heading').bounding_box()['y']-head['y'])<1
  for name in ['report-share','report-close']:
   button=p.locator('.'+name);rect=button.bounding_box();assert rect['width']>=44 and rect['height']>=44
   assert button.get_attribute('aria-label') and button.locator('svg').count()==1
   assert button.evaluate('e=>{const r=e.getBoundingClientRect();return e.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))}')
 for scenario in ['resolve','AbortError','NotAllowedError','DataError','InvalidStateError','unsupported']:
  p.evaluate("""scenario=>{window.shareCalls=[];Object.defineProperty(navigator,'canShare',{configurable:true,value:()=>scenario!=='unsupported'});Object.defineProperty(navigator,'share',{configurable:true,value:({files})=>{shareCalls.push({active:navigator.userActivation.isActive,file:files[0]});return scenario==='resolve'?Promise.resolve():Promise.reject(new DOMException('synthetic',scenario))}})}""",scenario)
  p.locator('.report-share').click();p.wait_for_timeout(20);text=p.locator('.report-status').inner_text();assert '保存完了' not in text and '保存しました' not in text
  assert not p.locator('.report-share').is_disabled()
  if scenario=='unsupported':assert p.evaluate('shareCalls.length')==0 and p.locator('.report-export').evaluate('(e)=>e.open')
  else:assert p.evaluate('shareCalls[0].active&&shareCalls[0].file===__reportTest.file')
 expect(p.locator('.report-preview')).to_be_visible();assert p.locator('.report-preview').evaluate('e=>e.currentSrc.startsWith("blob:")&&getComputedStyle(e).userSelect==="auto"');assert '-webkit-touch-callout:default' in (ROOT/'reports.css').read_text()
 assert not p.locator('a[download]').count();done('fixed accessible SVG icons; six share outcomes retain activation, exact File and long-press fallback')
 p.locator('.report-dialog').evaluate('(e)=>e.scrollTop=e.scrollHeight');p.screenshot(path=str(OUT/'sticky-bottom-ja.png'));p.locator('.report-close').click();assert not p.locator('.report-modal').count();c.close()
 for lang,variant,width in [('ja','long',320),('en','long',393),('ja','empty',393),('en','empty',1280)]:
  c,p=context(lang,variant,width);open_report(p)
  for mode in ['weekly','monthly']:
   p.locator('.report-modes button').nth(int(mode=='monthly')).click();ready(p);m=check_model(p)
   if variant=='long':assert p.locator('.report-album-title').first.inner_text()==m['top'][0]['record']['title']
   else:assert m['total']==0 and p.locator('.report-empty').count()==3
  p.screenshot(path=str(OUT/f'{variant}-{lang}.png'));done(lang+' '+variant+': both modes, full names/empty, no horizontal overflow');c.close()
 c,p=context(variant='caa');open_report(p);assert p.locator('.report-cover').first.inner_text()=='♫';before=len(caa);p.locator('#report-labels').uncheck();ready(p);assert len(caa)==before;done('reading covers reuse renderer decode/cache; failed CAA uses same placeholder without extra fetch');c.close()
 c,p=context();p.evaluate("""()=>{const render=MLAReportsRenderer.render;let fail=true;MLAReportsRenderer.render=opts=>{if(fail){fail=false;return Promise.reject(new Error('synthetic encode failure'))}return render(opts)}}""");p.locator('#insights-screen').click();p.locator('#weekly-report').click();expect(p.locator('.report-body > button')).to_be_visible();assert p.locator('.report-share').is_disabled() and p.locator('.report-loading').is_hidden();p.locator('.report-body > button').click();ready(p);done('generation error shows recoverable retry and never enables stale share');c.close()
 c,p=context('en');p.evaluate("""()=>{const render=MLAReportsRenderer.render;MLAReportsRenderer.render=opts=>new Promise((resolve,reject)=>window.releaseLoading=()=>render(opts).then(resolve,reject))}""");p.locator('#insights-screen').click();p.locator('#weekly-report').click();expect(p.locator('.report-loading')).to_be_visible();p.screenshot(path=str(OUT/'generating-en.png'));p.locator('.report-close').click();p.evaluate('releaseLoading()');p.wait_for_timeout(50);assert not p.locator('.report-modal').count();done('English loader and close during pending generation discard result');c.close()
 browser.close()
assert not errors and not unexpected,(errors,unexpected)
protected={}
for name in ['reports-model.js','terms.html','privacy.html','analytics.js','legal.js','legal.css','insights.js','insights.css','archive-store.js','photo-store.js','photo-lifecycle.js','recovery-export.js','brand.css','B-4.svg','josefin-sans.woff2']:
 old=subprocess.check_output(['git','show','46bc27a:'+name],cwd=ROOT);data=(ROOT/name).read_bytes();assert data==old,name;protected[name]=hashlib.sha256(data).hexdigest()
report={'status':'passed','scope':'UI/render integration only; all HTTP mocked; not device acceptance','groups':results,'settingsPNGPixelComparisons':pixel_checks,'protectedUnchanged':protected,'pageErrors':errors,'unexpectedExternalRequests':unexpected,'mockCAARequests':len(caa)}
(OUT/'results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('Groups passed:',len(results),'; PNG comparisons:',len(pixel_checks))
