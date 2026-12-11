"""Integrated synthetic Chromium verification. All HTTP is fulfilled or blocked.
No production, LAB, CAA, analytics collector or personal profile is accessed.
"""
import base64,hashlib,json,mimetypes,subprocess,csv,io
from pathlib import Path
from datetime import datetime,timezone
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from unified_archive import STATE

ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'docs/reports-evidence';OUT.mkdir(parents=True,exist_ok=True)
ORIGIN='https://mylisteningarchive.com';KEY='my-music-archive-pilot-v03';PREF='mla-report-display-v1'
seam="url=nextURL;prepared=result.file;"
source=(ROOT/'reports.js').read_text();assert source.count(seam)==1
source=source.replace(seam,"window.__reportTest={file:result.file,model,snapshot,trace:result.trace};"+seam)
fixtures=(ROOT/'tests/report-fixtures.js').read_text();results=[];all_errors=[];blocked=[];collector=[]

def done(name):results.append(name);print('PASS',name,flush=True)
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 def context(lang='ja',width=393,missing=False,preferences=None,storage_failure=False,excluded=True,caa=False,variant=None):
  ctx=browser.new_context(viewport={'width':width,'height':852 if width<600 else 1400},has_touch=width<600,service_workers='block',accept_downloads=True)
  def route(r):
   u=urlsplit(r.request.url)
   if u.hostname=='gateway.umami.is':collector.append(r.request.url);r.fulfill(status=204,body='');return
   if u.hostname=='coverartarchive.org':blocked.append('CAA mock 404');r.fulfill(status=404,body='not found');return
   if u.scheme+'://'+u.netloc!=ORIGIN:blocked.append(r.request.url);r.abort();return
   name=u.path.lstrip('/') or 'index.html'
   if name=='seed':r.fulfill(body='<html><body>synthetic seed</body></html>',content_type='text/html');return
   f=ROOT/name
   if not f.is_file():r.fulfill(status=404,body='missing');return
   body=source if name=='reports.js' else f.read_bytes()
   if missing is True and name in ['reports-model.js','reports-renderer.js','reports.js']:body=b'/* deliberately unavailable versioned asset */'
   if missing=='css' and name=='reports.css':body=b'/* deliberately missing CSS */'
   r.fulfill(body=body,content_type=mimetypes.guess_type(name)[0] or 'application/octet-stream')
  ctx.route('**/*',route);p=ctx.new_page();errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
  p.clock.set_fixed_time(datetime(2026,12,6,12,tzinfo=timezone.utc));p.goto(ORIGIN+'/seed');p.add_script_tag(content=fixtures)
  seed=p.evaluate('''variant => {let rows=fixtures(variant==='long');if(variant==='empty')rows=[];if(variant==='unrated')rows=rows.map(r=>({...r,rating:''}));return {version:3,listening:rows,collection:rows.slice(0,2),live:[{entryId:'live-1',title:'Synthetic show',date:'2026-12-01',artists:['Synthetic Artist'],venue:'Synthetic Hall',rating:'0.0',memo:'unchanged'}]}}''',variant)
  if caa:seed['listening'][0].update(photo='',id='synthetic-caa-id')
  p.evaluate('''([key,seed,lang,pref,excluded])=>{localStorage.setItem(key,JSON.stringify(seed));localStorage.setItem('mma-ui-language',lang);if(pref!==null)localStorage.setItem('mla-report-display-v1',JSON.stringify(pref));if(excluded)localStorage.setItem('umami.disabled','1')}''',[KEY,seed,lang,preferences,excluded])
  p.goto(ORIGIN+'/');p.evaluate('MLAReady');p.wait_for_function("!document.querySelector('main.shell').inert")
  if storage_failure:p.evaluate('''()=>{const set=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){if(k==='mla-report-display-v1')throw new DOMException('synthetic quota','QuotaExceededError');return set.call(this,k,v)}}''')
  return ctx,p,errors,seed
 def ready(p):p.wait_for_function("document.querySelector('.report-preview')&&!document.querySelector('.report-preview').hidden&&!document.querySelector('.report-share').disabled")
 def open_report(p,mode='weekly'):
  p.locator('#insights-screen').click();p.locator('#'+mode+'-report').click();ready(p)
 def export_image(p,name):
  data=p.evaluate('''async()=>{let s='';for(const n of new Uint8Array(await __reportTest.file.arrayBuffer()))s+=String.fromCharCode(n);return btoa(s)}''');png=base64.b64decode(data);assert png[:8]==b'\x89PNG\r\n\x1a\n';(OUT/name).write_bytes(png)
  assert p.evaluate('''async()=>{const a=new Uint8Array(await __reportTest.file.arrayBuffer()),b=new Uint8Array(await(await fetch(document.querySelector('.report-preview').src)).arrayBuffer());return a.length===b.length&&a.every((v,i)=>v===b[i])}''')
  return {'file':name,'bytes':len(png),'sha256':hashlib.sha256(png).hexdigest()}
 images=[]
 for lang in ['ja','en']:
  ctx,p,errors,seed=context(lang)
  baseline=p.evaluate(STATE);legacy=p.evaluate('(k)=>localStorage.getItem(k)',KEY);flag=p.evaluate("localStorage.getItem('umami.disabled')")
  p.evaluate('''()=>{window.reportIDBWrites=0;for(const name of ['add','put','delete','clear']){const fn=IDBObjectStore.prototype[name];IDBObjectStore.prototype[name]=function(...a){reportIDBWrites++;return fn.apply(this,a)}}}''')
  open_report(p);baseline_ranks={}
  for mode in ['weekly','monthly']:
   for scores in [True,False]:
    for labels in [True,False]:
     p.locator('.report-modes button').nth(int(mode=='monthly')).click()
     p.locator('#report-score').set_checked(scores);p.locator('#report-labels').set_checked(labels);ready(p)
     model=p.evaluate('__reportTest.model');assert model['total']==(6 if mode=='weekly' else 7)
     ids=[r['record']['entryId'] for r in model['top']]
     assert len(ids)==(3 if mode=='weekly' else 5)
     if mode in baseline_ranks:assert baseline_ranks[mode]==ids
     else:baseline_ranks[mode]=ids
     name=f'{mode}-{lang}-score{int(scores)}-labels{int(labels)}.png';images.append(export_image(p,name))
     geometry=p.evaluate('__reportTest.trace.geometry');assert geometry['topAlbums']['height']==(560 if scores else 512)
     assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
  assert p.evaluate(STATE)==baseline;assert p.evaluate('reportIDBWrites')==0
  assert p.evaluate('(k)=>localStorage.getItem(k)',KEY)==legacy and p.evaluate("localStorage.getItem('umami.disabled')")==flag
  p.locator('.report-close').click();assert p.evaluate("document.querySelector('main.shell').inert")==False
  p.reload();p.evaluate('MLAReady');open_report(p,'monthly');assert not p.locator('#report-score').is_checked() and not p.locator('#report-labels').is_checked()
  done(lang+': 8 PNG settings, shared ranking, persisted preferences, exact preview/File, no IDB/archive/flag writes')
  p.locator('.report-close').click()
  # Keep existing Insights controls and scroll; report opening must not rerender them.
  section=p.locator('#listening-insights [data-insight=genre]');section.get_by_role('button',name='ランキング' if lang=='ja' else 'Ranking',exact=True).click()
  score_section=p.locator('#listening-insights [data-insight=score]');score_section.get_by_role('button',name='鑑賞年' if lang=='ja' else 'Listening Year',exact=True).click()
  score_year=score_section.locator('.insight-year-label select');score_year.select_option('2026');p.evaluate("window.reportOriginalYearSelect=document.querySelector('#listening-insights [data-insight=score] .insight-year-label select')")
  p.evaluate('scrollTo(0,400)');old=p.locator('#listening-insights').inner_html();y=p.evaluate('scrollY')
  p.evaluate("document.getElementById('weekly-report').click()");ready(p);p.keyboard.press('Escape');assert p.locator('#listening-insights').inner_html()==old;assert abs(p.evaluate('scrollY')-y)<=1
  assert score_year.input_value()=='2026' and p.evaluate("reportOriginalYearSelect===document.querySelector('#listening-insights [data-insight=score] .insight-year-label select')")
  for area in ['collection','live']:
   p.locator(f'[data-section={area}]').click();p.locator('#insights-screen').click();expect(p.locator('#listening-report-actions')).to_be_hidden();assert p.locator('#'+area+'-insights .insight-metrics strong').first.inner_text()==str(len(seed[area]))
  done(lang+': Insights DOM/scroll preserved; Collection/Live retain metrics and no report buttons')
  with p.expect_download() as dl:p.locator('#export-csv').click()
  csv_text=Path(dl.value.path()).read_text(encoding='utf-8-sig');csv_rows=list(csv.DictReader(io.StringIO(csv_text)))
  assert len(csv_rows)==sum(len(seed[a]) for a in ['listening','collection','live'])
  assert csv_rows[0]['rating_5']=='5.0' and PREF not in csv_text
  assert p.evaluate(STATE)==baseline
  done(lang+': existing CSV contents and storage unchanged after report preferences')
  all_errors.extend(errors);ctx.close()
 # Share user-activation and recovery branches in the integrated modal.
 ctx,p,errors,seed=context();open_report(p);share_results=[]
 for scenario in ['resolve','AbortError','NotAllowedError','DataError','InvalidStateError','unsupported']:
  p.evaluate('''scenario=>{window.reportShare=null;Object.defineProperty(navigator,'canShare',{configurable:true,value:()=>scenario!=='unsupported'});Object.defineProperty(navigator,'share',{configurable:true,value:data=>{reportShare={active:navigator.userActivation.isActive,type:data.files[0].type,bytes:data.files[0].size};return scenario==='resolve'?Promise.resolve():Promise.reject(new DOMException('synthetic',scenario))}})}''',scenario)
  p.locator('.report-share').first.click();p.wait_for_timeout(30);status=p.locator('.report-status').inner_text();call=p.evaluate('reportShare');assert '保存完了' not in status and '保存しました' not in status
  if scenario=='unsupported':assert call is None
  else:assert call['active'] and call['type']=='image/png'
  assert not p.locator('.report-share').first.is_disabled();share_results.append({'scenario':scenario,'call':call,'status':status})
 done('6 share outcomes: transient activation, no false Photos success, retry remains possible')
 # Future period rejected; direct historical selection, mode switching and current period reset.
 picker=p.locator('.report-period-picker');picker.fill('2027-01-01');picker.dispatch_event('change');assert p.evaluate('__reportTest.model.range.start')=='2026-11-30'
 picker.fill('2020-02-29');picker.dispatch_event('change');ready(p);assert p.evaluate('__reportTest.model.range.start')=='2020-02-24';assert p.evaluate('__reportTest.model.total')==0
 p.locator('.report-modes button').nth(1).click();ready(p);assert p.evaluate('__reportTest.model.range.start')=='2020-02-01'
 p.locator('.report-close').click();open_report(p);assert p.evaluate('__reportTest.model.range.start')=='2026-11-30';assert p.evaluate('__reportTest.model.range.ongoing')
 done('future blocked, direct past/week/month selection, empty PNG, initial current period reset')
 all_errors.extend(errors);ctx.close()
 # Preferences storage failure is isolated from archive storage.
 ctx,p,errors,_=context(storage_failure=True);open_report(p);p.locator('#report-score').uncheck();ready(p);expect(p.locator('.report-preference-note')).to_be_visible();p.locator('.report-close').click();open_report(p);assert not p.locator('#report-score').is_checked();done('preference quota failure: session fallback and notice');all_errors.extend(errors);ctx.close()
 ctx,p,errors,_=context(preferences={'version':1,'score':'invalid','topLabels':False});open_report(p);assert p.locator('#report-score').is_checked() and p.locator('#report-labels').is_checked();done('invalid preference schema uses both-ON defaults');all_errors.extend(errors);ctx.close()
 # Simulate a stale/missing report bundle; existing app must continue to work.
 ctx,p,errors,_=context(missing=True);p.locator('#insights-screen').click();alerts=[];p.on('dialog',lambda d:(alerts.append(d.message),d.accept()));p.locator('#weekly-report').click();assert alerts;expect(p.locator('.report-modal')).to_have_count(0);p.locator('[data-section=collection]').click();assert p.locator('#library').is_visible();done('missing report assets fail locally; existing app remains available');all_errors.extend(errors);ctx.close()
 # External failure is mocked, reused across setting changes within one modal.
 before=len(blocked);ctx,p,errors,_=context(caa=True);open_report(p);attempts=len(blocked);p.locator('#report-score').uncheck();ready(p);assert len(blocked)==attempts;done('CAA mock failure: placeholder PNG and no redundant fetch on setting change');all_errors.extend(errors);ctx.close()
 # Real adapter at formal origin: opening/generating reports adds no analytics requests.
 before=len(collector);ctx,p,errors,_=context(excluded=False);p.wait_for_timeout(100);initial=len(collector);assert initial>before;open_report(p);p.locator('#report-labels').uncheck();ready(p);assert len(collector)==initial;done('formal-origin analytics positive control: reports add zero requests');all_errors.extend(errors);ctx.close()
 # Font/CORS failures and stale generations never publish an old image.
 ctx,p,errors,_=context();p.evaluate("""()=>{const render=MLAReportsRenderer.render;let first=true;window.renderOptions=[];MLAReportsRenderer.render=async opts=>{renderOptions.push(opts.external!==false);if(first){first=false;throw new DOMException('synthetic taint','SecurityError')}return render(opts)}}""");open_report(p);assert p.evaluate('renderOptions')==[True,False];done('unexpected Canvas taint regenerates without external images');all_errors.extend(errors);ctx.close()
 ctx,p,errors,_=context();p.evaluate("""()=>{const render=MLAReportsRenderer.render;let first=true;MLAReportsRenderer.render=opts=>{if(first){first=false;return new Promise((resolve,reject)=>{window.releaseOldReport=()=>render(opts).then(resolve,reject)})}return render(opts)}}""");p.locator('#insights-screen').click();p.locator('#weekly-report').click();p.wait_for_function('() => typeof window.releaseOldReport === "function"');p.locator('.report-modes button').nth(1).click();ready(p);p.evaluate('releaseOldReport()');p.wait_for_timeout(100);assert p.evaluate('__reportTest.model.range.mode')=='monthly';p.locator('.report-close').click();expect(p.locator('.report-modal')).to_have_count(0);done('rapid period change discards aborted old generation; close remains usable');all_errors.extend(errors);ctx.close()
 ctx,p,errors,_=context(missing='css');open_report(p);p.locator('.report-export').evaluate('(e)=>e.open=true');assert p.locator('.report-preview').bounding_box()['width']<393;done('missing report CSS retains constrained image and existing modal fallback');all_errors.extend(errors);ctx.close()
 for variant in ['long','empty','unrated']:
  ctx,p,errors,_=context(variant=variant);open_report(p)
  for mode in ['weekly','monthly']:
   p.locator('.report-modes button').nth(int(mode=='monthly')).click();ready(p);export_image(p,f'{mode}-{variant}.png')
   if variant in ['empty','unrated']:assert not p.evaluate('__reportTest.model.top')
  done(variant+': integrated renderer handles both periods');all_errors.extend(errors);ctx.close()
 # Final candidate images and UI screenshots (including long names) in a large viewport.
 ctx,p,errors,seed=context(width=1280);open_report(p)
 for mode in ['weekly','monthly']:
  p.locator('.report-modes button').nth(int(mode=='monthly')).click();ready(p);export_image(p,f'{mode}-candidate.png');p.screenshot(path=str(OUT/f'{mode}-modal-desktop.png'))
 p.locator('.report-close').click();all_errors.extend(errors);ctx.close()
 ctx,p,errors,_=context();open_report(p,'monthly');p.screenshot(path=str(OUT/'monthly-modal-iphone-sized.png'));p.locator('.report-dialog').evaluate('(e)=>e.scrollTop=e.scrollHeight');p.screenshot(path=str(OUT/'monthly-modal-iphone-sized-preview.png'));all_errors.extend(errors);ctx.close()
 browser.close()
assert not all_errors,all_errors
unexpected=[u for u in blocked if u!='CAA mock 404'];assert not unexpected,unexpected
result={'engine':'Headless Chromium; synthetic profiles and intercepted HTTP; NOT iPhone/Android acceptance','cases':results,'images':images,'shareMocks':share_results,'pageErrors':all_errors,'unexpectedExternalRequests':unexpected,'CAARequestsWereMocked':True,'collectorWasMocked':True}
(OUT/'browser-results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print(json.dumps({'casesPassed':len(results),'PNGs':len(images),'pageErrors':all_errors,'unexpectedExternalRequests':unexpected},ensure_ascii=False))
