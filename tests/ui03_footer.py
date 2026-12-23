"""UI-03 placement-only acceptance. Isolated local Chromium, synthetic fixtures.
Run: python -u tests/ui03_footer.py. Existing UI-01/02 evidence is untouched.
"""
import json,threading,functools,subprocess,re,hashlib
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright,expect
from data_preservation import seed_data
from unified_archive import STATE
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'docs/ui03-footer-local/verified';OUT.mkdir(parents=True,exist_ok=True)
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(ROOT/'dist')));threading.Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}'
source=(ROOT/'index.html').read_text();baseline=subprocess.check_output(['git','show','HEAD:index.html'],cwd=ROOT).decode()
# Only expose the existing settings queue in the intercepted test document.
html=source.replace("setSection('listening');showStorageState();","window.ui03WaitSettings=()=>settingsQueue;setSection('listening');showStorageState();")
results=[];errors=[];geometry=[]
def passed(s):results.append(s);print('PASS',s,flush=True)
# Exact placement-only difference from the previously approved local implementation.
approved_sha=json.loads((ROOT/'docs/next-interface-local/preservation.json').read_text())['sourceSHA256']['index.html']
row=next(l for l in source.splitlines() if '<div class="language-row">' in l)
start=source.index('<div class="language-row">');end=source.index('</div>',start)+6;node=source[start:end]
restored=source[:start]+source[end:]
restored=restored.replace('<nav aria-label="Archives"',node+'\n<nav aria-label="Archives"',1).replace('.language-row{display:flex;justify-content:center;margin:0;min-height:44px}', '.language-row{display:flex;justify-content:flex-end;margin:-12px 0 2px;min-height:44px}')
assert hashlib.sha256(restored.encode()).hexdigest()==approved_sha
old=restored
passed('only the existing language DOM node placement and its row alignment/margin changed; all JS and UI-01/02 preserved')
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 def context(width,lang,reduced='no-preference'):
  c=b.new_context(viewport={'width':width,'height':844 if width<600 else 900},locale='ja-JP' if lang=='ja' else 'en-US',reduced_motion=reduced)
  c.route('https://**/*',lambda r:r.abort());c.route(base+'/',lambda r:r.fulfill(body=html,content_type='text/html'));c.route(base+'/baseline',lambda r:r.fulfill(body=baseline,content_type='text/html'))
  c.add_init_script('if(!localStorage.getItem("my-music-archive-pilot-v03"))localStorage.setItem("my-music-archive-pilot-v03",'+json.dumps(json.dumps(seed_data()))+');')
  return c
 def ready(p):p.evaluate('()=>MLAReady')
 def measure(p):return p.evaluate("""()=>Object.fromEntries(['.brand','.brand h1','.brand-symbol','#sections','#sections button:nth-child(1)','#sections button:nth-child(2)','#sections button:nth-child(3)','#screen-switch'].map(sel=>{const e=document.querySelector(sel),r=e.getBoundingClientRect(),s=getComputedStyle(e);return [sel,{x:r.x,y:r.y,width:r.width,height:r.height,margin:s.margin,padding:s.padding}]}))""")
 for width in [320,393,1280]:
  for lang in ['ja','en']:
   for scale in [1,2]:
    c=context(width,lang);p=c.new_page();p.on('pageerror',lambda e:errors.append(str(e)));p.goto(base+'/');ready(p)
    oldp=c.new_page();oldp.on('pageerror',lambda e:errors.append(str(e)));oldp.goto(base+'/baseline');ready(oldp)
    if scale==2:
     for page in [p,oldp]:page.add_style_tag(content='html{font-size:200% !important}')
    current=measure(p);original=measure(oldp);assert current==original,(width,lang,scale,current,original)
    assert p.locator('.language-row').evaluate("e=>e.parentElement.matches('footer.site-footer')")
    assert p.locator('.language-segments').evaluate('e=>Math.abs(e.getBoundingClientRect().x+e.getBoundingClientRect().width/2-innerWidth/2)<1')
    assert p.locator('.site-footer').evaluate("e=>e.firstElementChild.className==='language-row'&&e.children[1].matches('.legal-links')&&e.children[2].matches('.credits')&&e.children[3].matches('.footer-notice')")
    assert p.locator('.site-footer').evaluate("e=>getComputedStyle(e).borderTopWidth==='1px'")
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    assert p.locator('.language-row').evaluate('e=>e.scrollWidth<=e.clientWidth')
    for region in ['header','footer']:
     p.evaluate('scrollTo(0,0)' if region=='header' else 'scrollTo(0,document.body.scrollHeight)');p.wait_for_timeout(200)
     if region=='footer':
      f=p.locator('.site-footer').bounding_box();bar=p.locator('#archive-toolbar').bounding_box();assert f['y']+f['height']<=bar['y']
     if scale==1:p.screenshot(path=str(OUT/f'{width}-{lang}-{region}.png'))
    geometry.append({'width':width,'lang':lang,'scale':scale,'headerExactMatch':True,'header':current});c.close()
 passed('12 conditions: 320/393/1280px × JP/EN × 100/200% root text; full header geometry/margins exactly match 4780348; centered footer control; correct order and no overflow/toolbar overlap')
 c=context(393,'en');p=c.new_page();p.on('pageerror',lambda e:errors.append(str(e)));p.goto(base);ready(p);before=p.evaluate(STATE)
 p.evaluate("window.ui03Changes=0;document.getElementById('ui-language').addEventListener('change',()=>ui03Changes++)")
 for lang in ['ja','en']*4:p.locator(f'.language-segments input[value={lang}]').check()
 p.evaluate('ui03WaitSettings()');assert p.evaluate('ui03Changes')==8
 p.locator('.language-segments input[value=en]').check();assert p.evaluate('ui03Changes')==8
 p.locator('.language-segments input[value=ja]').check();p.evaluate('ui03WaitSettings()')
 assert p.locator('[data-section=collection]').inner_text()=='購入';assert p.locator('#terms-link').get_attribute('href')=='terms.html?lang=ja#ja'
 p.reload();ready(p);assert p.locator('.language-segments input[value=ja]').is_checked();assert p.locator('html').get_attribute('lang')=='ja'
 after=p.evaluate(STATE);assert dict(before['archive'])['current']==dict(after['archive'])['current'] and before['photos']==after['photos']
 p.locator('.language-segments input[value=ja]').focus();p.keyboard.press('ArrowRight');p.evaluate('ui03WaitSettings()');assert p.locator('.language-segments input[value=en]').is_checked()
 assert p.locator('.language-segments label').nth(1).evaluate("e=>getComputedStyle(e).outlineStyle")=='solid'
 p.reload();ready(p);assert p.locator('.language-segments input[value=en]').is_checked()
 passed('footer JP/EN tap and 8 continuous changes = 8 existing events; same selection no-op; translations and JP/EN persistence after reload; keyboard arrows/focus; archive/photos unchanged');c.close()
 c=context(320,'en','reduce');p=c.new_page();p.goto(base);ready(p);assert p.locator('.language-segments').evaluate("e=>getComputedStyle(e,'::after').transitionDuration")=='0s';c.close()
 passed('existing reduced-motion behavior preserved');assert not errors,errors;passed('zero page errors; external HTTPS blocked; only isolated synthetic data used');b.close()
(OUT/'results.json').write_text(json.dumps({'browser':'system Chromium','origin':base,'results':results,'geometry':geometry,'pageErrors':errors},ensure_ascii=False,indent=2))
(OUT/'placement-only.diff').write_text(''.join(__import__('difflib').unified_diff(old.splitlines(True),source.splitlines(True),fromfile='approved-local/index.html',tofile='footer-placement/index.html')))
server.shutdown()
