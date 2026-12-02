"""Targeted note/mock and legal contact checks. No request is continued to a network."""
from pathlib import Path
import argparse,base64,json,mimetypes,urllib.parse
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser();parser.add_argument('--output',required=True,type=Path);parser.add_argument('--off-adapter',required=True,type=Path);args=parser.parse_args();OUT=args.output;OUT.mkdir(parents=True,exist_ok=False)
BASE='https://mylisteningarchive.com';GATEWAY='https://gateway.umami.is/api/send';MARKER='MLA07_NOTE_PRIVATE_CANARY'
production=(ROOT/'analytics.js').read_text();assert production.count('const ENABLED = true;')==1;active=production;off_adapter=args.off_adapter.read_text();assert off_adapter.count('const ENABLED = false;')==1
monitor=(ROOT.parent/'verification/idb-monitor.js').read_text();photo=(ROOT.parent/'verification/short-valid.txt').read_text()
note='?utm_source=note&utm_medium=social&utm_campaign=launch';canonical='/'+note
private='&q='+MARKER+'&photo='+urllib.parse.quote(photo,safe='')+'&blob=blob:'+MARKER+'&utm_term='+MARKER+'#'+MARKER
cases=[
 ('note-origin',BASE,'https://note.com/',note+private,'https://note.com/',canonical,True),
 ('note-article',BASE,'https://note.com/'+MARKER+'?title='+MARKER+'#'+MARKER,note+private,'https://note.com/',canonical,True),
 ('note-subdomain',BASE,'https://sub.note.com/'+MARKER,note,'',canonical,True),
 ('note-www-not-approved',BASE,'https://www.note.com/'+MARKER,note,'',canonical,True),
 ('note-spoof',BASE,'https://note.com.evil.test/'+MARKER,note,'',canonical,True),
 ('note-http',BASE,'http://note.com/'+MARKER,note,'',canonical,True),
 ('note-port',BASE,'https://note.com:8443/'+MARKER,note,'',canonical,True),
 ('duplicate-source',BASE,'https://note.com/'+MARKER,'?utm_source=note&%75tm_source='+MARKER+'&utm_medium=social&utm_campaign=launch','https://note.com/','/?utm_medium=social&utm_campaign=launch',True),
 ('unknown-source',BASE,'https://note.com/'+MARKER,'?utm_source=note-PRIVATE&utm_medium=social&utm_campaign=launch','https://note.com/','/?utm_medium=social&utm_campaign=launch',True),
 ('oversize-query',BASE,'https://note.com/'+MARKER,'?q='+MARKER*100+'&utm_source=note&utm_medium=social&utm_campaign=launch','https://note.com/','/',True),
 ('encoded-note',BASE,'https://note.com/'+MARKER,'?utm_source=%6e%6f%74%65&utm_medium=social&utm_campaign=launch','https://note.com/',canonical,True),
 ('existing-x',BASE,'https://t.co/'+MARKER,'?utm_source=x&utm_medium=social&utm_campaign=launch','https://t.co/','/?utm_source=x&utm_medium=social&utm_campaign=launch',True),
 ('existing-newsletter',BASE,'https://www.google.com/search?q='+MARKER,'?utm_source=newsletter&utm_medium=email&utm_campaign=launch','https://www.google.com/','/?utm_source=newsletter&utm_medium=email&utm_campaign=launch',True),
 ('release-off',BASE,'https://note.com/'+MARKER,note,'','',False),
 ('preview-off','https://deploy-preview.my-listening-archive.pages.dev','https://note.com/'+MARKER,note,'','',False),
 ('preview-even-if-active','https://1234abcd.my-listening-archive.pages.dev','https://note.com/'+MARKER,note,'','',True),
 ('github-pages','https://kochitaro.github.io','https://note.com/'+MARKER,note,'','',True),
]
results=[];layout=[]
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 for name,origin,referrer,query,expected_referrer,expected_url,enabled in cases:
  ctx=browser.new_context();calls=[];idb=[];all_requests=[];unexpected=[];errors=[]
  ctx.expose_binding('__recordIdb',lambda source,row:idb.append(row));ctx.add_init_script(monitor)
  html='<html><head><title>'+MARKER+'</title></head><body><input value="'+MARKER+'"><img src="'+photo+'"><script defer src="analytics.js"></script></body></html>'
  def route(r):
   if r.request.url==GATEWAY:
    calls.append({'url':r.request.url,'method':r.request.method,'headers':r.request.all_headers(),'body':r.request.post_data});r.fulfill(status=200,headers={'Access-Control-Allow-Origin':'*'},body='{}')
   elif r.request.url.startswith(origin+'/'):
    path=urllib.parse.urlsplit(r.request.url).path
    if path=='/analytics.js':r.fulfill(body=active if enabled else off_adapter,content_type='application/javascript')
    else:r.fulfill(body=html,content_type='text/html')
   else:unexpected.append(r.request.url);r.abort()
  ctx.route('**/*',route);p=ctx.new_page();p.on('pageerror',lambda e:errors.append(str(e)));p.on('request',lambda r:all_requests.append({'url':r.url,'method':r.method,'headers':r.all_headers(),'body':r.post_data}))
  p.goto(origin+'/'+query,referer=referrer);p.wait_for_timeout(150)
  observed=p.evaluate('document.referrer');p.add_script_tag(url=origin+'/analytics.js?duplicate');p.wait_for_timeout(100)
  expected_count=1 if enabled and origin==BASE else 0;assert len(calls)==expected_count,(name,calls)
  for row in calls:
   text=json.dumps(row);assert MARKER not in text and 'PRIVATE' not in text and 'data:image' not in text and 'blob:' not in text
   assert urllib.parse.quote(photo,safe='') not in text and base64.b64encode(MARKER.encode()).decode() not in text
   h=row['headers'];assert not any(k in h for k in ['referer','cookie','authorization','x-api-key'])
   assert row['url']==GATEWAY and row['method']=='POST';payload=json.loads(row['body'])['payload']
   assert set(payload)=={'website','hostname','url','title','referrer','language','screen'}
   assert payload['referrer']==expected_referrer and payload['url']==expected_url,(name,payload,observed)
  assert not idb and not unexpected and not errors,(name,idb,unexpected,errors)
  result={'case':name,'status':'pass','adapterSelected':'on-candidate' if enabled else 'off-recovery','testOrigin':origin,'navigationReferrer':referrer,'observedDocumentReferrer':observed,'mockRequests':len(calls),'idbCalls':len(idb),'analyticsRequests':calls,'allRequests':all_requests}
  (OUT/(name+'.json')).write_text(json.dumps(result,ensure_ascii=False,indent=2));results.append(result);ctx.close();print('PASS',name,flush=True)
 # Inspect the updated policy and unchanged contacts, with all HTTP fulfilled locally.
 for width in [320,390,1280]:
  ctx=browser.new_context(viewport={'width':width,'height':900});outside=[]
  def legal_route(r):
   if not r.request.url.startswith(BASE+'/'):outside.append(r.request.url);r.abort();return
   path=urllib.parse.urlsplit(r.request.url).path;file=(ROOT/path.lstrip('/')).resolve()
   if file.parent==ROOT and file.is_file():r.fulfill(body=file.read_bytes(),content_type=mimetypes.guess_type(file.name)[0] or 'application/octet-stream')
   else:r.fulfill(status=404,body='not found')
  ctx.route('**/*',legal_route);p=ctx.new_page()
  for lang in ['ja','en']:
   p.goto(BASE+'/privacy.html?lang='+lang+'#'+lang)
   p.screenshot(path=str(OUT/f'policy-top-{width}-{lang}.png'));contact=p.locator('section[aria-labelledby='+lang+'-14]');contact.scroll_into_view_if_needed()
   email=contact.locator('a[href^="mailto:"]');x=contact.locator('a[href="https://x.com/MLArchive_"]')
   a=email.bounding_box();b=x.bounding_box();gap=b['y']-a['y']-a['height']
   assert gap>=4 and b['y']>a['y'] and p.evaluate('document.documentElement.scrollWidth<=innerWidth'),(lang,width,a,b)
   assert email.inner_text()=='mylisteningarchive@gmail.com' and x.inner_text()=='@MLArchive_'
   contact.screenshot(path=str(OUT/f'contact-{width}-{lang}.png'))
   layout.append({'lang':lang,'width':width,'emailBox':a,'xBox':b,'verticalGapPx':gap,'horizontalOverflow':False,'status':'pass'})
  assert not outside;ctx.close()
 browser.close()
(OUT/'summary.json').write_text(json.dumps({'cases':len(results),'passed':len(results),'mockRequests':sum(r['mockRequests'] for r in results),'realRequests':0,'idbCalls':0,'contactLayouts':layout,'savedCandidateGateOn': 'const ENABLED = true;' in production,'recoveryGateOff': 'const ENABLED = false;' in off_adapter},ensure_ascii=False,indent=2))
