"""Focused next-interface acceptance. Disposable origins/contexts, synthetic data only.
Run: python -u tests/next_interface.py
Evidence is written only to docs/next-interface-local (new directory).
"""
import json, threading, functools, subprocess, copy
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright, expect
from data_preservation import seed_data
from unified_archive import SEAM, INJECT, STATE
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'docs/next-interface-local';OUT.mkdir(exist_ok=True);SHOTS=OUT/'screenshots-final';SHOTS.mkdir(exist_ok=True)
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
servers=[]
def serve(root):
 s=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(root)));threading.Thread(target=s.serve_forever,daemon=True).start();servers.append(s);return f'http://127.0.0.1:{s.server_port}'
base=serve(ROOT/'dist')
before=Path('/tmp/mla-next-interface-baseline');before.mkdir(exist_ok=True)
for f in (ROOT/'dist').iterdir():
 if f.name!='.nojekyll':(before/f.name).write_bytes(subprocess.check_output(['git','show','HEAD:'+f.name],cwd=ROOT))
old=serve(before)
source=(ROOT/'index.html').read_text().replace("setSection('listening');showStorageState();",SEAM+"setSection('listening');showStorageState();")
results=[];errors=[]
def passed(name):results.append(name);print('PASS',name,flush=True)
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 def fresh(width=393,lang='en',reduced='no-preference',instrument=True,url=base):
  c=browser.new_context(viewport={'width':width,'height':844 if width<600 else 900},locale='ja-JP' if lang=='ja' else 'en-US',accept_downloads=True,reduced_motion=reduced)
  c.route('https://**/*',lambda r:r.abort())
  if not instrument:c.add_init_script('localStorage.setItem("my-music-archive-pilot-v03",'+json.dumps(json.dumps(data))+');')
  if instrument:
   c.route(base+'/',lambda r:r.fulfill(body=source,content_type='text/html'));c.add_init_script(INJECT+"""const finalPut=IDBObjectStore.prototype.put;IDBObjectStore.prototype.put=function(...a){if(fault.finalization&&this.name==='meta'&&a[1]==='current'&&a[0]?.status==='ready')throw Error('synthetic finalization failed');return finalPut.apply(this,a)};""")
  p=c.new_page();p.set_default_timeout(10000);p.on('pageerror',lambda e:errors.append(str(e)));answers=[];dialogs=[]
  def dialog(d):
   dialogs.append(d.message)
   if d.type=='confirm' and answers and answers.pop(0)=='cancel':d.dismiss()
   else:d.accept()
  p.on('dialog',dialog);p.goto(url);p.evaluate('()=>MLAReady')
  return c,p,answers,dialogs
 def ready(p):p.evaluate('()=>MLAReady');p.wait_for_function('!probe.busy()');p.evaluate('probe.settings()')
 def open_backup(p):
  if not p.locator('#backup-panel').evaluate('e=>e.open'):p.locator('#backup-panel>summary').click()
 def export(p,id='export-json'):
  with p.expect_download() as d:p.locator('#'+id).click()
  return Path(d.value.path()).read_bytes()
 def upload(p,value):p.locator('#import-json').set_input_files({'name':'synthetic.json','mimeType':'application/json','buffer':(value if isinstance(value,str) else json.dumps(value)).encode()});ready(p)
 c,p,answers,dialogs=fresh();assert not p.locator('#backup-panel').evaluate('e=>e.open')
 p.locator('#export-json').evaluate('e=>e.focus()');assert p.evaluate('document.activeElement.id')!='export-json'
 p.locator('#backup-panel>summary').focus();p.keyboard.press('Space');assert p.locator('#export-json').is_visible()
 p.keyboard.press('Enter');assert not p.locator('#export-json').is_visible();passed('initial closed; keyboard summary; closed descendants cannot focus')
 open_backup(p);p.evaluate("window.languageEvents=0;document.getElementById('ui-language').addEventListener('change',()=>languageEvents++)")
 for lang in ['ja','en']*6:p.locator(f'.language-segments input[value={lang}]').check()
 ready(p);assert p.evaluate('languageEvents')==12;assert p.locator('#backup-panel').evaluate('e=>e.open')
 p.locator('.language-segments input[value=en]').check();assert p.evaluate('languageEvents')==12
 p.locator('.language-segments input[value=en]').focus();p.keyboard.press('ArrowLeft');ready(p);assert p.locator('html').get_attribute('lang')=='ja';assert p.evaluate('languageEvents')==13
 assert p.locator('#terms-link').get_attribute('href')=='terms.html?lang=ja#ja'
 assert p.locator('#reload-page-text').inner_text()=='ページを更新';assert p.locator('[data-section=collection]').inner_text()=='購入'
 assert p.locator('#insights-screen').inner_text()=='統計';assert p.locator('#weekly-report').inner_text()=='Weekly'
 p.reload();ready(p);assert p.locator('.language-segments input[value=ja]').is_checked();assert not p.locator('#backup-panel').evaluate('e=>e.open')
 passed('12 rapid switches = 12 existing events; same selection no-op; native radio keyboard; translation and persisted language; reload closes backup')
 open_backup(p);data=seed_data();data['unknown']={'synthetic':True}
 # Valid small images generated in this isolated browser, no external images.
 image=p.evaluate("()=>{const c=document.createElement('canvas');c.width=c.height=3;c.getContext('2d').fillRect(0,0,3,3);return c.toDataURL()}")
 for a in ['listening','collection','live']:
  for r in data[a]:r['photo']=image
 upload(p,data);assert json.loads(export(p))==data
 csv=export(p,'export-csv').decode('utf-8-sig');assert csv.startswith('"archive","title"') and len(csv.splitlines())==7
 p.locator('#restore-recovery-title').click();assert json.loads(export(p,'export-before-restore'))==dict(version=3,listening=[],collection=[],live=[])
 state=p.evaluate(STATE);answers.append('cancel');upload(p,dict(version=3,listening=[],collection=[],live=[]));assert p.evaluate(STATE)==state
 upload(p,'{');assert p.evaluate(STATE)==state
 p.reload();ready(p);open_backup(p);assert json.loads(export(p))==data
 passed('real JSON import/export exact including photos and unknown fields; CSV six rows; cancel and invalid JSON preserve IDB; reload exact')
 # Opening/closing and language changes must not alter archive/photos or recovery copy.
 before_state=p.evaluate(STATE)
 for _ in range(3):p.locator('#backup-panel>summary').click()
 p.locator('.language-segments input[value=en]').check();ready(p);after_state=p.evaluate(STATE)
 assert before_state['archive']==after_state['archive'] and before_state['photos']==after_state['photos']
 passed('disclosure and language changes preserve archive/photos (settings updates remain existing behavior)')
 open_backup(p);incoming=copy.deepcopy(data);incoming['live']=[]
 p.evaluate("fault={finalization:true}");upload(p,incoming)
 assert p.locator('#save-notice').is_visible();assert p.locator('#backup-panel').evaluate('e=>e.open');assert p.locator('#export-before-restore').is_visible(),p.evaluate("({panel:document.querySelector('#backup-panel').open,recovery:document.querySelector('#restore-recovery').outerHTML,notice:document.querySelector('#save-notice').innerText})")
 p.evaluate('fault={}');assert json.loads(export(p,'export-before-restore'))==data
 p.reload();ready(p);assert p.locator('#restore-result').is_visible();assert p.locator('#export-before-restore').is_visible()
 p.locator('#backup-panel>summary').click();p.locator('.language-segments input[value=ja]').check();ready(p);assert not p.locator('#backup-panel').evaluate('e=>e.open')
 passed('post-publication restore failure and resumed restore expose notice and recovery; language keeps manually closed state')
 # Busy / unsaved reload protection uses original requestReload.
 p.locator('#manual-add-trigger').click();p.locator('#reload-page').evaluate('e=>e.click()');assert any('編集中' in d for d in dialogs)
 p.locator('#close').click();open_backup(p)
 p.evaluate("sessionStorage.setItem('mla-test-fault',JSON.stringify({failRead:true}))");p.reload();p.evaluate('()=>MLAReady')
 assert p.locator('#storage-state').is_visible();assert p.locator('#export-json').is_visible();assert p.locator('#backup-panel').evaluate('e=>e.open')
 passed('editor reload protection and storage-read failure expose recovery controls')
 c.close()
 c,p,_,dialogs=fresh()
 with p.expect_navigation(wait_until='load'):p.locator('#reload-page').click()
 ready(p);assert not p.locator('#backup-panel').evaluate('e=>e.open')
 p.evaluate("document.querySelector('.shell').style.minHeight='2400px'");p.evaluate('scrollTo(0,500)');p.wait_for_timeout(250)
 expect(p.locator('#back-to-top')).to_be_visible();expect(p.locator('#show-top-button')).to_be_visible();p.wait_for_timeout(3300);expect(p.locator('#back-to-top')).to_be_hidden()
 p.locator('#show-top-button').click();expect(p.locator('#back-to-top')).to_be_focused();p.locator('#back-to-top').click();p.wait_for_timeout(600);assert p.evaluate('scrollY')==0;assert p.locator('#page-heading').evaluate('e=>e===document.activeElement')
 assert p.locator('.credits a').evaluate_all('es=>es.map(e=>e.href)')==['https://musicbrainz.org/','https://musicbrainz.org/doc/Cover_Art_Archive']
 passed('protected reload normal path; top button auto show / idle hide / explicit reveal / destination focus')
 c.close()
 # Layout / screenshots use the uninstrumented built app and real controls.
 layouts=[]
 for width in [320,393,1280]:
  for lang in ['ja','en']:
   for scale in [1,2]:
    c,p,_,_=fresh(width,lang,instrument=False)
    if scale==2:p.add_style_tag(content='html{font-size:200% !important}')
    for opened in [False,True]:
     if opened:p.locator('#backup-panel>summary').click()
     p.wait_for_timeout(180)
     assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'),(width,lang,scale,opened)
     assert p.locator('.brand').evaluate('e=>Math.abs(e.getBoundingClientRect().left+e.getBoundingClientRect().width/2-innerWidth/2)<1')
     assert p.locator('#screen-switch').evaluate('e=>Math.abs(e.getBoundingClientRect().left+e.getBoundingClientRect().width/2-innerWidth/2)<1')
     p.evaluate('scrollTo(0,document.body.scrollHeight)');p.wait_for_timeout(220)
     assert p.locator('.site-footer').bounding_box()['y']+p.locator('.site-footer').bounding_box()['height']<=p.locator('#archive-toolbar').bounding_box()['y']
     layouts.append([width,lang,scale,opened])
    if scale==1:
     for region in ['header','footer-closed','footer-open']:
      if region=='header':
       p.locator('#backup-panel').evaluate('e=>e.open=false');p.evaluate('scrollTo(0,0)')
      else:
       p.locator('#backup-panel').evaluate('(e,v)=>e.open=v',region=='footer-open');p.evaluate('scrollTo(0,document.body.scrollHeight)')
      p.wait_for_timeout(220);p.screenshot(path=str(SHOTS/f'after-{width}-{lang}-{region}.png'))
    c.close()
 passed('24 layout conditions: 320/393/1280 × JP/EN × 100/200% × closed/open; no horizontal overflow, centered logo/screens, footer clear of toolbar')
 c,p,_,_=fresh(reduced='reduce');assert p.locator('.language-segments').evaluate("e=>getComputedStyle(e,'::after').transitionDuration")=='0s'
 p.locator('#backup-panel>summary').click();p.wait_for_timeout(50);assert p.locator('.backup-content').evaluate('e=>e.getAnimations().length')==0
 p.keyboard.press('Tab');p.locator('.language-segments input[value=ja]').focus();assert p.locator('.language-segments label').first.evaluate("e=>getComputedStyle(e).outlineStyle")=='solid'
 passed('reduced motion disables added transitions/animations; keyboard focus indicator visible');c.close()
 for lang in ['ja','en']:
  c,p,_,_=fresh(lang=lang,instrument=False,url=old)
  baseline=p.locator('#sections').evaluate('e=>({x:e.getBoundingClientRect().x,width:e.getBoundingClientRect().width,height:e.getBoundingClientRect().height,html:e.innerHTML})')
  nc,np,_,_=fresh(lang=lang,instrument=False)
  assert baseline==np.locator('#sections').evaluate('e=>({x:e.getBoundingClientRect().x,width:e.getBoundingClientRect().width,height:e.getBoundingClientRect().height,html:e.innerHTML})')
  assert p.locator('.brand').inner_html()==np.locator('.brand').inner_html()
  nc.close()
  for region in ['header','footer']:
   p.evaluate('scrollTo(0,0)' if region=='header' else 'scrollTo(0,document.body.scrollHeight)');p.wait_for_timeout(200);p.screenshot(path=str(SHOTS/f'before-393-{lang}-{region}.png'))
  c.close()
 assert not errors,errors
 passed('zero browser page errors; all external HTTPS requests blocked; baseline screenshots from exact HEAD')
 browser.close()
(OUT/'results.json').write_text(json.dumps({'browser':'system Chromium','base':base,'baseline':old,'results':results,'layouts':layouts,'pageErrors':errors},ensure_ascii=False,indent=2))
for s in servers:s.shutdown()
