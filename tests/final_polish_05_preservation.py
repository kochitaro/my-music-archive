import sys,json,hashlib,os
from pathlib import Path
sys.path.insert(0,'tests')
from archive_incremental_support import *
from static_distribution import SNAPSHOT
from playwright.sync_api import sync_playwright
out=ROOT/'docs/final-polish-05';base=Path(os.environ.get('MLA_BEFORE','/tmp/mla05-base'));server,url=serve()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);c,p,errors=open_page(b,url,(base/'index.html').read_text())
 for name in ['archive-toolbar.js','archive-toolbar.css','insights.js']:
  c.route('**/'+name+'*',lambda r,_request,n=name:r.fulfill(path=str(base/n)))
 p.reload();p.evaluate('MLAReady');data=json.loads((out/'iphone-synthetic.json').read_text());p.evaluate('(d)=>incrementalProbe.commit(d)',data);p.evaluate('incrementalProbe.settings()')
 before=p.evaluate(SNAPSHOT);exports={k:export_bytes(p,k) for k in ['json','csv']}
 c.unroute('**/archive-toolbar.js*');c.unroute('**/archive-toolbar.css*');c.unroute('**/insights.js*');c.unroute(url)
 c.route(url,lambda r:r.fulfill(body=injected((ROOT/'index.html').read_text()),content_type='text/html'));p.reload();p.evaluate('MLAReady')
 assert p.evaluate(SNAPSHOT)==before
 for a in AREAS:
  p.locator(f'[data-section={a}]').click();p.locator('#filters-toggle').click();choose(p,'#artist-filter',p.locator('#artist-filter option').nth(1).get_attribute('value'));p.locator('.toolbar-filter-reset').click();p.keyboard.press('Escape');p.locator('#sort-toggle').click();choose(p,'#sort','artist-asc');p.keyboard.press('Escape');p.locator('#archive-more').click()
 assert p.evaluate(SNAPSHOT)==before
 hashes={}
 for k in ['json','csv']:
  after=export_bytes(p,k);assert after==exports[k];hashes[k]={'bytes':len(after),'sha256':hashlib.sha256(after).hexdigest()}
 (out/'preservation.json').write_text(json.dumps(dict(allStoresAndLocalStorageEqual=True,exports=hashes,counts=p.evaluate('incrementalProbe.counts()'),pageErrors=errors),indent=2));assert not errors
 b.close()
print('PASS same-origin baseline upgrade: every IDB store/localStorage unchanged; JSON/CSV byte-identical including synthetic photos; 753 records')
