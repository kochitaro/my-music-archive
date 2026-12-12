"""Yearly PNG header only: baseline pixels/geometry, current/past years, UI and share mocks."""
import asyncio,base64,io,json,mimetypes,subprocess
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urlsplit
from PIL import Image,ImageChops
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'docs/reports-yearly-header';OUT.mkdir(exist_ok=True)
BASE='a33b640c7df0d67edeb0e982a1fc9f246bfb9b8a';ORIGIN='https://yearly-header.invalid'
source=(ROOT/'reports.js').read_text().replace('url=nextURL;prepared=result.file;','window.latestHeaderReport={model,snapshot,file:result.file,trace:result.trace};url=nextURL;prepared=result.file;')
results=[];errors=[];external=[]
def pixels(value):return Image.open(io.BytesIO(base64.b64decode(value['png']))).convert('RGB')
def same(a,b):assert ImageChops.difference(a,b).getbbox() is None
async def main():
 async with async_playwright() as pw:
  b=await pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
  async def setup(lang='ja',width=393):
   c=await b.new_context(viewport={'width':width,'height':852},has_touch=width<600,service_workers='block');p=await c.new_page();p.on('pageerror',lambda e:errors.append(str(e)))
   async def route(r):
    u=urlsplit(r.request.url)
    if u.netloc!='yearly-header.invalid':external.append(r.request.url);await r.abort();return
    name=u.path.lstrip('/') or 'index.html';f=ROOT/name
    await r.fulfill(body=source if name=='reports.js' else f.read_bytes(),content_type=mimetypes.guess_type(name)[0] or 'application/octet-stream')
   await c.route('**/*',route);await p.add_init_script("localStorage.setItem('umami.disabled','1')");await p.clock.set_fixed_time(datetime(2026,12,12,12,tzinfo=timezone.utc));await p.goto(ORIGIN+'/');await p.evaluate('MLAReady');await p.add_script_tag(content=(ROOT/'tests/report-fixtures.js').read_text())
   await p.evaluate("""lang=>{document.getElementById('ui-language').value=lang;document.getElementById('ui-language').dispatchEvent(new Event('change'));window.headerRows=year=>{const titles=['静かな軌道','Across the Pale Horizon','記憶の風景','夜明けのかけら','The Shape of Silence','Echoes at Dawn','光と影の間','Letters to Winter','An Open Window','マリアード・ベイビー'];return Array.from({length:12},(_,i)=>({entryId:year+'-row-'+i,date:year+'-12-01',release:String(i<10?year:year-1),rating:'8.6',title:titles[i%10],artist:i%2?'Imaginary Ensemble':'架空の演奏家',photo:syntheticCover(i%5)}))};window.rows=[...headerRows(2026),...headerRows(2025)];window.shared=[];window.rendererCalls=0;const render=MLAReportsRenderer.render;MLAReportsRenderer.render=async opts=>{rendererCalls++;if(window.holdHeader){window.holdHeader=false;await new Promise(resolve=>window.releaseHeader=resolve)}return render(opts)};Object.defineProperty(navigator,'canShare',{configurable:true,value:()=>true});Object.defineProperty(navigator,'share',{configurable:true,value:({files})=>{shared.push({file:files[0],active:navigator.userActivation.isActive});return Promise.resolve()}})}""",lang)
   return c,p
  async def ready(p):await p.wait_for_function("document.querySelector('.report-share')&&!document.querySelector('.report-share').disabled")
  c,p=await setup();await p.evaluate('window.currentHeaderRenderer=MLAReportsRenderer');await p.add_script_tag(content=subprocess.check_output(['git','show',BASE+':reports-renderer.js'],cwd=ROOT).decode());await p.evaluate('window.baselineHeaderRenderer=MLAReportsRenderer;window.MLAReportsRenderer=currentHeaderRenderer')
  await p.evaluate("""()=>window.captureHeader=async(renderer,model,score)=>{const resources=renderer.createResources(),drawn=[],fill=CanvasRenderingContext2D.prototype.fillText;CanvasRenderingContext2D.prototype.fillText=function(text,x,y,...rest){if(this.canvas.width===1080){const m=this.measureText(text);drawn.push({text:String(text),x,y,font:this.font,width:m.width,top:y-m.actualBoundingBoxAscent,bottom:y+m.actualBoundingBoxDescent})}return fill.call(this,text,x,y,...rest)};let result;try{result=await renderer.render({model,score,resources})}finally{CanvasRenderingContext2D.prototype.fillText=fill;resources.dispose()}const png=await new Promise(resolve=>{const r=new FileReader();r.onload=()=>resolve(r.result.split(',')[1]);r.readAsDataURL(result.file)});return {png,trace:result.trace,drawn}}""")
  # Compare every Weekly/Monthly filter/score combination against the exact requested base.
  for mode in ['weekly','monthly']:
   for filtered in [False,True]:
    for score in [False,True]:
     pair=await p.evaluate("""async({mode,filtered,score})=>{const range=MLAReportsModel.period(mode,'2026-12-01','2026-12-12'),model=MLAReportsModel.summarize(rows,range,{releaseOnly:filtered});return [await captureHeader(baselineHeaderRenderer,model,score),await captureHeader(currentHeaderRenderer,model,score)]}""",{'mode':mode,'filtered':filtered,'score':score});same(pixels(pair[0]),pixels(pair[1]));assert pair[0]['trace']==pair[1]['trace'];results.append({'case':'Weekly/Monthly full pixel equality','mode':mode,'filtered':filtered,'score':score})
  for year,n in [(2026,0),(2026,1),(2026,4),(2026,10),(2025,10)]:
   for filtered in [False,True]:
    for score in [False,True]:
     pair=await p.evaluate("""async({year,n,filtered,score})=>{const range=MLAReportsModel.period('yearly',year+'-12-01','2026-12-12'),model=MLAReportsModel.summarize(headerRows(year).slice(0,n),range,{releaseOnly:filtered});return [await captureHeader(baselineHeaderRenderer,model,score),await captureHeader(currentHeaderRenderer,model,score)]}""",{'year':year,'n':n,'filtered':filtered,'score':score})
     old,new=pair;oldpng,newpng=pixels(old),pixels(new);assert newpng.size==(1080,1512);same(oldpng.crop((0,1420,1080,1512)),newpng.crop((0,1420,1080,1512)))
     if not filtered:same(oldpng.crop((0,240,1080,1512)),newpng.crop((0,240,1080,1512)))
     texts=[d['text'] for d in new['drawn']];assert not any('In Progress' in t or ' — ' in t for t in texts)
     if filtered:assert 'AOTY '+str(year) in texts and not any('Top Albums' in t or 'Releases Only' in t for t in texts) and not any(t in texts for t in ['Albums','Artists','Yearly Listening Report'])
     else:assert all(t in texts for t in ['Yearly Listening Report',str(year),'Albums','Artists','Top Albums']) and not any('AOTY' in t for t in texts)
     title=next(t for t in new['drawn'] if t['text']==('AOTY '+str(year) if filtered else 'Yearly Listening Report'));assert title['font']==('76px sans-serif' if filtered else '48px sans-serif');assert title['x']+title['width']<=1032
     assert [r['rank'] for r in new['trace']['cards']]==list(range(1,n+1))
     for before,after in zip(old['trace']['cards'],new['trace']['cards']):
      for key in ['x','size','titleRows','artistRows','titleSize','artistSize','rank','rankingRank','starSize']:assert before[key]==after[key],key
      dy=after['y']-before['y']
      for key in ['titleY','titleEnd','artistY','artistEnd','rankY']:assert after[key]-before[key]==dy,key
      if score:assert after['scoreY']-before['scoreY']==dy
      if n==10 and after['group']==2:assert dy==0
     if n:
      firstRank=next(t for t in new['drawn'] if t['text']=='1' and t['font']=='32px sans-serif');lastHeader=title if filtered else next(t for t in new['drawn'] if t['text']=='Top Albums');assert firstRank['top']>lastHeader['bottom']+10
     assert all(t['x']>=0 and t['x']+t['width']<=1081 for t in new['drawn'])
     if n==10 and filtered:assert new['trace']['cards'][9]['titleRows']==['マリアード・ベイ','ビー']
     if year==2026 and n==10:
      name=('aoty-2026' if filtered else 'yearly-listening-report-2026')+('' if score else '-no-scores')+'.png';(OUT/name).write_bytes(base64.b64decode(new['png']))
     results.append({'case':'Yearly header baseline comparison','year':year,'rated':n,'filtered':filtered,'score':score,'drawn':new['drawn'],'cards':new['trace']['cards']})
  await c.close()
  # The unchanged report UI still shows its original metrics/heading, with current prepared PNG sharing.
  for lang,width in [('ja',393),('en',1280)]:
   c,p=await setup(lang,width);await p.evaluate("MLAReports.open({mode:'yearly',getRecords:()=>rows,getLanguage:()=>document.getElementById('ui-language').value})");await ready(p)
   assert await p.locator('.report-metrics dd').all_text_contents()==['12','2'];assert await p.locator('.report-top-albums h3').inner_text()=='Top Albums'
   await p.evaluate('window.oldHeaderFile=latestHeaderReport.file;window.holdHeader=true');await p.locator('#report-release-only').check();assert await p.locator('.report-share').is_disabled();await p.locator('.report-share').evaluate('(el)=>el.onclick()');assert await p.evaluate('shared.length')==0
   await p.wait_for_function('typeof releaseHeader==="function"');await p.evaluate('releaseHeader()');await ready(p);assert await p.evaluate('latestHeaderReport.file!==oldHeaderFile');assert await p.locator('.report-metrics dd').all_text_contents()==['10','2'];assert await p.locator('.report-top-albums h3').inner_text()=='Top Albums (2026 Releases Only)';assert await p.locator('#report-release-only').is_checked()
   await p.locator('.report-share').click();await ready(p);assert await p.evaluate('shared.at(-1).active&&shared.at(-1).file===latestHeaderReport.file');assert await p.evaluate("async()=>{const a=new Uint8Array(await latestHeaderReport.file.arrayBuffer()),b=new Uint8Array(await(await fetch(document.querySelector('.report-preview').src)).arrayBuffer());return a.length===b.length&&a.every((v,i)=>v===b[i])}")
   await p.evaluate("window.keptHeaderFile=latestHeaderReport.file;Object.defineProperty(navigator,'share',{configurable:true,value:()=>Promise.reject(new DOMException('cancel','AbortError'))})");await p.locator('.report-share').click();await ready(p);assert await p.locator('.report-status').is_hidden() and await p.evaluate('latestHeaderReport.file===keptHeaderFile')
   await p.evaluate("Object.defineProperty(navigator,'share',{configurable:true,value:()=>Promise.reject(new Error('synthetic failure'))})");await p.locator('.report-share').click();await ready(p);assert not await p.locator('.report-status').is_hidden() and await p.locator('.report-preview').is_visible()
   await p.locator('#report-score').uncheck();assert await p.locator('.report-share').is_disabled();await ready(p);assert not await p.locator('.report-rating').count();assert await p.locator('.report-top-albums h3').inner_text()=='Top Albums (2026 Releases Only)'
   picker=p.locator('.report-period-picker');await picker.fill('2025');await picker.press('Tab');await ready(p);assert await p.evaluate('latestHeaderReport.model.releaseYear')==2025;assert await p.locator('.report-top-albums h3').inner_text()=='Top Albums (2025 Releases Only)'
   await p.locator('#report-release-only').uncheck();await ready(p);assert await p.locator('.report-metrics dd').all_text_contents()==['12','2'];assert await p.locator('.report-top-albums h3').inner_text()=='Top Albums';await p.locator('.report-close').click();results.append({'case':'unchanged UI, filter switch, stale sharing guard, preview/File equality, activation, cancellation, failure, scores and past year','language':lang,'width':width});await c.close()
  await b.close()
 assert not errors and not external,(errors,external)
 # The controller includes the Yearly detail bridge/re-generation conditions; keep it byte-for-byte.
 protected={}
 for name in ['reports.js','reports.css','reports-model.js','archive-store.js','analytics.js','terms.html','privacy.html']:
  data=(ROOT/name).read_bytes();assert data==subprocess.check_output(['git','show',BASE+':'+name],cwd=ROOT),name;protected[name]='byte identical'
 assert (ROOT/'index.html').read_bytes().replace(b'reports-renderer.js?v=20261212-reports-10',b'reports-renderer.js?v=20261212-reports-09')==subprocess.check_output(['git','show',BASE+':index.html'],cwd=ROOT)
 (OUT/'header-results.json').write_text(json.dumps({'status':'passed','baseline':BASE,'cases':results,'protected':protected,'pageErrors':errors,'externalRequests':external,'realDeviceAcceptance':False},ensure_ascii=False,indent=2)+'\n');print('PASS: 8 Weekly/Monthly pixel comparisons; 20 Yearly baseline comparisons; ja/en UI and sharing; unchanged controller and data paths')
asyncio.run(main())
