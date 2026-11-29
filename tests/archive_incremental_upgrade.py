"""Pinned-main upgrade plus deep CRUD/fallback anchors, using disposable synthetic IDB."""
import base64,copy,json,subprocess,hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from archive_incremental_support import *
from static_distribution import SNAPSHOT

def main():
 server,url=serve();results=[]
 def passed(name,**kw):results.append(dict(case=name,**kw));(OUT/'upgrade-crud.json').write_text(json.dumps(results,indent=2));print('PASS',name,kw,flush=True)
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);old=subprocess.check_output(['git','show',BASE+':index.html'],cwd=ROOT,text=True);current=injected(old)
  c=b.new_context(viewport={'width':393,'height':852},accept_downloads=True);c.route('https://**/*',lambda r:r.abort());c.route(url,lambda r:r.fulfill(body=current,content_type='text/html'));p=c.new_page();p.on('dialog',lambda d:d.accept());p.goto(url);p.evaluate('MLAReady');data=dataset(151,photos=True);p.evaluate('(d)=>incrementalProbe.commit(d)',data);frames(p)
  p.select_option('#ui-language','ja');p.evaluate('incrementalProbe.settings()');frames(p)
  original=p.evaluate(SNAPSHOT);jsonBytes=export_bytes(p,'json');csv=export_bytes(p,'csv');insights={}
  for area in AREAS:
   p.evaluate('(a)=>incrementalProbe.section(a)',area);p.evaluate("incrementalProbe.screen('insights')");insights[area]=p.locator('#'+area+'-insights').inner_html()
  beforePhotoSHA={area+'/'+r['entryId']:hashlib.sha256(base64.b64decode(r['photo'].split(',',1)[1])).hexdigest() for area in AREAS for r in json.loads(jsonBytes)[area] if r.get('photo')}
  current=injected((ROOT/'index.html').read_text());p.reload();p.evaluate('MLAReady');frames(p)
  assert p.evaluate(SNAPSHOT)==original;assert export_bytes(p,'json')==jsonBytes;assert export_bytes(p,'csv')==csv
  for area in AREAS:
   p.evaluate('(a)=>incrementalProbe.section(a)',area);assert len(ids(p))==50;complete(p);p.evaluate("incrementalProbe.screen('insights')");assert p.locator('#'+area+'-insights').inner_html()==insights[area]
  afterPhotoSHA={area+'/'+r['entryId']:hashlib.sha256(base64.b64decode(r['photo'].split(',',1)[1])).hexdigest() for area in AREAS for r in json.loads(export_bytes(p,'json'))[area] if r.get('photo')};assert beforePhotoSHA==afterPhotoSHA;(OUT/'photos-sha256.json').write_text(json.dumps({'before':beforePhotoSHA,'after':afterPhotoSHA,'equal':True},indent=2))
  passed('main-upgrade',records=453,jsonSHA256=hashlib.sha256(jsonBytes).hexdigest(),csvSHA256=hashlib.sha256(csv).hexdigest(),allIDBStoresExact=True,allInsightsExact=True)
  c.close()
  c,p,errors=open_page(b,url);data=dataset(251,areas=['listening'],photos=True);p.evaluate('(d)=>incrementalProbe.commit(d)',data);p.evaluate("incrementalProbe.view('list')");frames(p)
  # Grow to 250 and keep a deep record visible while saving through the real form.
  for _ in range(2):p.locator('#archive-more').evaluate('e=>e.click()');frames(p)
  mid=ids(p)[180];p.locator(f'[data-entry-id="{mid}"]').scroll_into_view_if_needed();frames(p)
  def visible():return p.locator('#library [data-entry-id]').evaluate_all('els=>{let e=els.find(e=>e.getBoundingClientRect().bottom>0&&e.getBoundingClientRect().top<innerHeight);return {id:e.dataset.entryId,top:e.getBoundingClientRect().top}}')
  anchor=visible();p.locator(f'[data-entry-id="{mid}"]').click();p.locator('#view-edit').click();p.locator('#memo').fill('Edited at deep position');p.locator('#save').click();expect(p.locator('#modal')).not_to_be_visible();frames(p)
  assert len(ids(p))==250;assert abs(p.locator(f'[data-entry-id="{anchor["id"]}"]').evaluate('e=>e.getBoundingClientRect().top')-anchor['top'])<2;assert p.evaluate('(id)=>incrementalProbe.data().listening.find(r=>r.entryId===id).memo',mid)=='Edited at deep position'
  # Delete the current anchor. The next old entry occupies the previous offset.
  anchor=visible();oldIds=ids(p);nextId=oldIds[oldIds.index(anchor['id'])+1];p.locator(f'[data-entry-id="{anchor["id"]}"]').evaluate('e=>e.click()');p.locator('#view-edit').click();p.locator('#delete').click();p.locator('#delete-accept').click();expect(p.locator('#modal')).not_to_be_visible();frames(p);assert len(ids(p))==250 and anchor['id'] not in ids(p);assert abs(p.locator(f'[data-entry-id="{nextId}"]').evaluate('e=>e.getBoundingClientRect().top')-anchor['top'])<2
  passed('deep-form-edit-delete',remaining=250,positionTolerancePx=2)
  # Keep selected filter even when editing a record out of its result set.
  choose(p,'#tag-filter','Tag 1');frames(p);target=ids(p)[0];p.locator(f'[data-entry-id="{target}"]').click();p.locator('#view-edit').click();p.locator('#tags').fill('different');p.locator('#save').click();expect(p.locator('#modal')).not_to_be_visible();frames(p);assert p.locator('#tag-filter').input_value()=='Tag 1' and target not in ids(p)
  # Real manual creation while filtered: do not clear or silently alter the filter.
  p.locator('#manual-add-trigger').evaluate('e=>e.click()');expect(p.locator('#modal')).to_be_visible();p.locator('#manual-artist').fill('Synthetic added');p.locator('#manual-title').fill('Added while filtered');p.locator('#save').click();expect(p.locator('#modal')).not_to_be_visible();frames(p);assert p.locator('#tag-filter').input_value()=='Tag 1';assert p.evaluate("incrementalProbe.data().listening.some(r=>r.title==='Added while filtered')")
  passed('filtered-edit-create',filterPreserved=True)
  # An insertion can push the visible anchor just outside a 50-record prefix.
  p.evaluate('(d)=>incrementalProbe.commit(d)',dataset(151,areas=['listening']));p.reload();p.evaluate('MLAReady');p.evaluate("incrementalProbe.view('list')");frames(p);p.locator('#archive-more').scroll_into_view_if_needed();frames(p);anchor=visible();ordered=p.evaluate('incrementalProbe.expected()');insertCount=50-ordered.index(anchor['id']);updated=p.evaluate('incrementalProbe.data()');newRows=dataset(insertCount,areas=['listening'])['listening']
  for i,r in enumerate(newRows):r.update(entryId='new-anchor-'+str(i),date='2027-12-31',title='New top '+str(i))
  updated['listening']=newRows+updated['listening'];p.evaluate('(d)=>incrementalProbe.commit(d)',updated);frames(p);state=p.evaluate('incrementalProbe.state()');assert state['limit']==150,state;assert anchor['id'] in ids(p);assert abs(p.locator(f'[data-entry-id="{anchor["id"]}"]').evaluate('e=>e.getBoundingClientRect().top')-anchor['top'])<2
  passed('anchor-prefix-expansion',inserted=insertCount,limit=state['limit'],anchorIndexBefore=50-insertCount,anchorIndexAfter=50)
  assert not errors,errors;c.close();b.close()
 server.shutdown();print('COMPLETE',len(results),flush=True)
if __name__=='__main__':main()
