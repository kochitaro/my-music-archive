"""PR #71 release-year/English PNG/cancel acceptance: synthetic data, intercepted HTTP."""
import base64,hashlib,io,json,mimetypes,subprocess
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urlsplit
from PIL import Image,ImageChops
from playwright.sync_api import sync_playwright,expect

ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'docs/reports-release-filter';OUT.mkdir(exist_ok=True)
ORIGIN='https://release-test.invalid';KEY='my-music-archive-pilot-v03';PREF='mla-report-display-v1'
source=(ROOT/'reports.js').read_text().replace('url=nextURL;prepared=result.file;','window.latest={model,snapshot,file:result.file,trace:result.trace};url=nextURL;prepared=result.file;')
results=[];errors=[];external=[];comparisons=[]
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 def setup(lang='ja',width=393,timezone_id='UTC',legacy=None):
  c=b.new_context(viewport={'width':width,'height':852},timezone_id=timezone_id,service_workers='block',has_touch=width<600)
  def route(r):
   u=urlsplit(r.request.url)
   if u.netloc!='release-test.invalid':external.append(r.request.url);r.abort();return
   name=u.path.lstrip('/') or 'index.html'
   if name=='seed':r.fulfill(body='<html></html>',content_type='text/html');return
   f=ROOT/name;r.fulfill(body=source if name=='reports.js' else f.read_bytes(),content_type=mimetypes.guess_type(name)[0] or 'application/octet-stream')
  c.route('**/*',route);p=c.new_page();p.on('pageerror',lambda e:errors.append(str(e)));p.clock.set_fixed_time(datetime(2026,12,6,12,tzinfo=timezone.utc));p.goto(ORIGIN+'/seed');p.add_script_tag(content=(ROOT/'tests/report-fixtures.js').read_text())
  p.evaluate("""([key,pref,lang,legacy])=>{const specs=[['2025-12-31','10','Old'],['2026','8.6',' A '],['2026-01','8.59','a'],['2026-01-01','0','B'],['2026','','B'],['2027','10','Next'],['','9','Unknown'],['2026','8','C'],['2026','7','D'],['2026','6','E'],['2026','5','F'],['2026','10','Partial'],['2026','10','Outside'],['','9','Unknown extra']];window.seedRows=specs.map(([release,rating,artist],i)=>({entryId:'e'+i,id:'',release,rating,artist,title:i===1?'静かな軌道':i===2?'長い作品名と音楽体験の記憶'.repeat(7):'Synthetic Album '+i,date:i===11?'2026-12':i===12?'2026-11-20':'2026-12-02',photo:syntheticCover(i)}));localStorage.setItem(key,JSON.stringify({version:3,listening:seedRows,collection:[],live:[]}));localStorage.setItem('mma-ui-language',lang);localStorage.setItem('umami.disabled','1');if(legacy)localStorage.setItem(pref,JSON.stringify(legacy))}""",[KEY,PREF,lang,legacy])
  p.goto(ORIGIN+'/');p.evaluate('MLAReady');install(p);return c,p
 def install(p):
  p.evaluate("""()=>{window.drawn=[];window.pools=[];window.shareCalls=[];const fill=CanvasRenderingContext2D.prototype.fillText;CanvasRenderingContext2D.prototype.fillText=function(text,x,y,...rest){if(this.canvas.width===1080&&this.canvas.height===1350)drawn.push({text:String(text),x,y,width:this.measureText(text).width});return fill.call(this,text,x,y,...rest)};const create=MLAReportsRenderer.createResources;MLAReportsRenderer.createResources=()=>{const r=create();pools.push(r);return r};Object.defineProperty(navigator,'canShare',{configurable:true,value:()=>true});Object.defineProperty(navigator,'share',{configurable:true,value:({files})=>{shareCalls.push({file:files[0],active:navigator.userActivation.isActive});return Promise.resolve()}})}""")
 def ready(p):p.wait_for_function("document.querySelector('.report-share')&&!document.querySelector('.report-share').disabled");p.wait_for_timeout(30)
 def open_report(p):p.locator('#weekly-report').click();ready(p)
 def check(p):
  m=p.evaluate('latest.model');assert p.evaluate('latest.trace.cards.map(c=>c.entryId)')==[r['record']['entryId'] for r in m['top']];score=p.evaluate('latest.snapshot.score');ids=[r['record']['entryId'] for r in m['rows']]
  assert p.locator('.report-metrics dd').all_text_contents()==[str(m['total']),str(m['artists'])]
  assert p.locator('.report-album').evaluate_all('(a)=>a.map(e=>e.dataset.entryId)')==ids
  assert p.locator('.report-top-albums h3').inner_text()==m['topTitle'];assert p.locator('.report-rating').count()==(len(ids) if score else 0)
  assert p.evaluate("drawn.some(x=>x.text===latest.model.topTitle)")
  assert p.evaluate('drawn.every(x=>x.x>=0&&x.x+x.width<=1081&&x.y<1350)')
  assert not p.evaluate("drawn.some(x=>['集計途中','評価済み作品なし','タイトル未設定','アーティスト不明','In progress'].includes(x.text))")
  assert p.locator('.report-dialog').evaluate('(e)=>e.scrollWidth<=e.clientWidth')
  assert p.evaluate("async()=>{const a=new Uint8Array(await latest.file.arrayBuffer()),b=new Uint8Array(await(await fetch(document.querySelector('.report-preview').src)).arrayBuffer());return a.length===b.length&&a.every((v,i)=>v===b[i])}")
  return m
 def png(p,name):
  data=base64.b64decode(p.evaluate("async()=>{let s='';for(const n of new Uint8Array(await latest.file.arrayBuffer()))s+=String.fromCharCode(n);return btoa(s)}"));assert Image.open(io.BytesIO(data)).size==(1080,1350);(OUT/name).write_bytes(data);return data
 for lang,width in [('ja',393),('en',1280)]:
  c,p=setup(lang,width);archive=p.evaluate('(k)=>localStorage.getItem(k)',KEY);open_report(p);assert not p.locator('#report-release-only').is_checked();off=check(p);assert off['total']==12 and off['artists']==10
  if lang=='ja':p.screenshot(path=str(OUT/'filter-off-reading.png'));offpng=png(p,'filter-off.png')
  else:assert png(p,'filter-off-en.png')==offpng
  p.locator('#report-release-only').check();assert p.locator('.report-share').is_disabled();ready(p);on=check(p);assert on['total']==8 and on['artists']==6 and on['releaseYear']==2026
  assert [r['record']['entryId'] for r in on['rows']]==['e1','e2','e7','e8','e9','e10','e3','e4'];assert [r['record']['entryId'] for r in on['top']]==['e1','e2','e7','e8','e9'];assert on['rows'][-2]['score']==0 and on['rows'][-1]['score'] is None
  assert p.locator('.report-preferences label').nth(1).inner_text()==('2026年リリースのみ' if lang=='ja' else '2026 Releases Only')
  if lang=='ja':p.screenshot(path=str(OUT/'filter-on-reading.png'));onpng=png(p,'filter-on.png')
  else:assert png(p,'filter-on-en.png')==onpng
  comparisons.append({'language':lang,'off':{'Albums':off['total'],'Artists':off['artists'],'PNG':len(off['top'])},'on':{'Albums':on['total'],'Artists':on['artists'],'PNG':len(on['top'])}})
  p.locator('#report-score').uncheck();ready(p);assert check(p)['rows']==on['rows'];assert p.evaluate('latest.snapshot.releaseOnly');png(p,'filter-on-score-off-'+lang+'.png')
  p.locator('.report-modes button').nth(1).click();ready(p);assert check(p)['total']==8 and p.locator('#report-release-only').is_checked();assert not p.locator('#report-score').is_checked()
  p.locator('.report-close').click();p.reload();p.evaluate('MLAReady');install(p);open_report(p);assert p.locator('#report-release-only').is_checked() and not p.locator('#report-score').is_checked();assert check(p)['total']==8;assert p.evaluate('(k)=>localStorage.getItem(k)',KEY)==archive
  p.locator('#report-score').check();ready(p)
  # Cancel after an earlier status: no stale status, same PNG/settings/range, retry works.
  p.evaluate("window.savedFile=latest.file;window.savedURL=document.querySelector('.report-preview').src;window.savedState=JSON.stringify([latest.model,latest.snapshot]);window.outcome='DataError';Object.defineProperty(navigator,'share',{configurable:true,value:({files})=>{shareCalls.push({file:files[0],active:navigator.userActivation.isActive});return outcome==='ok'?Promise.resolve():Promise.reject(new DOMException('synthetic',outcome))}})")
  p.locator('.report-share').click();p.wait_for_function("document.querySelector('.report-status').textContent.length>0");expect(p.locator('.report-status')).to_be_visible()
  for outcome in ['AbortError','ok','AbortError','NotAllowedError','InvalidStateError','ok']:
   p.evaluate('(v)=>window.outcome=v',outcome);p.locator('.report-share').click();ready(p)
   assert p.evaluate("latest.file===savedFile&&document.querySelector('.report-preview').src===savedURL&&JSON.stringify([latest.model,latest.snapshot])===savedState")
   if outcome=='AbortError':assert p.locator('.report-status').is_hidden() and not p.locator('.report-status').inner_text()
   else:expect(p.locator('.report-status')).to_be_visible()
  assert p.evaluate('shareCalls.every(c=>c.active&&c.file===savedFile)');assert not p.locator('.report-share').is_disabled()
  p.evaluate("Object.defineProperty(navigator,'canShare',{configurable:true,value:()=>false})");p.locator('.report-share').click();expect(p.locator('.report-status')).to_be_visible();assert p.locator('.report-preview').is_visible()
  results.append(lang+': off/on counts and ordering, score independence, mode/reload persistence, English PNG parity, cancel retention/retry and errors');c.close()
 # Existing users retain OFF default and their score choice.
 c,p=setup(width=320,legacy={'version':1,'score':False,'topLabels':True});open_report(p);assert not p.locator('#report-score').is_checked() and not p.locator('#report-release-only').is_checked();assert check(p)['total']==12;c.close();results.append('legacy score preference retained, release filter defaults OFF')
 # All subset sizes and English fallback strings under Japanese UI.
 c,p=setup();p.evaluate("window.subsets=JSON.parse(localStorage.getItem('my-music-archive-pilot-v03')).listening.filter(r=>r.release==='2026'||r.release==='2026-01'||r.release==='2026-01-01').filter(r=>r.date==='2026-12-02').map((r,i)=>({...r,entryId:'subset'+i,rating:'8'}))")
 for count in range(8):
  p.evaluate("n=>{window.currentSubset=subsets.slice(0,n);MLAReports.open({mode:'weekly',getRecords:()=>currentSubset,getLanguage:()=> 'ja',now:()=>new Date(2026,11,6)})}",count);ready(p)
  if not p.locator('#report-release-only').is_checked():p.locator('#report-release-only').check();ready(p)
  if not p.locator('#report-score').is_checked():p.locator('#report-score').check();ready(p)
  m=check(p);assert m['total']==count and len(m['top'])==min(count,5)
  if count==0:assert p.evaluate("drawn.some(x=>x.text==='No rated albums')")
  if count<5:png(p,'filtered-count'+str(count)+'.png')
  p.locator('#report-score').uncheck();ready(p);check(p);p.locator('.report-close').click()
 p.evaluate("()=>{currentSubset=[{entryId:'missing',date:'2026-12-02',release:'2026',rating:'0',title:'',artist:'',photo:subsets[0].photo}];MLAReports.open({getRecords:()=>currentSubset,getLanguage:()=> 'ja',now:()=>new Date(2026,11,6)})}");ready(p);assert p.evaluate("drawn.some(x=>x.text==='Untitled')&&drawn.some(x=>x.text==='Unknown Artist')");check(p);p.locator('.report-close').click();c.close();results.append('filtered 0..7, score combinations, no-rated/untitled/unknown fixed English')
 # Rapid filter/score/mode changes invalidate sharing immediately and discard late PNG.
 c,p=setup();open_report(p)
 p.evaluate("""()=>{const render=MLAReportsRenderer.render;let first=true;MLAReportsRenderer.render=opts=>{if(first){first=false;return new Promise((resolve,reject)=>window.finishOld=()=>render({...opts,signal:undefined}).then(resolve,reject))}return render(opts)}}""")
 p.locator('#report-release-only').check();p.wait_for_function('typeof finishOld==="function"');expect(p.locator('.report-loading')).to_be_visible();assert p.locator('.report-share').is_disabled();assert p.locator('.report-preview').is_hidden()
 p.locator('.report-share').evaluate('(e)=>e.onclick()');assert not p.evaluate('shareCalls.length')
 p.locator('#report-release-only').uncheck();p.locator('#report-release-only').check();p.locator('#report-score').uncheck();p.locator('.report-modes button').nth(1).click();ready(p)
 m=check(p);assert m['releaseOnly'] and m['range']['mode']=='monthly' and m['total']==8 and not p.evaluate('latest.snapshot.score')
 p.evaluate("window.newFile=latest.file;window.newURL=document.querySelector('.report-preview').src;finishOld()");p.wait_for_timeout(500)
 assert p.evaluate("latest.file===newFile&&document.querySelector('.report-preview').src===newURL");p.locator('.report-share').click();ready(p);assert p.evaluate('shareCalls.at(-1).file===newFile&&shareCalls.at(-1).active');p.locator('.report-close').click();c.close();results.append('rapid filter/score/mode changes: spinner, disabled sharing, stale PNG discarded, current PNG shared')
 # Real browser timezone contexts + exact year-boundary examples.
 year_cases=[('weekly','2026-01-04','2025-12-29',2025),('weekly','2027-01-03','2026-12-28',2026),('weekly','2027-01-10','2027-01-04',2027),('monthly','2025-11-30','2025-11-01',2025),('monthly','2026-11-30','2026-11-01',2026)]
 for zone in ['Asia/Tokyo','America/Los_Angeles','Pacific/Kiritimati']:
  c,p=setup(timezone_id=zone)
  for mode,anchor,start,year in year_cases:
   p.evaluate("([mode,anchor,start,year])=>{window.yearRows=[{entryId:'yes',date:start,release:String(year),rating:'8',title:'年またぎの音楽',artist:'架空の演奏家'},{entryId:'no',date:start,release:String(year+1),rating:'10',title:'Other year',artist:'Other'}];MLAReports.open({mode,getRecords:()=>yearRows,getLanguage:()=> 'ja',now:()=>new Date(2030,0,1)});const e=document.querySelector('.report-period-picker');e.value=mode==='weekly'?anchor:anchor.slice(0,7);e.dispatchEvent(new Event('change'))}",[mode,anchor,start,year]);ready(p)
   if not p.locator('#report-release-only').is_checked():p.locator('#report-release-only').check();ready(p)
   m=check(p);assert m['releaseYear']==year and m['total']==1 and m['rows'][0]['record']['entryId']=='yes';assert str(year) in p.locator('.report-preferences label').nth(1).inner_text()
   if zone=='Asia/Tokyo' and anchor=='2027-01-03':png(p,'year-boundary-weekly.png');p.screenshot(path=str(OUT/'year-boundary-reading.png'))
   p.locator('.report-modes button').nth(int(mode=='weekly')).click();ready(p);switched=check(p);assert switched['releaseYear']==(int(anchor[:4]) if mode=='weekly' else int(switched['range']['start'][:4]));p.locator('.report-close').click()
  c.close()
 results.append('15 historical/year-boundary browser cases across three timezones, plus mode year updates')
 b.close()
assert not errors and not external,(errors,external)
(OUT/'filter-results.json').write_text(json.dumps({'status':'passed','groups':results,'comparisons':comparisons,'browserTimezones':['Asia/Tokyo','America/Los_Angeles','Pacific/Kiritimati'],'casesPerTimezone':year_cases,'pageErrors':errors,'externalRequests':external,'realDeviceAcceptance':False},ensure_ascii=False,indent=2)+'\n');print('PASS',len(results),'release-filter groups',json.dumps(comparisons,ensure_ascii=False))
