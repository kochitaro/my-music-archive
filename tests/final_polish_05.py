"""Synthetic panel/decade acceptance; screenshots compare the pinned main checkout."""
import json, os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from archive_incremental_support import *
OUT=ROOT/'docs/final-polish-05';OUT.mkdir(exist_ok=True)
BASE=Path(os.environ.get('MLA_BEFORE','/tmp/mla05-base'))
def main():
 data=dataset(251,photos=True)
 long='非常に長いアーティスト・レーベル名称 / A very long synthetic artist and label name '*3
 long=long.strip()
 for area in AREAS:
  for i,r in enumerate(data[area]):
   if area!='live':r.update(artist=long if i%2 else 'Artist A',label=long if i%2 else 'Label A',release=str(1900+(i%13)*10))
   else:r['artists']=[long if i%2 else 'Artist A']
 (OUT/'iphone-synthetic.json').write_text(json.dumps(data,ensure_ascii=False,indent=2))
 server,url=serve();before,burl=serve(BASE);results=[]
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
  for width in [320,375,393,430]:
   for lang in ['ja','en']:
    for zoom in [1,2]:
     c,p,errors=open_page(b,url);p.evaluate('(d)=>incrementalProbe.commit(d)',data);p.locator('#ui-language').select_option(lang)
     p.set_viewport_size(dict(width=width,height=852))
     if zoom==2:p.add_style_tag(content='#archive-toolbar-panels .toolbar-setting,#archive-toolbar-panels select.field{font-size:32px}.toolbar-filter-reset{font-size:28px}')
     raw=p.evaluate('JSON.stringify(incrementalProbe.data())')
     for area in AREAS:
      p.locator(f'[data-section={area}]').click();p.locator('#filters-toggle').click()
      expected=['artist','tag','year','venue'] if area=='live' else ['artist','genre','label','tag','year','release-year']+(['store'] if area=='collection' else [])
      assert p.locator('.toolbar-setting:visible select').evaluate_all('es=>es.map(e=>e.id)')==[i+'-filter' for i in expected],(area,p.locator('.toolbar-setting:visible select').evaluate_all('es=>es.map(e=>e.id)'))
      assert p.locator('#artist-filter option').first.text_content()==('すべて' if lang=='ja' else 'All')
      choose(p,'#artist-filter',long);assert p.locator('.toolbar-setting:visible').first.locator('.toolbar-setting-value').text_content()==long
      assert len(p.evaluate('incrementalProbe.expected()'))==125
      assert len(ids(p))==50
      p.locator('.toolbar-filter-reset').click();assert p.locator('#artist-filter').input_value()=='';assert len(p.evaluate('incrementalProbe.expected()'))==251
      close=p.locator('.toolbar-panel-close');box=close.bounding_box();assert box['width']>=44 and box['height']>=44
      assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
      if width==393 and zoom==1:p.screenshot(path=str(OUT/f'after-{lang}-{area}-filter.png'))
      close.click();expect(p.locator('#archive-toolbar-panels')).to_be_hidden();p.locator('#sort-toggle').click()
      assert p.locator('#sort option').evaluate_all('es=>es.map(e=>e.value)')==['release-desc','release-asc','date-desc','date-asc','rating-desc','rating-asc','artist-asc']
      choose(p,'#sort','date-asc');choose(p,'#group','month')
      if width==393 and zoom==1:p.screenshot(path=str(OUT/f'after-{lang}-{area}-sort.png'))
      p.keyboard.press('Escape');expect(p.locator('#sort-toggle')).to_be_focused()
      p.locator('#archive-more').click();assert len(ids(p))==150
      p.locator('#sort-toggle').click();choose(p,'#sort','date-desc');assert len(ids(p))==50;p.keyboard.press('Escape')
     assert p.evaluate('JSON.stringify(incrementalProbe.data())')==raw
     assert not errors,errors
     results.append(dict(width=width,lang=lang,textScale=zoom,sections=3));c.close()
  (OUT/'panel-acceptance.json').write_text(json.dumps(results,indent=2))
  print('PASS panels 16 combinations x3 areas',flush=True)
  # Before screenshots, with the identical synthetic data and actual baseline assets.
  for lang in ['ja','en']:
   c,p,errors=open_page(b,burl,(BASE/'index.html').read_text());p.evaluate('(d)=>incrementalProbe.commit(d)',data);p.locator('#ui-language').select_option(lang)
   for area in AREAS:
    p.locator(f'[data-section={area}]').click()
    for panel in ['filter','sort']:
     p.locator('#filters-toggle' if panel=='filter' else '#sort-toggle').click();p.screenshot(path=str(OUT/f'before-{lang}-{area}-{panel}.png'));p.keyboard.press('Escape')
   c.close()
  # Legacy session values: all six area/value combinations, without changing the group/filter.
  source=(ROOT/'index.html').read_text().replace("setSection('listening');showStorageState();", "window.fallbackProbe=(area,value)=>{tabFilters[area].sort=value;tabFilters[area].group='month';section=area;restoreTabFilters();return [$('sort').value,$('group').value]};setSection('listening');showStorageState();")
  c,p,errors=open_page(b,url,source)
  for area in AREAS:
   for value in ['artist-desc','label-asc']:assert p.evaluate('([a,v])=>fallbackProbe(a,v)',[area,value])==['date-desc','month']
  # Direct chart fixtures keep aggregation unchanged; compare every other block with baseline.
  p.add_script_tag(content=(BASE/'insights.js').read_text().replace('root.MLAInsights=api','root.BeforeInsights=api'))
  p.add_style_tag(content='#archive-toolbar,#back-to-top{visibility:hidden!important}')
  chart=[]
  for width in [320,375,393,430]:
   p.set_viewport_size(dict(width=width,height=852))
   for lang in ['ja','en']:
    for counts in [[123],[12,23,101],[10+i*11 for i in range(17)]]:
     records=[dict(entryId=f'{d}-{i}',release=str(1850+d*10),title='Synthetic',artist='A') for d,n in enumerate(counts) for i in range(n)]
     p.evaluate('''([rs,w,ja])=>{document.querySelectorAll('.chart-test').forEach(e=>e.remove());for(const api of [MLAInsights,BeforeInsights]){const n=document.createElement('div');n.className='chart-test';n.style.width=(w-32)+'px';document.body.append(n);api.render(n,rs,'listening',ja)}}''',[records,width,lang=='ja'])
     hosts=p.locator('.chart-test');assert hosts.nth(0).inner_html()==hosts.nth(1).inner_html(),(width,lang,counts)
     for host in hosts.all():host.locator('[data-insight=release] button').nth(1).click()
     after=hosts.nth(0).locator('[data-insight=release]');old=hosts.nth(1).locator('[data-insight=release]')
     assert after.locator('rect').evaluate_all('es=>es.map(e=>e.outerHTML)')==old.locator('rect').evaluate_all('es=>es.map(e=>e.outerHTML)')
     for svg in after.locator('svg').all():
      labels=svg.locator('.insight-column-count').evaluate_all('es=>es.map(e=>{const b=e.getBBox();return {transform:e.getAttribute("transform"),x:b.x,y:b.y,width:b.width,height:b.height,anchor:e.getAttribute("text-anchor"),center:Number(e.getAttribute("x")),view:e.ownerSVGElement.viewBox.baseVal.width}})')
      for i,l in enumerate(labels):
       assert not l['transform'] and l['anchor']=='middle' and abs(l['x']+l['width']/2-l['center'])<1
       assert l['x']>=0 and l['x']+l['width']<=l['view'] and l['y']>=0,l
       if i:assert labels[i-1]['x']+labels[i-1]['width']<l['x']
     if width==393 and len(counts)==17:
      after.screenshot(path=str(OUT/f'after-{lang}-decade.png'));old.screenshot(path=str(OUT/f'before-{lang}-decade.png'))
     chart.append(dict(width=width,lang=lang,decades=len(counts)))
     for host in hosts.all():host.locator('[data-insight=release] button').nth(0).click()
  (OUT/'acceptance.json').write_text(json.dumps(dict(panels=results,charts=chart,fallbacks=6),indent=2));c.close();b.close()
 print('PASS panels 16 viewport/language/text-scale combinations x3 sections; charts 24; fallbacks 6')
if __name__=='__main__':main()
