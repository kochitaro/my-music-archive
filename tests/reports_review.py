"""Focused PR #71 review checks; synthetic data, all HTTP mocked or blocked."""
import hashlib,json,mimetypes
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs/reports-evidence'
ORIGIN='https://mylisteningarchive.com'
results=[];errors=[];blocked=[]

with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 for language,width in [('ja',393),('en',1280)]:
  context=browser.new_context(viewport={'width':width,'height':852},service_workers='block',has_touch=width<600)
  def route(r):
   u=urlsplit(r.request.url)
   if u.scheme+'://'+u.netloc!=ORIGIN:blocked.append(r.request.url);r.abort();return
   name=u.path.lstrip('/') or 'index.html'
   if name=='seed':r.fulfill(body='<html></html>',content_type='text/html');return
   f=ROOT/name
   if not f.is_file():r.fulfill(status=404,body='missing');return
   r.fulfill(body=f.read_bytes(),content_type=mimetypes.guess_type(name)[0] or 'application/octet-stream')
  context.route('**/*',route)
  p=context.new_page();p.on('pageerror',lambda e:errors.append(str(e)))
  p.clock.set_fixed_time(datetime(2026,12,11,12,tzinfo=timezone.utc));p.goto(ORIGIN+'/seed')
  p.add_script_tag(content=(ROOT/'tests/report-fixtures.js').read_text())
  p.evaluate("lang=>{localStorage.setItem('my-music-archive-pilot-v03',JSON.stringify({version:3,listening:fixtures(false),collection:[],live:[]}));localStorage.setItem('mma-ui-language',lang);localStorage.setItem('umami.disabled','1')}",language)
  p.goto(ORIGIN+'/');p.evaluate('MLAReady')
  # Observe actual Canvas text without changing production code or the PNG.
  p.evaluate("""()=>{window.drawnText=[];const fill=CanvasRenderingContext2D.prototype.fillText;CanvasRenderingContext2D.prototype.fillText=function(text,...args){drawnText.push(String(text));return fill.call(this,text,...args)}}""")
  cases=[('2026-12-06','2026-12-06',True),('2026-12-07','2026-12-06',False),('2026-12-11','2026-12-06',False)]
  for now,anchor,expected in cases:
   p.clock.set_fixed_time(datetime.fromisoformat(now+'T12:00:00+00:00'))
   p.evaluate("""([lang,anchor])=>{window.drawnText=[];MLAReports.open({mode:'weekly',getRecords:()=>[],getLanguage:()=>lang});const picker=document.querySelector('.report-period-picker');picker.value=anchor;picker.dispatchEvent(new Event('change'))}""",[language,anchor])
   p.wait_for_function("document.querySelector('.report-preview')&&!document.querySelector('.report-preview').hidden")
   label='集計途中' if language=='ja' else 'In progress'
   assert (label in p.locator('.report-period-text').inner_text())==expected
   assert p.evaluate('(label)=>drawnText.includes(label)',label)==expected
   p.locator('.report-heading button').click()
   results.append({'language':language,'now':now,'period':'2026-11-30 / 2026-12-06','ongoingInUIAndPNG':expected})
  p.locator('#insights-screen').click();insights=p.locator('#listening-insights').inner_html();y=p.evaluate('scrollY')
  p.locator('#monthly-report').click();p.wait_for_function("!document.querySelector('.report-preview').hidden")
  explanation=p.locator('.report-body > .report-note').nth(1).inner_text()
  assert explanation==('鑑賞日が年月日まで登録された記録が対象です。Albumsは鑑賞記録件数です。' if language=='ja' else 'Only complete listening dates are included. Albums counts listening records.')
  p.locator('.report-details').evaluate('(e)=>e.open=true')
  heading=p.locator('.report-heading');initial=heading.bounding_box();scrolls=[]
  for target in [180,100000,0]:
   p.locator('.report-dialog').evaluate('(e,y)=>e.scrollTop=y',target)
   actual=heading.bounding_box();assert abs(actual['y']-initial['y'])<1
   hit=p.locator('.report-heading button').evaluate("e=>{const r=e.getBoundingClientRect();return e.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))}")
   assert hit
   scrolls.append(p.locator('.report-dialog').evaluate('(e)=>e.scrollTop'))
  assert scrolls[0]>0 and scrolls[1]>scrolls[0] and scrolls[2]==0
  p.locator('.report-dialog').evaluate('(e)=>e.scrollTop=e.scrollHeight')
  p.screenshot(path=str(OUT/f'review-sticky-{language}.png'))
  p.locator('.report-heading button').click();assert not p.locator('.report-modal').count()
  assert p.locator('#listening-insights').inner_html()==insights and abs(p.evaluate('scrollY')-y)<1
  assert p.evaluate("getComputedStyle(document.querySelector('#modal .dialog')).paddingTop")=='18px'
  assert p.evaluate("getComputedStyle(document.querySelector('#modal .dialog > .row')).position")=='static'
  results.append({'language':language,'width':width,'explanation':explanation,'stickyHeaderAtScrolls':scrolls,'closeAtBottom':True,'insightsPreserved':True,'existingModalUnchanged':True})
  context.close()
 browser.close()

assert not errors and not blocked,(errors,blocked)
unchanged={}
import subprocess
for name in ['reports-model.js','reports-renderer.js','docs/reports-evidence/weekly-candidate.png','docs/reports-evidence/monthly-candidate.png']:
 data=(ROOT/name).read_bytes();old=subprocess.check_output(['git','show','df10eba:'+name],cwd=ROOT)
 assert data==old,name
 unchanged[name]=hashlib.sha256(data).hexdigest()
report={'status':'passed','cases':results,'unchangedFromOriginalPR':unchanged,'pageErrors':errors,'unexpectedExternalRequests':blocked,'realDeviceAcceptance':False}
(OUT/'review-results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(report,ensure_ascii=False,indent=2))
