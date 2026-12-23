"""Image ownership across regeneration/close and observer-less bounded fallback."""
import asyncio,io,json,mimetypes
from pathlib import Path
from urllib.parse import urlsplit
from PIL import Image
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'docs/reports-detail-final'
f=io.BytesIO();Image.new('RGB',(250,250),'#97c4ce').save(f,format='PNG');PNG=f.getvalue()
async def main():
 results=[];errors=[]
 async with async_playwright() as pw:
  b=await pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
  for report_mode in ['monthly','yearly']:
   for no_observer in [False,True]:
    c=await b.new_context(viewport={'width':393,'height':852},service_workers='block');p=await c.new_page();p.on('pageerror',lambda e:errors.append(str(e)));requests=[]
    if no_observer:await c.add_init_script('window.IntersectionObserver=undefined')
    async def route(r):
     u=urlsplit(r.request.url)
     if u.hostname=='coverartarchive.org':
      requests.append(r.request.url);await asyncio.sleep(.03 if int(u.path.split('/')[-2].split('-')[-1])<5 else .4)
      try:await r.fulfill(body=PNG,content_type='image/png',headers={'Access-Control-Allow-Origin':'*'})
      except Exception:pass
      return
     assert u.netloc=='lifecycle.invalid'
     f=ROOT/(u.path.lstrip('/') or 'index.html');await r.fulfill(body=f.read_bytes(),content_type=mimetypes.guess_type(str(f))[0] or 'application/octet-stream')
    await c.route('**/*',route);await p.goto('https://lifecycle.invalid/');await p.evaluate('MLAReady')
    await p.evaluate('(mode)=>window.reportMode=mode',report_mode)
    await p.evaluate("""()=>{window.pools=[];const create=MLAReportsRenderer.createResources,render=MLAReportsRenderer.render;MLAReportsRenderer.createResources=()=>{const p=create();pools.push(p);return p};MLAReportsRenderer.render=opts=>{window.currentModel=opts.model;return render(opts)};window.rows=Array.from({length:80},(_,i)=>({entryId:'life-'+i,id:'synthetic-'+i,title:'Synthetic '+i,artist:'Artist',rating:'10',date:'2026-12-01',release:i<5||i%2===0?'2026':'2025'}));MLAReports.open({mode:window.reportMode,getRecords:()=>rows,getLanguage:()=> 'ja',now:()=>new Date(2026,11,11)});Object.defineProperty(navigator,'canShare',{value:()=>true});Object.defineProperty(navigator,'share',{value:({files})=>{window.sharedFile=files[0];window.sharedActive=navigator.userActivation.isActive;return Promise.resolve()}})}""")
    async def ready():await p.wait_for_function("!document.querySelector('.report-share').disabled")
    async def slow():
     await p.evaluate("()=>{const e=document.querySelectorAll('.report-cover')[10],d=document.querySelector('.report-dialog');d.scrollTop+=e.getBoundingClientRect().top-document.querySelector('.report-heading').getBoundingClientRect().bottom-16}")
     await p.wait_for_function('pools.at(-1).stats().active===2')
    await ready();await slow()
    if not no_observer:
     await p.locator('.report-period-controls button').first.evaluate('(e)=>e.click()');assert await p.locator('.report-share').is_disabled();await ready();assert await p.evaluate('currentModel.range.start')==('2025-01-01' if report_mode=='yearly' else '2026-11-01');assert await p.evaluate('pools.at(-1).stats().pending')==0
     await p.locator('.report-period-controls button').last.evaluate('(e)=>e.click()');await ready();await slow();await p.locator('#report-score').evaluate('(e)=>{e.checked=false;e.dispatchEvent(new Event("change"))}');assert await p.locator('.report-share').is_disabled();await ready();assert not await p.locator('.report-rating').count()
     await slow();await p.locator('#report-release-only').evaluate('(e)=>{e.checked=true;e.dispatchEvent(new Event("change"))}');assert await p.locator('.report-share').is_disabled();await ready();assert await p.evaluate('currentModel.releaseOnly&&currentModel.total===42');assert not await p.locator('.report-rating').count()
     await p.locator('.report-share').click();await p.wait_for_function('window.sharedFile');assert await p.evaluate('sharedActive');assert await p.evaluate("async()=>{const a=new Uint8Array(await sharedFile.arrayBuffer()),b=new Uint8Array(await(await fetch(document.querySelector('.report-preview').src)).arrayBuffer());return a.length===b.length&&a.every((v,i)=>v===b[i])}")
     results.append({'mode':report_mode,'case':'period/score/release-filter regeneration with active requests','PNGReuseRequestsForTop5':[sum('/synthetic-'+str(i)+'/front-250' in u for u in requests) for i in range(5)],'sameSharedPNG':True})
     assert all(sum('/synthetic-'+str(i)+'/front-250' in u for u in requests)==1 for i in range(5))
    assert await p.evaluate('pools.at(-1).stats().peakActive')<=2
    await p.locator('.report-close').click();await p.wait_for_timeout(600);stats=await p.evaluate('pools.at(-1).stats()');assert stats['active']==stats['pending']==stats['decodedCount']==stats['thumbnailCount']==0;assert not await p.locator('.report-modal').count();results.append({'mode':report_mode,'case':'observer-less fallback' if no_observer else 'close while loading','disposedStats':stats})
    if report_mode=='yearly' and not no_observer:
     before=len(requests);await p.evaluate("()=>{rows=rows.map((r,i)=>({...r,id:'initial-'+i}));MLAReports.open({mode:'yearly',getRecords:()=>rows,getLanguage:()=> 'ja',now:()=>new Date(2026,11,11)})}");await p.wait_for_function('pools.at(-1).stats().active>0');assert await p.locator('.report-share').is_disabled();await p.locator('.report-close').click();after=len(requests);await p.wait_for_timeout(600);assert len(requests)==after and after-before<10;stats=await p.evaluate('pools.at(-1).stats()');assert stats['active']==stats['pending']==stats['decodedCount']==stats['thumbnailCount']==0;results.append({'mode':'yearly','case':'close during initial PNG generation stops remaining top10','requestsBeforeClose':after-before,'disposedStats':stats})
    await c.close()
  await b.close()
 assert not errors,errors
 (OUT/'lifecycle-results.json').write_text(json.dumps({'status':'passed','cases':results,'pageErrors':errors},indent=2)+'\n');print('PASS lifecycle and observer-less fallback:',len(results),'groups')
asyncio.run(main())
