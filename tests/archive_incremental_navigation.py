"""Real toolbar, keyboard, native touch and bilingual screenshots on synthetic data."""
import argparse,json,subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from PIL import Image
from archive_incremental_support import *

def main():
 parser=argparse.ArgumentParser();parser.add_argument("--width",type=int,nargs="+",default=[320,393,1280]);args=parser.parse_args()
 server,url=serve();results=[]
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
  for width in args.width:
   for lang in ['ja','en']:
    c,p,errors=open_page(b,url,width=width);data=dataset(251,photos=True);p.evaluate('(d)=>incrementalProbe.commit(d)',data);p.select_option('#ui-language',lang);p.evaluate('incrementalProbe.settings()');frames(p)
    p.locator('#archive-more').evaluate("e=>e.scrollIntoView({block:'center'})");frames(p);button=p.locator('#archive-more');bar=p.locator('#archive-toolbar');r=button.bounding_box();assert r['height']>=44 and r['y']+r['height']<bar.bounding_box()['y']
    button.focus();button.press('Enter');frames(p);assert len(ids(p))==150;assert p.evaluate("document.activeElement.dataset.entryId===document.querySelectorAll('#library [data-entry-id]')[50].dataset.entryId")
    assert p.locator('#archive-announcement').text_content()==('100件を追加しました。' if lang=='ja' else 'Added 100 records.')
    # Native CDP gestures enter the same setSection path as the visible tabs.
    if width==393:
     session=c.new_cdp_session(p)
     def swipe(left):
      box=p.locator('#library [data-entry-id]').evaluate_all("(els,left)=>{const list=els.map(e=>e.getBoundingClientRect()).filter(r=>r.top>80&&r.bottom<innerHeight-160&&(left?r.left>100:r.left<100));return list.length?{x:list[0].x+list[0].width/2,y:list[0].y+list[0].height/2}:null}",left);assert box
      for i,dx in enumerate([0,-45 if left else 45,-120 if left else 120]):
       session.send('Input.dispatchTouchEvent',{'type':'touchStart' if i==0 else 'touchMove','touchPoints':[{'x':box['x']+dx,'y':box['y']}]});p.wait_for_timeout(40)
      session.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});frames(p)
     swipe(True);assert p.locator('#sections .active').get_attribute('data-section')=='collection';assert len(ids(p))==50;p.wait_for_timeout(720);swipe(False);assert p.locator('#sections .active').get_attribute('data-section')=='listening';assert len(ids(p))==150;p.wait_for_timeout(720)
    # Toolbar toggle uses the same range and keeps a visible card on screen.
    p.locator('#archive-view-toggle').click();frames(p);assert len(ids(p))==150 and p.locator('#library .listrow').count()==150,(width,lang,len(ids(p)),p.locator('#library .listrow').count(),p.locator('#archive-view-toggle').text_content(),p.evaluate('incrementalProbe.state()'))
    p.locator('#archive-view-toggle').click();frames(p)
    p.add_style_tag(content=':root{font-size:30px}');p.evaluate('document.fonts.ready');p.locator('#archive-more').evaluate("e=>e.scrollIntoView({block:'center'})");frames(p);assert p.evaluate('document.documentElement.scrollWidth<=innerWidth');scaled=p.locator('#archive-more').bounding_box();assert scaled['height']>=44 and scaled['y']+scaled['height']<bar.bounding_box()['y'];p.add_style_tag(content=':root{font-size:15px}');frames(p)
    complete(p);assert len(ids(p))==251;expect(p.locator('#archive-more-actions')).to_be_hidden();assert p.locator('#archive-announcement').text_content()==('1件を追加しました。' if lang=='ja' else 'Added 1 record.');assert p.evaluate("document.activeElement.matches('#library [data-entry-id]')")
    p.evaluate('window.scrollTo(0,700)');p.wait_for_timeout(260);p.evaluate('window.scrollBy(0,3)');expect(p.locator('#back-to-top')).to_be_visible();p.locator('#back-to-top').click();p.wait_for_timeout(800);assert p.evaluate('scrollY')==0
    assert not errors,errors;results.append(dict(width=width,lang=lang,keyboard=True,finalFocus=True,moreClearOfToolbar=True,touch=width==393,textScale200=True));(OUT/'navigation.json').write_text(json.dumps(results,indent=2));c.close();print('PASS navigation',width,lang,flush=True)
  # Main/current, identical synthetic records and camera anchor; real local font.
  old=subprocess.check_output(['git','show',BASE+':index.html'],cwd=ROOT,text=True)
  for lang in ['ja','en']:
   pages=[];contexts=[]
   for kind,source in [('before',old),('after',(ROOT/'index.html').read_text())]:
    c,p,errors=open_page(b,url,source=source);contexts.append(c);pages.append(p);data=dataset(151,photos=True);p.evaluate('(d)=>incrementalProbe.commit(d)',data);p.select_option('#ui-language',lang);p.evaluate('incrementalProbe.settings()');frames(p)
    p.screenshot(path=str(OUT/f'{kind}-top-{lang}.png'))
   after=pages[1];after.locator('#archive-more').evaluate("e=>e.scrollIntoView({block:'center'})");frames(after)
   anchor=after.locator('#library [data-entry-id]').evaluate_all('els=>{const e=els.find(e=>e.getBoundingClientRect().top>=0);return {title:e.querySelector(".title").textContent,top:e.getBoundingClientRect().top}}')
   before=pages[0];before.get_by_text(anchor['title'],exact=True).locator('xpath=../..').evaluate('(e,top)=>window.scrollTo(0,e.getBoundingClientRect().top+scrollY-top)',anchor['top']);frames(before)
   for kind,p in zip(['before','after'],pages):p.screenshot(path=str(OUT/f'{kind}-more-{lang}.png'))
   images=[Image.open(OUT/f'{k}-more-{lang}.png') for k in ['before','after']];combined=Image.new('RGB',(786,852));combined.paste(images[0],(0,0));combined.paste(images[1],(393,0));combined.save(OUT/f'comparison-{lang}.png')
   for c in contexts:c.close()
  b.close()
 server.shutdown();print('COMPLETE',len(results),flush=True)
if __name__=='__main__':main()
