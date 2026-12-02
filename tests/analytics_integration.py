"""Mock-only release gate, legacy coexistence and CRUD during analytics failure."""
from pathlib import Path
import argparse,json,mimetypes,urllib.parse
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser();parser.add_argument('--output',required=True,type=Path);parser.add_argument('--off-adapter',type=Path,required=True);args=parser.parse_args();OUT=args.output;OUT.mkdir(parents=True,exist_ok=False)
BASE='https://mylisteningarchive.com';GATEWAY='https://gateway.umami.is/api/send';MARKER='MLA07_PRIVATE_CANARY'
production=(ROOT/'analytics.js').read_text();assert production.count('const ENABLED = true;')==1;active=production;off_adapter=args.off_adapter.read_text();assert off_adapter.count('const ENABLED = false;')==1
seam="setSection('listening');showStorageState();";html=(ROOT/'index.html').read_text().replace(seam,"window.probe={db:()=>db,save:saveDB,busy:()=>operationBusy||saving};"+seam)
fixtures=ROOT.parent/'verification/fixtures';results=[]
def ready(p):p.evaluate('()=>MLAReady');p.wait_for_function('window.probe&&!probe.busy()')
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 for mode in ['release-with-legacy','active-with-legacy','503','abort']:
  c=b.new_context(accept_downloads=True);calls=[];legacy=[];unexpected=[];errors=[];requests=[]
  text=html
  if 'legacy' in mode:text=text.replace('</body>', '<script>void fetch("/cdn-cgi/rum",{method:"POST",body:"synthetic-legacy-control"});</script></body>')
  def route(r):
   u=r.request.url;path=urllib.parse.urlsplit(u).path
   if u==GATEWAY:
    row={'url':u,'method':r.request.method,'headers':r.request.all_headers(),'body':r.request.post_data};calls.append(row)
    r.abort() if mode=='abort' else r.fulfill(status=503 if mode=='503' else 200,headers={'Access-Control-Allow-Origin':'*'},body='{}')
   elif u.startswith(BASE+'/'):
    if path=='/':r.fulfill(body=text,content_type='text/html')
    elif path=='/analytics.js':r.fulfill(body=off_adapter if mode=='release-with-legacy' else active,content_type='application/javascript')
    elif path=='/cdn-cgi/rum':legacy.append({'url':u,'body':r.request.post_data});r.fulfill(status=204)
    else:
     file=(ROOT/path.lstrip('/')).resolve()
     if file.parent==ROOT and file.is_file():r.fulfill(body=file.read_bytes(),content_type=mimetypes.guess_type(file.name)[0] or 'application/octet-stream')
     else:r.fulfill(status=404,body='not found')
   elif u.startswith('https://musicbrainz.org/ws/2/'):
    r.fulfill(json={'count':1,'release-groups':[{'id':'synthetic-analytics-regression','title':MARKER,'primary-type':'Album','first-release-date':'2020','artist-credit':[{'name':'Synthetic'}]}]})
   elif u.startswith('https://coverartarchive.org/'):
    r.fulfill(body=(fixtures/'short-valid.png').read_bytes(),content_type='image/png')
   else:unexpected.append(u);r.abort()
  c.route('**/*',route);p=c.new_page();p.set_default_timeout(20000);p.on('dialog',lambda d:d.accept());p.on('pageerror',lambda e:errors.append(str(e)));p.on('request',lambda r:requests.append({'url':r.url,'method':r.method}))
  p.goto(BASE+'/');ready(p);p.wait_for_timeout(200)
  if 'legacy' in mode:
   assert len(legacy)==1 and len(calls)==(0 if mode=='release-with-legacy' else 1)
   result={'case':mode,'status':'pass','legacyMock':1,'umamiMock':len(calls),'interpretation':'Release gate prevents coexistence; enabling before removal causes both controls to fire.'}
  else:
   for area in ['listening','collection','live']:
    title=MARKER+' '+area;p.locator(f'[data-section={area}]').click();p.locator('#add-live-trigger' if area=='live' else '#manual-add-trigger').click();p.locator('#live-title' if area=='live' else '#manual-title').fill(title)
    if area!='live':p.locator('#manual-artist').fill(MARKER)
    p.locator('#live-photo' if area=='live' else '#album-photo').set_input_files(str(fixtures/'short-valid.png'))
    p.locator('#live-form > button' if area=='live' else '#save').click();ready(p)
    created=next(r for r in p.evaluate('probe.db()')[area] if r['title']==title);assert created['photo'].startswith('data:image/')
    p.locator('#library button[data-entry-id]').first.click();p.locator('#view-edit').click();p.locator('#memo').fill(MARKER+' edited');p.locator('#e-live-photo' if area=='live' else '#album-photo').set_input_files(str(fixtures/'marked-visible.png'));p.locator('#save').click();ready(p)
    updated=next(r for r in p.evaluate('probe.db()')[area] if r['title']==title);assert updated['memo']==MARKER+' edited' and updated['photo']!=created['photo']
    p.locator('#library button[data-entry-id]').first.click();p.locator('#view-edit').click();p.locator('#delete').click();p.locator('#delete-accept').click();ready(p);assert p.evaluate('probe.db()')[area]==[]
   original=json.loads((fixtures/'marked-visible-records.json').read_text());assert p.evaluate('d=>probe.save(d)',original)
   p.locator('[data-section=listening]').click();p.locator('[data-search-mode=title]').click();p.locator('#query').fill(MARKER);p.locator('#search-btn').click();expect(p.locator('#results .result')).to_have_count(1)
   for lang in ['ja','en']:
    p.locator('#ui-language').select_option(lang);assert p.evaluate('document.documentElement.lang')==lang
    for area in ['listening','collection','live']:
     p.locator(f'[data-section={area}]').click();p.locator('#insights-screen').click();assert p.locator('#'+area+'-insights').inner_text();p.locator('#archive-screen').click()
   with p.expect_download() as dl:p.locator('#export-json').click()
   portable=Path(dl.value.path()).read_bytes();assert json.loads(portable)==original
   p.locator('#import-json').set_input_files({'name':'synthetic.json','mimeType':'application/json','buffer':portable});ready(p);assert p.evaluate('probe.db()')==original
   p.locator('#import-json').set_input_files({'name':'broken.json','mimeType':'application/json','buffer':b'{"version":3,'});p.wait_for_timeout(250);assert p.evaluate('probe.db()')==original
   p.reload();ready(p);assert p.evaluate('probe.db()')==original;assert len(calls)==2
   for row in calls:
    assert MARKER not in json.dumps(row) and 'data:image' not in json.dumps(row) and 'blob:' not in json.dumps(row)
   result={'case':mode,'status':'pass','umamiMock':len(calls),'checked':['all-three-archive UI create/edit/delete with actual file selection and photo replacement','mock search','Insights','JA/EN','JSON round trip','broken JSON preserves data','reload persistence','no extra operation events']}
  assert not errors and not unexpected,(errors,unexpected)
  (OUT/(mode+'.json')).write_text(json.dumps({'result':result,'analyticsRequests':calls,'legacyControls':legacy,'allRequests':requests,'pageErrors':errors},ensure_ascii=False,indent=2));results.append(result);print('PASS',mode,flush=True);c.close()
 b.close()
(OUT/'summary.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
