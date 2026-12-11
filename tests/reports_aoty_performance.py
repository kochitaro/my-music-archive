"""Before/after AOTY render and cache observations; synthetic images and mocked HTTP."""
import asyncio,io,json,mimetypes,subprocess
from pathlib import Path
from urllib.parse import urlsplit
from PIL import Image
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'docs/reports-aoty-polish';BASE='03e0e264cde6e2012241f0d8e68142467541b9f6'
f=io.BytesIO();Image.new('RGB',(250,250),'#97c4ce').save(f,format='PNG');PNG=f.getvalue()
async def main():
 rows=[];errors=[];requests=[]
 async with async_playwright() as pw:
  b=await pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);c=await b.new_context(service_workers='block');p=await c.new_page();p.on('pageerror',lambda e:errors.append(str(e)))
  async def route(r):
   u=urlsplit(r.request.url)
   if u.hostname=='coverartarchive.org':requests.append(r.request.url);await asyncio.sleep(.025);await r.fulfill(body=PNG,content_type='image/png',headers={'Access-Control-Allow-Origin':'*','Cache-Control':'no-store'});return
   assert u.netloc=='aoty-perf.invalid'
   if u.path=='/':await r.fulfill(body='<html><body></body></html>',content_type='text/html');return
   f=ROOT/u.path.lstrip('/');await r.fulfill(body=f.read_bytes(),content_type=mimetypes.guess_type(str(f))[0] or 'application/octet-stream')
  await c.route('**/*',route);await p.goto('https://aoty-perf.invalid/')
  for name in ['insights.js','reports-model.js']:await p.add_script_tag(content=(ROOT/name).read_text())
  await p.add_script_tag(content=subprocess.check_output(['git','show',BASE+':reports-renderer.js'],cwd=ROOT).decode());await p.evaluate('window.beforeRenderer=MLAReportsRenderer')
  await p.add_script_tag(content=(ROOT/'reports-renderer.js').read_text());await p.evaluate('window.afterRenderer=MLAReportsRenderer')
  await p.evaluate("""async()=>{window.range=MLAReportsModel.period('yearly','2026-12-11','2026-12-11');for(const renderer of [beforeRenderer,afterRenderer]){const resources=renderer.createResources();await renderer.render({model:MLAReportsModel.summarize([],range),resources});resources.dispose()}}
  """)
  session=await c.new_cdp_session(p)
  for kind in ['network250','saved1600']:
   for filtered in ([False,True] if kind=='network250' else [True]):
    for name in ['before','after']:
     start=len(requests);heap_before=(await session.send('Runtime.getHeapUsage'))['usedSize']
     value=await p.evaluate("""async({name,filtered,kind})=>{const renderer=name==='before'?beforeRenderer:afterRenderer;let photo='';if(kind==='saved1600'){const c=document.createElement('canvas');c.width=c.height=1600;const x=c.getContext('2d');x.fillStyle=name==='before'?'#445d55':'#476a7c';x.fillRect(0,0,1600,1600);photo=c.toDataURL();c.width=c.height=1}const records=Array.from({length:10},(_,i)=>({entryId:'synthetic-'+i,id:name+'-'+kind+'-'+filtered+'-'+i,date:'2026-01-01',release:'2026',title:'音楽の記憶 '+i,artist:'Imaginary Ensemble',rating:String(10-i*.4),photo}));const model=MLAReportsModel.summarize(records,range,{releaseOnly:filtered}),resources=renderer.createResources();const t=performance.now();const cold=await renderer.render({model,resources,score:true});const coldMs=performance.now()-t,coldCache=resources.stats();const u=performance.now();const warm=await renderer.render({model,resources,score:false});const warmMs=performance.now()-u;const output={name,kind,filtered,coldMs,warmMs,PNGBytes:cold.file.size,imageSize:cold.trace.imageSize,pixelBytes:cold.trace.imageSize[0]*cold.trace.imageSize[1]*4,coldCache};resources.dispose();output.disposed=resources.stats();return output}""",{'name':name,'filtered':filtered,'kind':kind})
     value['JSHeapBefore']=heap_before;value['JSHeapAfter']=(await session.send('Runtime.getHeapUsage'))['usedSize'];value['coverRequests']=len(requests)-start
     assert value['imageSize']==([1080,1512] if name=='after' else [1080,1350]);assert value['coverRequests']==(10 if kind=='network250' else 0);assert value['coldCache']['peakActive']<=2 and value['coldCache']['decodedBytes']<=16777216;assert value['disposed']['active']==value['disposed']['pending']==value['disposed']['decodedCount']==value['disposed']['thumbnailCount']==0
     rows.append(value)
  await b.close()
 assert not errors,errors
 output={'status':'passed','baseline':BASE,'mockImageDelayMs':25,'rasterByteIncrease':1080*(1512-1350)*4,'rasterRatio':1512/1350,'rows':rows,'pageErrors':errors,'realDeviceAcceptance':False,'memoryScope':'RGBA estimate plus JS heap snapshots; not peak/process/canvas/GPU memory'}
 (OUT/'performance-results.json').write_text(json.dumps(output,indent=2)+'\n');print(json.dumps(output,indent=2))
asyncio.run(main())
