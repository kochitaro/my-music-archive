"""Formal adapter mock-only acceptance. All origins including the canonical HTTPS URL are intercepted; never sends a real event."""
from pathlib import Path
import argparse,base64,datetime,functools,hashlib,json,re,threading,traceback,urllib.parse,sys
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);parser.add_argument('--off-adapter',type=Path,required=True);parser.add_argument('--fixtures',type=Path,default=ROOT.parent/'verification/fixtures');args=parser.parse_args()
OUT=args.output.resolve();OUT.mkdir(parents=True,exist_ok=False);FIXTURES=args.fixtures.resolve();MARKER='MLA07_PRIVATE_CANARY'
BASE_ID='854f0900-2a66-42b4-bd2e-6aa663b014f6';ENDPOINT='https://gateway.umami.is/api/send'
def write(name,data):
 (OUT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
base='https://mylisteningarchive.com'
production=(ROOT/'analytics.js').read_text();assert production.count('const ENABLED = true;')==1;adapter=production;off_adapter=args.off_adapter.read_text();assert off_adapter.count('const ENABLED = false;')==1;html=(ROOT/'index.html').read_text()
seam="setSection('listening');showStorageState();";assert html.count(seam)==1
html=html.replace(seam,"window.probe={db:()=>db,save:saveDB,busy:()=>operationBusy,section:setSection};"+seam)
monitor=(FIXTURES.parent/'idb-monitor.js').read_text()
positive="""window.__positiveDone=false;const req=indexedDB.open('mla-archive-v1');req.onsuccess=()=>{const db=req.result;const tx=db.transaction('archive','readonly');const q=tx.objectStore('archive').get('current');q.onsuccess=()=>{db.close();window.__positiveDone=true}};"""
def decode_image(p,url):
 return p.evaluate('''async src=>{const i=new Image();i.src=src;try{await i.decode();const c=document.createElement('canvas');c.width=i.naturalWidth;c.height=i.naturalHeight;const ctx=c.getContext('2d');ctx.drawImage(i,0,0);return {decoded:true,width:i.naturalWidth,height:i.naturalHeight,pixel:[...ctx.getImageData(0,0,1,1).data]}}catch(e){return {decoded:false,error:String(e),width:i.naturalWidth,height:i.naturalHeight}}}''',url)
def forbiddens(photo,data):
 raw=photo.split(',',1)[1].strip();parts=[MARKER,'data:image','blob:',photo,raw[:32],raw[len(raw)//2:len(raw)//2+32],raw[-32:]]
 parts += [urllib.parse.quote(photo,safe=''),base64.b64encode(MARKER.encode()).decode(),''.join(chr(92)+'u%04x'%ord(c) for c in MARKER)]
 parts += [r['entryId'] for a in ['listening','collection','live'] for r in data[a]]
 return list(dict.fromkeys(x for x in parts if len(x)>=5))
def detected(record,needles):
 text=json.dumps(record,ensure_ascii=False);variants=[text,text.replace(chr(92)*2,chr(92)),urllib.parse.unquote(text)];return [hashlib.sha256(x.encode()).hexdigest() for x in needles if any(x in v for v in variants)]
def check_request(row,needles):
 assert row['url']==ENDPOINT and row['method']=='POST'
 assert not detected(row,needles)
 headers=row['headers'];assert not any(x in headers for x in ['referer','cookie','authorization','x-api-key'])
 assert headers['content-type']=='application/json';assert headers.get('user-agent')
 body=json.loads(row['body']);assert set(body)=={'type','payload'} and body['type']=='event'
 p=body['payload'];assert set(p)=={'website','hostname','url','title','referrer','language','screen'}
 assert p['website']==BASE_ID and p['hostname']=='mylisteningarchive.com' and p['title']=='My Listening Archive' and p['referrer']==''
 assert p['url']=='/?utm_source=newsletter&utm_medium=email&utm_campaign=launch'
 assert p['language'] in ['en','ja','other'];assert re.fullmatch(r'\d+x\d+',p['screen'])
results=[];images=[];engine_results=[]
try:
 with sync_playwright() as pw:
  for engine in ['chromium','webkit']:
   try:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']) if engine=='chromium' else pw.webkit.launch()
   except Exception as e:
    engine_results.append({'engine':engine,'status':'unverified','reason':str(e)});write('engines.json',engine_results);continue
   engine_results.append({'engine':engine,'status':'running','version':browser.version});write('engines.json',engine_results)
   # Independent raster/decode checks; legacy sample is diagnostic only.
   context=browser.new_context();context.route('**/*',lambda r:r.fulfill(body='<html><body><h1>Synthetic fixtures</h1></body></html>',content_type='text/html') if r.request.url.startswith(base) else r.abort());page=context.new_page();page.goto(base+'/image-diagnostics')
   for f in json.loads((FIXTURES/'manifest.json').read_text()):
    url=(FIXTURES/(f['name']+'.txt')).read_text();check=decode_image(page,url);check.update(engine=engine,name=f['name'],legacyEvidenceOnly=f['legacyEvidenceOnly']);images.append(check);write('image-browser.json',images)
    if not f['legacyEvidenceOnly']:assert check['decoded'] and check['width']>0 and check['height']>0,check
    page.evaluate('([name,src])=>{const d=document.createElement("div");d.textContent=name;const i=new Image();i.src=src;i.style.maxWidth="480px";i.style.maxHeight="100px";d.append(i);document.body.append(d)}',[f['name'],url])
   page.screenshot(path=str(OUT/(engine+'-images.png')),full_page=True);context.close()
   cases=[(f['name'],'503' if f['name']=='long' else 'ok') for f in json.loads((FIXTURES/'manifest.json').read_text()) if not f['legacyEvidenceOnly']]+[('marked-visible','abort'),('marked-visible','disabled')]
   for kind,mode in cases:
    case_id=engine+'-'+kind+'-'+mode;case_dir=OUT/case_id;case_dir.mkdir(exist_ok=False)
    data=json.loads((FIXTURES/(kind+'-records.json')).read_text());photo=data['listening'][0]['photo'];needles=forbiddens(photo,data)
    calls=[];all_requests=[];idb=[];events=[];errors=[];responses=[];blocked=[];console=[];only_analytics=False
    ctx=browser.new_context(accept_downloads=True)
    ctx.expose_binding('__recordIdb',lambda source,row:idb.append(row));ctx.add_init_script(monitor)
    def network(r):
     req=r.request
     if not (req.url==ENDPOINT or req.url.startswith(base+'/')):blocked.append(req.url);r.abort();return
     if req.url==ENDPOINT:
      row={'url':req.url,'method':req.method,'headers':req.all_headers(),'body':req.post_data,'phase':'mock-interception','mode':mode};calls.append(row)
      if mode=='abort':r.abort('failed')
      else:r.fulfill(status=503 if mode=='503' else 200,headers={'Access-Control-Allow-Origin':'*'},body='{}')
     elif req.url.startswith(base):
      path=urllib.parse.urlsplit(req.url).path
      if path=='/':r.fulfill(body='<html><body>Analytics only<script src="/analytics.js"></script></body></html>' if only_analytics else html,content_type='text/html')
      elif path=='/analytics.js':r.fulfill(body=adapter if mode!='disabled' else off_adapter,content_type='application/javascript')
      elif path=='/analytics-only.html':r.fulfill(body='<html><body>Analytics only<script src="/analytics.js"></script></body></html>',content_type='text/html')
      elif path=='/instrumentation-positive-control.js':r.fulfill(body=positive,content_type='application/javascript')
      else:
       file=(ROOT/path.lstrip('/')).resolve()
       if file.parent==ROOT and file.is_file():r.fulfill(body=file.read_bytes(),content_type=__import__('mimetypes').guess_type(file.name)[0] or 'application/octet-stream')
       else:r.fulfill(status=404,body='not found')
     else:blocked.append(req.url);r.abort()
    ctx.route('**/*',network)
    p=ctx.new_page();p.set_default_timeout(15000);p.on('dialog',lambda d:d.accept());p.on('pageerror',lambda e:errors.append(str(e)));p.on('console',lambda m:console.append({'type':m.type,'text':m.text}));p.on('request',lambda r:all_requests.append({'url':r.url,'method':r.method,'headers':r.all_headers(),'body':r.post_data}));p.on('response',lambda r:responses.append({'url':r.url,'status':r.status}));p.on('requestfailed',lambda r:events.append({'requestFailed':r.url,'reason':r.failure}))
    query='?utm_source=newsletter&utm_medium=email&utm_campaign=launch&q='+MARKER+'&utm_term='+MARKER+'#'+MARKER
    def phase(name):events.append({'operation':name});p.evaluate('name=>window.__phase=name',name)
    try:
     p.goto(base+'/'+query);p.wait_for_timeout(600);p.evaluate('()=>MLAReady');p.wait_for_function('window.probe&&!probe.busy()')
     phase('synthetic-save');assert p.evaluate('d=>probe.save(d)',data)
     phase('reload');p.reload();p.wait_for_timeout(600);p.evaluate('()=>MLAReady');p.wait_for_function('window.probe&&!probe.busy()');assert p.evaluate('probe.db()')==data
     for area in ['listening','collection','live']:
      phase(area+'-display');p.locator(f'[data-section={area}]').click();p.wait_for_function("Array.from(document.querySelectorAll('#library img')).length>0 && Array.from(document.querySelectorAll('#library img')).every(i=>i.complete&&i.naturalWidth>0)")
      p.locator('#library button[data-entry-id]').first.click()
      if area=='live':
       assert p.locator('#view-content img').evaluate('i=>i.complete&&i.naturalWidth>0')
       if kind=='marked-visible' and mode=='ok':p.screenshot(path=str(case_dir/'live-detail.png'),full_page=True)
      p.locator('#view-edit').click();p.locator('#close').click();p.locator('#insights-screen').click();p.locator('#archive-screen').click()
     phase('duplicate-script');p.add_script_tag(url=base+'/analytics.js?duplicate');p.wait_for_timeout(100)
     phase('search-input');p.locator('[data-section=listening]').click();p.locator('#query').fill(MARKER)
     phase('synthetic-lifecycle');p.evaluate("document.title='"+MARKER+"';dispatchEvent(new Event('visibilitychange'));dispatchEvent(new PageTransitionEvent('pageshow',{persisted:true}));dispatchEvent(new PageTransitionEvent('pagehide',{persisted:true}))")
     phase('export-json')
     with p.expect_download() as dl:p.locator('#export-json').click()
     portable=Path(dl.value.path()).read_bytes();(case_dir/'synthetic-export.json').write_bytes(portable);assert json.loads(portable)==data
     phase('restore-json');p.locator('#import-json').set_input_files({'name':'synthetic.json','mimeType':'application/json','buffer':portable});p.wait_for_function('!probe.busy()');assert p.evaluate('probe.db()')==data
     p.wait_for_timeout(400);assert len(calls)==(0 if mode=='disabled' else 2)
     # Same seeded origin, no app scripts. Zero IDB activity must hold without stack-name filtering.
     start=len(idb);only_analytics=True;p.goto(base+'/?isolation=1&'+query[1:]);p.wait_for_timeout(700)
     analytics_only=idb[start:];assert analytics_only==[],analytics_only
     phase('monitor-positive-control');p.add_script_tag(url=base+'/instrumentation-positive-control.js');p.wait_for_function('window.__positiveDone');p.wait_for_timeout(200)
     positive_rows=[r for r in idb[start:] if 'instrumentation-positive-control.js' in (r['stack'] or '')]
     assert any(r['api']=='IDBFactory.open' for r in positive_rows) and any(r['api']=='IDBObjectStore.get' for r in positive_rows)
     p.goto(base+'/404.html');p.wait_for_timeout(300)
     for row in calls:check_request(row,needles)
     assert len(calls)==(0 if mode=='disabled' else 3)
     attributed=[r for r in idb if 'analytics.js' in (r['stack'] or '')];assert not attributed
     assert not errors,errors;assert not blocked,blocked
     # Prove the detector catches the actual photo/record forms in a fabricated leaked request.
     controls=[]
     for needle in needles:
      leaked={'body':needle};assert detected(leaked,needles);controls.append({'needleSha256':hashlib.sha256(needle.encode()).hexdigest(),'caught':True})
     result={'case':case_id,'status':'pass','mockRequests':len(calls),'appRequests':0 if mode=='disabled' else 2,'analyticsOnlyRequests':0 if mode=='disabled' else 1,'analyticsOnlyIdbCalls':len(analytics_only),'totalMonitoredIdbCalls':len(idb),'analyticsAttributedIdbCalls':len(attributed),'monitorPositiveControlCalls':len(positive_rows),'detectorPositiveControls':len(controls),'forbiddenHits':0,'pageErrors':errors,'externalAttempted':blocked,'imageDisplay':'all three archive tabs and live detail passed','mode':mode}
     (case_dir/'detector-positive-controls.json').write_text(json.dumps(controls,indent=2))
    except Exception as e:
     result={'case':case_id,'status':'fail','error':str(e),'traceback':traceback.format_exc()}
    finally:
     for n,d in [('analytics-requests.json',calls),('all-requests.json',all_requests),('responses.json',responses),('idb-trace.json',idb),('operations.json',events),('console.json',console),('result.json',result)]:
      (case_dir/n).write_text(json.dumps(d,ensure_ascii=False,indent=2))
     results.append(result);write('results.json',results);ctx.close();print(result['status'],case_id,flush=True)
    if result['status']!='pass':raise RuntimeError(result)
   engine_results[-1]['status']='tested';write('engines.json',engine_results);browser.close()
finally:
 pass # all HTTP is intercepted; no server or external connection exists
 write('summary.json',{'classification':'ON candidate mock acceptance plus actual OFF recovery control; separate from prior real Cloud evidence','commit':__import__('subprocess').check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip() if (ROOT/'.git').is_dir() else None,'adapterSHA256':hashlib.sha256(production.encode()).hexdigest(),'offAdapterSHA256':hashlib.sha256(off_adapter.encode()).hexdigest(),'passed':sum(r['status']=='pass' for r in results),'failed':sum(r['status']=='fail' for r in results),'mockRequests':sum(r.get('mockRequests',0) for r in results),'analyticsAttributedIdbCalls':sum(r.get('analyticsAttributedIdbCalls',0) for r in results),'gatewayRequests':0,'engines':engine_results,'WA03':'FAIL remains; formal implementation tested with mocks only, no new Cloud or iPhone validation'})
