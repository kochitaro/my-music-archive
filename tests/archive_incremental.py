"""Approved boundaries, legacy Map order, identities, state and synthetic storage safety."""
import argparse,copy,hashlib,json,subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from archive_incremental_support import *
from static_distribution import SNAPSHOT

def main():
 parser=argparse.ArgumentParser();parser.add_argument("--part",choices=["all","boundaries","sort","state"],default="all");part=parser.parse_args().part
 server,url=serve();results=[]
 def passed(name,**values):results.append({'case':name,**values});(OUT/('acceptance'+('' if part=='all' else '-'+part)+'.json')).write_text(json.dumps(results,ensure_ascii=False,indent=2));print('PASS',name,values,flush=True)
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
  # Each large DOM gets a fresh context; never accumulate unbounded browser state.
  for n in ([0,1,49,50,51,95,100,149,150,151,249,250,251,500,1000,3000] if part in ["all","boundaries"] else []):
   for area in AREAS:
    data=dataset(n,areas=[area])
    for lang,mode in [('en','grid'),('en','list'),('ja','grid'),('ja','list')]:
     c,p,errors=open_page(b,url);p.evaluate('([d,a])=>incrementalProbe.memory(d,a)',[data,area]);p.locator('#ui-language').select_option(lang);p.evaluate('incrementalProbe.settings()');p.evaluate('(m)=>incrementalProbe.view(m)',mode);frames(p)
     assert len(ids(p))==min(n,50),(n,area,lang,mode,len(ids(p)))
     expect(p.locator('#archive-more-actions')).to_be_hidden() if n<=50 else expect(p.locator('#archive-more')).to_have_text('さらに表示' if lang=='ja' else 'Show more')
     expected=p.evaluate('incrementalProbe.expected()');sizes=complete(p);assert ids(p)==expected and len(set(ids(p)))==n
     assert sizes==[min(n,50)]+[min(n,v) for v in range(150,n+100,100)],(n,sizes)
     assert p.locator('#count').text_content()==f'({n})'
     assert not errors,errors;c.close()
    passed('boundary',n=n,area=area,languageModeCases=4)
  # All current sorts and grouping modes, with mixed partial/missing dates and ties.
  for area in (AREAS if part in ["all","sort"] else []):
   c,p,errors=open_page(b,url);data=dataset(251,areas=[area]);p.evaluate('([d,a])=>incrementalProbe.memory(d,a)',[data,area])
   sorts=p.locator('#sort option').evaluate_all('els=>els.map(e=>e.value)')
   cases=0
   for lang in ['en','ja']:
    p.select_option('#ui-language',lang);p.evaluate('incrementalProbe.settings()')
    for i,sort in enumerate(sorts):
     p.evaluate('(m)=>incrementalProbe.view(m)','list' if i%2 else 'grid');choose(p,'#sort',sort)
     for group in (['year','month','week','day','none'] if sort.startswith(('date-','release-')) else ['none']):
      choose(p,'#group',group);frames(p);expected=p.evaluate('incrementalProbe.expected()');complete(p);assert ids(p)==expected
      headings=p.locator('#library h3.section').all_text_contents();assert len(headings)==len(set(headings)),headings
      choose(p,'#sort',sort);frames(p);assert len(ids(p))==50;cases+=1
    # Full-record filter candidates, filtered order and reset/clear.
    before=p.locator('#tag-filter').inner_html();choose(p,'#tag-filter','Tag 1');frames(p);assert len(ids(p))==36
    assert p.locator('#tag-filter').inner_html()==before;assert ids(p)==p.evaluate('incrementalProbe.expected()')
    choose(p,'#tag-filter','');frames(p);assert len(ids(p))==50
   assert not errors,errors;c.close();passed('sort-group-filter',area=area,cases=cases)
  if part not in ["all","state"]:
   b.close();server.shutdown();return
  c,p,errors=open_page(b,url);data=dataset(600,photos=True);p.evaluate('(d)=>incrementalProbe.commit(d)',data);frames(p)
  # More must do no sorting/filter aggregation, nor recreate existing cards/button.
  p.evaluate("window.oldCards=[...document.querySelectorAll('#library [data-entry-id]')];window.oldMore=document.querySelector('#archive-more')")
  p.locator('#archive-more').scroll_into_view_if_needed();frames(p);anchor=p.locator('#library [data-entry-id]').evaluate_all('els=>{let e=els.find(e=>e.getBoundingClientRect().bottom>0);return {id:e.dataset.entryId,top:e.getBoundingClientRect().top}}')
  beforeCalls=p.evaluate('incrementalProbe.calls()');p.locator('#archive-more').click();frames(p)
  assert p.evaluate('incrementalProbe.calls()')==beforeCalls
  assert p.evaluate('oldCards.every(e=>e.isConnected)&&oldMore===document.querySelector("#archive-more")');assert len(ids(p))==150
  shift=p.locator(f'[data-entry-id="{anchor["id"]}"]').evaluate('(e)=>e.getBoundingClientRect().top')-anchor['top'];assert abs(shift)<2,shift
  p.evaluate("document.querySelector('#archive-more').click();document.querySelector('#archive-more').click();document.querySelector('#archive-more').dispatchEvent(new MouseEvent('click'))");frames(p);assert len(ids(p))==250
  # Deep detail return, mode/group/language/area/screen preserve visible capacity and anchor.
  mid=ids(p)[180];p.locator(f'[data-entry-id="{mid}"]').scroll_into_view_if_needed();frames(p)
  def position():return p.locator(f'[data-entry-id="{mid}"]').evaluate('e=>e.getBoundingClientRect().top')
  top=position();p.locator(f'[data-entry-id="{mid}"]').click();p.locator('#view-close').click();frames(p);assert len(ids(p))==250 and abs(position()-top)<2
  assert p.evaluate('(id)=>document.activeElement.dataset.entryId===id',mid)
  for mode in ['list','grid']:
   p.evaluate('(m)=>incrementalProbe.view(m)',mode);frames(p);assert len(ids(p))==250 and abs(position()-top)<2,(mode,position(),top)
  choose(p,'#group','month');frames(p);assert len(ids(p))>=250
  # Re-anchor after changed group order, then test language/area/screens.
  p.locator(f'[data-entry-id="{mid}"]').scroll_into_view_if_needed();frames(p);top=position()
  languageShifts=[]
  for lang in ['ja','en']:
   reference=p.evaluate('incrementalProbe.position()');p.select_option('#ui-language',lang);p.evaluate('incrementalProbe.settings()');frames(p);delta=p.locator('[data-entry-id=\"'+reference['id']+'\"]').evaluate('e=>e.getBoundingClientRect().top')-reference['top'];languageShifts.append(delta);assert len(ids(p))>=250 and abs(delta)<=8,(lang,len(ids(p)),delta,reference)
  reference=p.evaluate('incrementalProbe.position()');mid=reference['id'];top=reference['top'];count=len(ids(p));p.locator('[data-section=collection]').evaluate('(e)=>e.click()');frames(p);assert len(ids(p))==50;p.locator('[data-section=listening]').evaluate('(e)=>e.click()');frames(p);assert len(ids(p))==count and abs(position()-top)<2
  p.locator('#insights-screen').evaluate('(e)=>e.click()');frames(p);p.locator('#archive-screen').evaluate('(e)=>e.click()');frames(p);assert len(ids(p))==count and abs(position()-top)<2
  # Stale query even without a change event: never append the old order.
  p.evaluate("document.querySelector('#sort').value='rating-desc';document.querySelector('#archive-more').click()");frames(p);assert len(ids(p))==50 and ids(p)==p.evaluate('incrementalProbe.expected().slice(0,50)')
  p.evaluate('incrementalProbe.stale()');p.evaluate("document.querySelector('#archive-more').dispatchEvent(new MouseEvent('click'))");frames(p);assert len(ids(p))==50
  passed('identity-position-focus-reentry-stale',appendShiftPx=shift,languageShiftPx=languageShifts)
  # Persisted content is independent from all display operations and exports/Insights stay complete.
  p.evaluate('incrementalProbe.render()');frames(p);p.evaluate('incrementalProbe.settings()')
  before=p.evaluate(SNAPSHOT);j=export_bytes(p,'json');csv=export_bytes(p,'csv');rev=p.evaluate('incrementalProbe.revision()')
  summaries={}
  for area in AREAS:
   p.evaluate('(a)=>incrementalProbe.section(a)',area);complete(p);p.evaluate("incrementalProbe.view('list');incrementalProbe.view('grid')");frames(p)
   p.evaluate("incrementalProbe.screen('insights')");summaries[area]=p.locator('#'+area+'-insights').inner_html();p.evaluate("incrementalProbe.screen('archive')");frames(p)
  assert p.evaluate(SNAPSHOT)==before
  assert export_bytes(p,'json')==j and export_bytes(p,'csv')==csv
  # Setting writes are allowed, but do not advance data revision or invalidate snapshot.
  p.select_option('#ui-language','ja');p.evaluate('incrementalProbe.settings()');frames(p);assert p.evaluate('incrementalProbe.revision()')==rev
  after=p.evaluate(SNAPSHOT)
  for name,dbBefore in before['idb'].items():
   for store,values in dbBefore.items():
    if store not in ['settings','meta']:assert after['idb'][name][store]==values
  assert export_bytes(p,'json')==j and export_bytes(p,'csv')==csv
  # Reload must reset the limit and position, not the records/settings.
  p.reload();p.evaluate('MLAReady');frames(p);assert len(ids(p))==50 and p.evaluate('scrollY')==0;assert export_bytes(p,'json')==j
  passed('data-preservation',jsonSHA256=hashlib.sha256(j).hexdigest(),csvSHA256=hashlib.sha256(csv).hexdigest(),photos=sum('photo' in r for a in AREAS for r in data[a]),records=1800,fullStoresEqualForDisplayOnly=True,settingDataRevisionUnchanged=True)
  assert not errors,errors;c.close();b.close()
 server.shutdown();print('COMPLETE',len(results),flush=True)
if __name__=='__main__':main()
