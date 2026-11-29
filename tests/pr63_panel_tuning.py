"""PR63 CSS-only tuning against the approved 934ead3 panels. Synthetic Chromium checks."""
import json,os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from archive_incremental_support import ROOT,serve,open_page,dataset,choose,frames,ids
OUT=ROOT/'docs/pr63-panel-tuning';OUT.mkdir(exist_ok=True)
BASE=Path(os.environ.get('MLA_BEFORE','/tmp/mla63-before'))
def boxes(p):
 return p.evaluate('''()=>{const rect=e=>{const r=e.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height}};const h=document.querySelector('#archive-toolbar-handle'),c=document.querySelector('.toolbar-panel-close'),rows=[...document.querySelectorAll('.toolbar-setting')].filter(e=>e.getBoundingClientRect().height);const handle=rect(h),close=rect(c);return {handle,handleHit:{x:handle.x,y:handle.y-24,w:handle.w,h:44},close,rows:rows.map(e=>({rect:rect(e),font:getComputedStyle(e).fontSize,name:getComputedStyle(e.firstChild).color,value:getComputedStyle(e.children[1]).color,divider:getComputedStyle(e).borderBottom,first:rect(e.firstChild),last:rect(e.children[1])})),gap:rows[0].getBoundingClientRect().top-h.getBoundingClientRect().top}}''')
def overlap(a,b):return min(a['x']+a['w'],b['x']+b['w'])>max(a['x'],b['x']) and min(a['y']+a['h'],b['y']+b['h'])>max(a['y'],b['y'])
def main():
 server,url=serve();results=[];data=dataset(61)
 long='合成の長いアーティスト名 / Very long artist name '+('Long name '*20)
 for a in ['listening','collection','live']:
  for r in data[a]:
   if a=='live':r['artists']=[long]
   else:r['artist']=long
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
  for width in [320,393,430]:
   for lang in ['ja','en']:
    for scale in [1,2]:
     phases={}
     for phase in ['before','after']:
      c,p,errors=open_page(b,url,width=width)
      if phase=='before':c.route('**/archive-toolbar.css*',lambda r:r.fulfill(path=str(BASE/'archive-toolbar.css')));p.reload();p.evaluate('MLAReady')
      p.evaluate('(d)=>incrementalProbe.memory(d)',data);p.locator('#ui-language').select_option(lang)
      if scale==2:p.add_style_tag(content='#archive-toolbar-panels .toolbar-setting,#archive-toolbar-panels select.field{font-size:32px}.toolbar-filter-reset{font-size:28px}')
      phaseResults={}
      for area in ['listening','collection','live']:
       p.locator(f'[data-section={area}]').click()
       for panel in ['filter','sort']:
        toggle='#filters-toggle' if panel=='filter' else '#sort-toggle';p.locator(toggle).click();p.locator('#archive-toolbar-panels').evaluate('e=>e.scrollTop=0');p.locator(toggle).focus();frames(p)
        geo=boxes(p);phaseResults[(area,panel)]=geo
        assert geo['close']['w']>=44 and geo['close']['h']>=44
        assert not overlap(geo['handleHit'],geo['close'])
        for r in geo['rows']:
         assert not overlap(geo['close'],r['rect']) and not overlap(geo['handleHit'],r['rect'])
        assert p.evaluate('document.elementFromPoint(innerWidth/2,document.querySelector("#archive-toolbar-handle").getBoundingClientRect().y+10).closest("button").id')=='archive-toolbar-handle'
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
        sel=p.locator('.toolbar-setting:visible select').first
        if width==393 and scale==1:p.screenshot(path=str(OUT/f'{phase}-{lang}-{area}-{panel}-normal.png'))
        sel.focus();frames(p)
        if phase=='after':
         ring=sel.evaluate('e=>{const r=e.parentElement,s=getComputedStyle(r,"::before"),a=r.getBoundingClientRect(),n=r.firstChild.getBoundingClientRect(),v=r.children[1].getBoundingClientRect();return {radius:s.borderRadius,border:s.borderLeftWidth,color:s.borderLeftColor,left:n.left-(a.left-8+2),right:(a.right+8-2)-v.right,top:n.top-(a.top+2+2),bottom:(a.bottom-2-2)-n.bottom,outline:getComputedStyle(r).outlineStyle}}')
         assert ring['radius']=='9px' and ring['border']=='2px' and ring['color']=='rgb(159, 207, 220)' and ring['outline']=='none',ring
         assert min(ring[k] for k in ['left','right','top','bottom'])>=5,ring
         # Arrow has an independent 8+2px clearance from the frame's inner right edge.
         assert sel.evaluate('e=>Number.parseFloat(getComputedStyle(e.parentElement,"::after").right)')==2
        if width==393 and scale==1:p.screenshot(path=str(OUT/f'{phase}-{lang}-{area}-{panel}-focus.png'))
        # The original native select opens on a row click and accepts keyboard selection.
        sel.click();p.keyboard.press('Escape');sel.focus();p.keyboard.press('ArrowDown');p.keyboard.press('Enter');frames(p)
        if panel=='filter':
         choose(p,'#artist-filter',long.strip());assert len(ids(p))==50
         if width==393 and scale==1:p.screenshot(path=str(OUT/f'{phase}-{lang}-{area}-long.png'))
         p.locator('.toolbar-filter-reset').click();assert p.locator('#artist-filter').input_value()==''
        p.locator('.toolbar-panel-close').click();expect(p.locator('#archive-toolbar-panels')).to_be_hidden()
       # Tab navigation retains a visible ring and Escape returns focus to the opener.
       p.locator('#sort-toggle').click();p.locator('.toolbar-panel-close').focus();p.keyboard.press('Tab');expect(p.locator('#sort')).to_be_focused();p.keyboard.press('Escape');expect(p.locator('#sort-toggle')).to_be_focused()
      # Handle remains interactive even though the panels now share its header band.
      p.locator('#filters-toggle').click();p.locator('#archive-toolbar-handle').click();expect(p.locator('#archive-toolbar')).to_have_class('is-collapsed');p.locator('#archive-toolbar-handle').click();expect(p.locator('#archive-toolbar')).not_to_have_class('is-collapsed')
      assert not errors,errors;phases[phase]=phaseResults;c.close()
     for key,after in phases['after'].items():
      before=phases['before'][key];assert before['gap']-after['gap']==20,(key,before['gap'],after['gap'])
      assert len(before['rows'])==len(after['rows'])
      for old,new in zip(before['rows'],after['rows']):
       assert old['rect']['h']==new['rect']['h']
       for k in ['font','name','value','divider']:assert old[k]==new[k]
      results.append(dict(width=width,language=lang,textScale=scale,area=key[0],panel=key[1],beforeGap=before['gap'],afterGap=after['gap'],reduction=20,rowHeights=[r['rect']['h'] for r in after['rows']],noHitOverlap=True))
     print('PASS',width,lang,scale,'3 areas, 2 panels, native/keyboard/handle/close, -20px and unchanged rows',flush=True)
  b.close()
 (OUT/'acceptance.json').write_text(json.dumps(results,ensure_ascii=False,indent=2));server.shutdown()
 print('COMPLETE',len(results),'before/after cases')
if __name__=='__main__':main()
