import sys,json
sys.path.insert(0,'tests')
from final_polish_05 import *
server,url=serve()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);c,p,errors=open_page(b,url);data=json.loads((OUT/'iphone-synthetic.json').read_text());p.evaluate('(d)=>incrementalProbe.commit(d)',data)
 results=[]
 for lang in ['ja','en']:
  p.locator('#ui-language').select_option(lang)
  for area in AREAS:
   p.locator(f'[data-section={area}]').click();p.locator('#filters-toggle').click()
   sel=p.locator('#artist-filter');sel.click();p.keyboard.press('Escape');sel.focus();p.keyboard.press('ArrowDown');p.keyboard.press('Enter');assert sel.input_value()
   geo=sel.evaluate('e=>{const a=e.getBoundingClientRect(),b=e.parentElement.getBoundingClientRect();return [a.x-b.x,a.y-b.y,a.width-b.width,a.height-b.height]}');assert all(abs(v)<=1 for v in geo),geo
   long=sel.locator('option').evaluate_all("es=>es.find(e=>e.value.length>100).value");choose(p,'#artist-filter',long);p.screenshot(path=str(OUT/f'long-{lang}-{area}.png'))
   p.locator('.toolbar-filter-reset').click();p.keyboard.press('Escape');results.append([lang,area,geo])
 assert not errors; (OUT/'native-select.json').write_text(json.dumps(results,indent=2));b.close()
print('PASS native select click/Escape, keyboard ArrowDown/Enter, full-row bounds, long-value screenshots: 6 cases')
