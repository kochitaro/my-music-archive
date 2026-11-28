"""Every grid display field, both languages, with retained capacity and storage revision."""
from archive_incremental_support import *
from playwright.sync_api import sync_playwright,expect
import json

def main():
 server,url=serve();rows=[]
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);c,p,errors=open_page(b,url);p.evaluate('(d)=>incrementalProbe.commit(d)',dataset(151,photos=True))
  for area in AREAS:
   p.evaluate('(a)=>incrementalProbe.section(a)',area);p.locator('#archive-more').evaluate('e=>e.click()');frames(p);assert len(ids(p))==150
   for lang in ['ja','en']:
    p.select_option('#ui-language',lang);p.evaluate('incrementalProbe.settings()');frames(p);revision=p.evaluate('incrementalProbe.revision()')
    p.locator('#display-options').evaluate('e=>e.click()');fields=p.locator('#display-choices input').evaluate_all('els=>els.map(e=>e.dataset.displayField)')
    for field in fields:
     for checked in p.locator('#display-choices input:checked').evaluate_all('els=>els.map(e=>e.dataset.displayField)'):p.locator('[data-display-field="'+checked+'"]').uncheck()
     p.locator('[data-display-field="'+field+'"]').check();p.evaluate('incrementalProbe.settings()');frames(p)
     assert len(ids(p))==150;assert p.locator('#library [data-field="'+field+'"]').count()==150;assert p.evaluate('incrementalProbe.revision()')==revision
     rows.append(dict(area=area,lang=lang,field=field,capacity=150,dataRevisionUnchanged=True))
    p.locator('#display-close').click();frames(p)
   p.locator('#archive-more').evaluate('e=>e.click()');frames(p);assert len(ids(p))==151;expect(p.locator('#archive-more-actions')).to_be_hidden()
   print('PASS fields',area,flush=True)
  assert not errors,errors;c.close();b.close()
 server.shutdown();(OUT/'display-fields.json').write_text(json.dumps(rows,indent=2));print('COMPLETE',len(rows),flush=True)
if __name__=='__main__':main()
