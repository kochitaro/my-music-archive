"""Bounded Report pool: mocked images, consumer ownership, priority, LRU/byte limits."""
import asyncio,io,json,time,os
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit
from PIL import Image
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[1];OUT=Path(os.environ.get('MLA_REPORT_EVIDENCE_DIR',str(ROOT/'docs/reports-yearly')));OUT.mkdir(parents=True,exist_ok=True)
f=io.BytesIO();Image.new('RGB',(250,250),'#97c4ce').save(f,format='PNG');small=f.getvalue();f=io.BytesIO();Image.new('RGB',(2400,2400),'#e08aa1').save(f,format='PNG');large=f.getvalue()
async def main():
 requests=[];client=set();peak=0;errors=[];results=[]
 async with async_playwright() as pw:
  b=await pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);c=await b.new_context(service_workers='block');p=await c.new_page();p.on('pageerror',lambda e:errors.append(str(e)))
  def begin(r):
   nonlocal peak
   if '/images/' in r.url:client.add(r);peak=max(peak,len(client))
  def end(r):client.discard(r)
  p.on('request',begin);p.on('requestfinished',end);p.on('requestfailed',end)
  async def route(r):
   u=urlsplit(r.request.url)
   if u.netloc!='pool.invalid':raise AssertionError('Unexpected external request')
   if u.path.startswith('/images/'):
    name=u.path.split('/')[-1];requests.append({'name':name,'t':time.time()*1000});await asyncio.sleep(1.6 if name.startswith('slow') else .08)
    try:await r.fulfill(body=large if name=='large' else small,content_type='image/png',headers={'Access-Control-Allow-Origin':'*','Cache-Control':'no-store'})
    except Exception:pass
   elif u.path=='/reports-renderer.js':await r.fulfill(body=(ROOT/'reports-renderer.js').read_bytes(),content_type='text/javascript')
   else:await r.fulfill(body='<html><script src="reports-renderer.js"></script></html>',content_type='text/html')
  await c.route('**/*',route);await p.goto('https://pool.invalid/')
  data=await p.evaluate("""async()=>{window.pool=MLAReportsRenderer.createResources();window.url=n=>location.origin+'/images/'+n;await Promise.all(Array.from({length:8},(_,i)=>pool.image(url('parallel-'+i))));return pool.stats()}""");assert data['peakActive']==2;results.append({'case':'eight queued requests','stats':data})
  shared=await p.evaluate("""async()=>{const pg=new AbortController(),ui=new AbortController(),a=pool.acquire(url('shared'),pg.signal,true,3),b=pool.acquire(url('shared'),ui.signal,true,2);ui.abort();const uiResult=await b.promise,pgResult=await a.promise;return {uiNull:uiResult===null,pngWidth:pgResult.naturalWidth}}""");assert shared=={'uiNull':True,'pngWidth':250};assert Counter(r['name'] for r in requests)['shared']==1;results.append({'case':'UI cancellation retains PNG owner','value':shared})
  reverse=await p.evaluate("""async()=>{const pg=new AbortController(),ui=new AbortController(),a=pool.acquire(url('shared-reverse'),pg.signal,true,3),b=pool.acquire(url('shared-reverse'),ui.signal,true,2);pg.abort();return {pngNull:(await a.promise)===null,viewWidth:(await b.promise).naturalWidth}}""");assert reverse=={'pngNull':True,'viewWidth':250};results.append({'case':'PNG cancellation retains visible owner','value':reverse})
  dup=await p.evaluate("""async()=>{const [a,b]=await Promise.all([pool.image(url('duplicate')),pool.image(url('duplicate'))]);return a===b}""");assert dup and Counter(r['name'] for r in requests)['duplicate']==1;results.append({'case':'URL in-flight deduplication','sameImage':dup})
  priority=await p.evaluate("""async()=>{const slow=pool.acquire(url('slow-prefetch'),null,true,0);await new Promise(r=>setTimeout(r,40));const start=performance.now();await Promise.all([pool.image(url('visible-1'),null,true,2),pool.image(url('visible-2'),null,true,2),pool.image(url('visible-3'),null,true,2)]);const elapsed=performance.now()-start;slow.release();return {elapsed,stats:pool.stats()}}""");assert priority['elapsed']<1000;results.append({'case':'visible work bypasses slow prefetch','value':priority})
  cancel=await p.evaluate("""async()=>{const lease=pool.acquire(url('slow-cancel'));await new Promise(r=>setTimeout(r,30));lease.release();await lease.promise;await new Promise(r=>setTimeout(r,10));return {cacheAbsent:pool.peek(url('slow-cancel'))===undefined,stats:pool.stats()}}""");assert cancel['cacheAbsent'] and cancel['stats']['active']==0;results.append({'case':'cancellation is not a cached failure','value':cancel})
  lru=await p.evaluate("""async()=>{const r=MLAReportsRenderer.createResources();for(let i=0;i<10;i++)await r.image(url('lru-'+i));r.peek(url('lru-0'));await r.image(url('lru-10'));const before=performance.now(),a=await r.image(url('lru-0'));return {stats:r.stats(),cachedWidth:a.naturalWidth,ms:performance.now()-before}}""");assert Counter(r['name'] for r in requests)['lru-0']==1;assert lru['stats']['decodedCount']==10;results.append({'case':'LRU keeps recently viewed image unlike FIFO','value':lru})
  budget=await p.evaluate("""async()=>{const r=MLAReportsRenderer.createResources();await r.image(url('large'));const first=r.stats();for(let i=0;i<32;i++)await r.image(url('budget-'+i));const last=r.stats();r.dispose();return {first,last,disposed:r.stats()}}""");assert budget['first']['decodedBytes']==0 and budget['first']['thumbnailCount']==1;assert budget['last']['thumbnailCount']==24 and budget['last']['thumbnailBytes']==24*168*168*4;assert budget['last']['decodedBytes']<=16*1024*1024 and budget['disposed']['thumbnailCount']==budget['disposed']['pending']==0;results.append({'case':'decoded-byte and thumbnail budgets/disposal','value':budget})
  await p.wait_for_timeout(50);assert peak<=2,('client pending requests peak',peak);assert not errors,errors;await b.close()
 result={'status':'passed','cases':results,'clientCoverRequestPeak':peak,'requests':requests,'pageErrors':errors,'realDeviceAcceptance':False};(OUT/'resources-results.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'status':'passed','cases':len(results),'clientPeak':peak}))
asyncio.run(main())
