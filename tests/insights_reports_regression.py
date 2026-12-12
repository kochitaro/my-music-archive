"""All report PNG pixels vs 881c053; protected source boundaries, synthetic inputs."""
import asyncio,base64,hashlib,io,json,mimetypes,subprocess,time
from PIL import Image,ImageChops
from playwright.async_api import async_playwright
from insights_detail_support import ROOT,OUT
BASE='881c053957c9e5c05b17c2a79ab3a8b5c3fed848'
def baseline(name):return subprocess.check_output(['git','show',BASE+':'+name],cwd=ROOT)
async def main():
 protected=['reports.js','reports-renderer.js','reports-model.js','reports.css','archive-store.js','photo-store.js','photo-lifecycle.js','recovery-export.js','analytics.js','search.js','archive-toolbar.js','mobile-navigation.js','terms.html','privacy.html','legal.js','legal.css','brand.css','B-4.svg','josefin-sans.woff2','scripts/build-static.cjs']
 hashes={}
 for n in protected:assert (ROOT/n).read_bytes()==baseline(n),n;hashes[n]=hashlib.sha256((ROOT/n).read_bytes()).hexdigest()
 assert (ROOT/'insights.js').read_text().split('const states=')[0].encode()==baseline('insights.js').split(b'const states=')[0],'Existing aggregate/ranking functions changed'
 before=baseline('index.html').decode();after=(ROOT/'index.html').read_text();start=after.index('function renderInsights(){');end=after.index('// Reports read the Listening snapshot',start);a=before.index('function renderInsights(){');b=before.index('// Reports read the Listening snapshot',a)
 normalized=after[:start]+before[a:b]+after[end:];normalized=normalized.replace(',insightsDetailSession=null','').replace('insights.js?v=20261212-insights-05','insights.js?v=20261127-insights-04').replace('insights.css?v=20261212-insights-05','insights.css?v=20261127-insights-04');assert normalized==before,'Index outside scoped Insights integration changed'
 results=[]
 async with async_playwright() as pw:
  browser=await pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
  for mode in ['weekly','monthly','yearly']:
   for release in [False,True]:
    for score in [False,True]:
     pair=[]
     for old in [True,False]:
      c=await browser.new_context();p=await c.new_page()
      async def route(r):
       name=r.request.url.split('/')[-1]
       if name=='':await r.fulfill(body='<html><meta charset="utf-8"><script src="insights.js"></script><script src="reports-model.js"></script><script src="reports-renderer.js"></script></html>',content_type='text/html');return
       f=ROOT/name;assert f.is_file(),name;await r.fulfill(body=baseline(name) if old and name!='tests/report-fixtures.js' else f.read_bytes(),content_type=mimetypes.guess_type(name)[0] or 'application/octet-stream')
      await c.route('**/*',route);await p.goto('https://png-regression.invalid/');await p.add_script_tag(content=(ROOT/'tests/report-fixtures.js').read_text())
      result=await p.evaluate('''async cfg=>{const rows=Array.from({length:14},(_,i)=>({entryId:'p-'+i,id:'',date:'2026-12-02',release:i%3===0?'2025':'2026',artist:i===1?'長いアーティスト Japanese / English':'Artist '+i,title:i===2?'マリアード・ベイビー':'Synthetic Album '+i,rating:i===13?'':String(10-i*.3),photo:syntheticCover(i%5)}));const model=MLAReportsModel.summarize(rows,MLAReportsModel.period(cfg.mode,'2026-12-02','2026-12-12'),{releaseOnly:cfg.release}),resources=MLAReportsRenderer.createResources();const start=performance.now(),out=await MLAReportsRenderer.render({model,score:cfg.score,resources,signal:new AbortController().signal,external:false});const ms=performance.now()-start,bytes=new Uint8Array(await out.blob.arrayBuffer());resources.dispose();let str='';for(const v of bytes)str+=String.fromCharCode(v);return {png:btoa(str),ms,trace:out.trace}}''',{'mode':mode,'release':release,'score':score})
      pair.append(result);await c.close()
     a,b=[Image.open(io.BytesIO(base64.b64decode(r['png']))).convert('RGBA') for r in pair];assert a.size==b.size and a.tobytes()==b.tobytes(),(mode,release,score)
     assert pair[0]['trace']==pair[1]['trace'];results.append({'mode':mode,'releaseOnly':release,'score':score,'pixelEqual':True,'size':a.size,'beforeMs':round(pair[0]['ms'],2),'afterMs':round(pair[1]['ms'],2)})
  await browser.close()
 (OUT/'reports-regression-results.json').write_text(json.dumps({'status':'passed','baseline':BASE,'pixelCases':results,'protectedHashes':hashes,'existingIndexCRUDAdapterUnchanged':True,'existingAggregationAndRankingFunctionsUnchanged':True,'realDevice':False},ensure_ascii=False,indent=2)+'\n');print('PASS',len(results),'PNG full-pixel comparisons;',len(protected),'protected files; unchanged CRUD/adapter/pure stats')
asyncio.run(main())
