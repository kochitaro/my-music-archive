"""Read-only current-app observation. No application files are modified.
Synthetic CAA responses use async delays (never a blocking route handler).
Routing disables HTTP cache: wire counts here are intercepted requests, not real CAA traffic.
"""
import asyncio,base64,hashlib,io,json,mimetypes,time,sys,subprocess
from pathlib import Path
from urllib.parse import urlsplit
from PIL import Image
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).parent
MODE=sys.argv[1];OUT=OUT/MODE;OUT.mkdir(exist_ok=True)
ORIGIN='https://mylisteningarchive.com';CAA='https://coverartarchive.org/release-group/'
im=Image.new('RGB',(250,250));pix=im.load()
for y in range(250):
 for x in range(250):pix[x,y]=((x*3+y)%256,(x+y*2)%256,(x*2+y*3)%256)
f=io.BytesIO();im.save(f,format='PNG');PNG=f.getvalue();DATA='data:image/png;base64,'+base64.b64encode(PNG).decode()
(OUT/'synthetic-cover.png').write_bytes(PNG)
HOOK=r'''()=>{
 window.obs=[];const stamp=()=>performance.timeOrigin+performance.now();window.mark=(type,info={})=>obs.push({type,t:stamp(),...info});
 const desc=Object.getOwnPropertyDescriptor(HTMLImageElement.prototype,'src');Object.defineProperty(HTMLImageElement.prototype,'src',{configurable:desc.configurable,get:desc.get,set(value){const src=String(value);if(src.includes('synthetic-cover-')||src.startsWith('data:image/')){mark('imageStart',{src:src.startsWith('data:')?'data-cover':src});this.addEventListener('load',()=>mark('imageLoad',{src:src.startsWith('data:')?'data-cover':src}),{once:true});this.addEventListener('error',()=>mark('imageError',{src:src.startsWith('data:')?'data-cover':src}),{once:true})}desc.set.call(this,value)}});
 const io=window.IntersectionObserver;window.IntersectionObserver=function(callback,options){return new io((entries,observer)=>{for(const e of entries)if(e.target.classList.contains('report-cover'))mark('intersection',{id:e.target.parentElement.dataset.entryId,inside:e.isIntersecting});callback(entries,observer)},options)};
 const replace=Element.prototype.replaceChildren;Element.prototype.replaceChildren=function(...children){const start=stamp(),result=replace.apply(this,children);if(this.classList.contains('report-cover')&&children[0]?.tagName==='CANVAS'){const id=this.parentElement.dataset.entryId;mark('canvasInsert',{id});requestAnimationFrame(()=>mark('frameAfterInsert',{id}))}if(this.classList.contains('report-reading'))mark('readingInsert',{ms:stamp()-start});return result};
 const attr=Element.prototype.setAttribute;Element.prototype.setAttribute=function(k,v){const result=attr.call(this,k,v);if(this.classList.contains('report-stage')&&k==='aria-busy'&&v==='false')mark('reportReady');return result};
 const decode=HTMLImageElement.prototype.decode;HTMLImageElement.prototype.decode=async function(...args){if(this.src.startsWith('blob:')){mark('pngDecodeStart');const result=await decode.apply(this,args);mark('pngDecodeEnd');return result}return decode.apply(this,args)};
 const draw=CanvasRenderingContext2D.prototype.drawImage;CanvasRenderingContext2D.prototype.drawImage=function(...args){const start=stamp(),result=draw.apply(this,args);if(this.canvas.width===168&&this.canvas.height===168)mark('thumbDraw',{ms:stamp()-start});return result};
}'''
def summary(events,network):
 def span(a,b):
  x=next((e['t'] for e in events if e['type']==a),None);y=next((e['t'] for e in events if e['type']==b),None);return round(y-x,1) if x and y else None
 return {'PNGRenderMs':span('renderStart','renderEnd'),'openToReadyMs':span('open','reportReady'),'pngPreviewDecodeMs':span('pngDecodeStart','pngDecodeEnd'),'afterPreviewDecodeToReadyMs':span('pngDecodeEnd','reportReady'),'thumbnailDrawMsSum':round(sum(e['ms'] for e in events if e['type']=='thumbDraw'),2),'resourceCalls':len([e for e in events if e['type']=='resourceStart']),'imageAssignments':len([e for e in events if e['type']=='imageStart']),'mockRequests':len(network),'mockMaxActive':max([n['active'] for n in network] or [0])}
async def main():
 results=[]
 async with async_playwright() as pw:
  browser=await pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
  async def setup(kind='report',n=80,delay=0.25,slow=None,photo=False):
   c=await browser.new_context(viewport={'width':393,'height':852},service_workers='block');p=await c.new_page();network=[];active=0;unwanted=[];metrics={'active':set(),'peak':0,'completed':0,'failed':0}
   def begin(req):
    if 'coverartarchive.org' in req.url:metrics['active'].add(req._impl_obj._guid);metrics['peak']=max(metrics['peak'],len(metrics['active']))
   def end(req,failed=False):
    if 'coverartarchive.org' in req.url:metrics['active'].discard(req._impl_obj._guid);metrics['failed' if failed else 'completed']+=1
   p.on('request',begin);p.on('requestfinished',end);p.on('requestfailed',lambda req:end(req,True))
   async def route(r):
    nonlocal active
    u=urlsplit(r.request.url)
    if u.hostname=='coverartarchive.org':
     key=u.path.split('/')[-2];wait=slow.get(key,delay) if slow else delay;active+=1;record={'url':r.request.url,'id':key,'start':time.time()*1000,'configuredDelayMs':wait*1000,'active':active};network.append(record)
     try:await asyncio.sleep(wait);await r.fulfill(body=PNG,content_type='image/png',headers={'Access-Control-Allow-Origin':'*','Cache-Control':'no-store'});record['end']=time.time()*1000
     except Exception as e:record['routeEndError']=type(e).__name__
     finally:active-=1
     return
    if u.scheme+'://'+u.netloc!=ORIGIN:unwanted.append(r.request.url);await r.abort();return
    name=u.path.lstrip('/') or 'index.html'
    if name=='seed':await r.fulfill(body='<html></html>',content_type='text/html');return
    f=ROOT/name
    data=subprocess.check_output(['git','show','4946106:'+name],cwd=ROOT) if MODE=='before' else f.read_bytes()
    await r.fulfill(body=data,content_type=mimetypes.guess_type(name)[0] or 'application/octet-stream')
   await c.route('**/*',route);await c.add_init_script('('+HOOK+')()');await p.goto(ORIGIN+'/seed')
   records=[{'entryId':f'e{i:03d}','id':f'synthetic-cover-{i:03d}','title':f'Synthetic Album {i}','artist':f'Artist {i%12}','date':'2026-12-01','rating':'10','photo':DATA if photo else ''} for i in range(n)]
   seed=records if kind=='archive' else []
   await p.evaluate("([rows])=>{localStorage.setItem('my-music-archive-pilot-v03',JSON.stringify({version:3,listening:rows,collection:[],live:[]}));localStorage.setItem('umami.disabled','1')}",[seed])
   await p.goto(ORIGIN+'/');await p.evaluate('MLAReady');await p.evaluate("""()=>{window.pools=[];const create=MLAReportsRenderer.createResources;MLAReportsRenderer.createResources=()=>{const res=create();pools.push(res);if(res.acquire){const acquire=res.acquire;res.acquire=function(src,...args){mark('resourceStart',{src});const lease=acquire.call(this,src,...args);lease.promise.then(img=>mark('resourceEnd',{src,ok:!!img}));return lease}}else{const image=res.image;res.image=async function(src,...args){mark('resourceStart',{src});const result=await image.call(this,src,...args);mark('resourceEnd',{src,ok:!!result});return result}}return res};const render=MLAReportsRenderer.render;MLAReportsRenderer.render=async function(opts){mark('renderStart');const result=await render(opts);mark('renderEnd');return result}}""")
   return c,p,records,network,unwanted,metrics
  async def open_report(p,records):
   await p.evaluate("rows=>{window.fixtureRows=rows;mark('open');MLAReports.open({mode:'monthly',getRecords:()=>fixtureRows,getLanguage:()=> 'ja'})}",records);await p.wait_for_function("obs.some(e=>e.type==='reportReady')",timeout=45000)
  async def jump(p,index,label):
   return await p.evaluate("""([index,label])=>{const dialog=document.querySelector('.report-dialog'),header=document.querySelector('.report-heading'),cover=document.querySelectorAll('.report-cover')[index];dialog.scrollTop+=cover.getBoundingClientRect().top-header.getBoundingClientRect().bottom-16;mark(label);const bottom=dialog.getBoundingClientRect().bottom,top=header.getBoundingClientRect().bottom;return {t:obs.at(-1).t,ids:[...document.querySelectorAll('.report-cover')].filter(e=>{const r=e.getBoundingClientRect();return r.top>=top&&r.bottom<=bottom}).map(e=>e.parentElement.dataset.entryId)}}""",[index,label])
  async def await_paints(p,ids):
   await p.wait_for_function("ids=>ids.every(id=>document.querySelector('[data-entry-id='+id+'] .report-cover canvas'))",arg=ids,timeout=14000)
  # Fixed latency isolates the app's own queue from CAA or radio variations.
  for delay in [0.25]:
   c,p,rows,net,unknown,metrics=await setup(delay=delay);await open_report(p,rows);point=await jump(p,8,'scrollTarget');await await_paints(p,point['ids']);snapshot=await p.evaluate("()=>{const value={events:obs.slice(),stats:pools.at(-1).stats?.()};document.querySelector('.report-close')?.click();return value}");events=snapshot['events'];await p.wait_for_timeout(30);out=summary(events,net);out.update(poolStats=snapshot.get('stats'),clientPeak=metrics['peak'],completed=metrics['completed'],failed=metrics['failed']);out.update(name=f'report-{int(delay*1000)}ms',visible=point['ids'],visiblePaintWaitMs={id:round(next(e['t'] for e in events if e['type']=='canvasInsert' and e['id']==id and e['t']>=point['t'])-point['t'],1) for id in point['ids']});results.append(out);(OUT/(out['name']+'.json')).write_text(json.dumps({'summary':out,'events':events,'network':net,'unexpected':unknown},indent=2));print(out,flush=True);await c.close()
  # A single slow off-screen request holds up even PNG-warmed top covers.
  for target,label,slow_delay in [(20,'new-visible-behind-slow',1.6),(0,'warm-covers-behind-slow',1.6),(20,'timeout-head-of-line',8.0)]:
   c,p,rows,net,unknown,metrics=await setup(delay=.05,slow={'synthetic-cover-005':slow_delay});await open_report(p,rows);await jump(p,5,'startSlow');await p.wait_for_function("obs.some(e=>e.type==='resourceStart'&&e.src.includes('synthetic-cover-005/'))");await p.wait_for_timeout(100);point=await jump(p,target,'scrollTarget');await await_paints(p,point['ids']);snapshot=await p.evaluate("()=>{const value={events:obs.slice(),stats:pools.at(-1).stats?.()};document.querySelector('.report-close')?.click();return value}");events=snapshot['events'];await p.wait_for_timeout(30);waits={}
   for id in point['ids']:
    hits=[e['t'] for e in events if e['type']=='canvasInsert' and e['id']==id and e['t']>=point['t']];waits[id]=round(min(hits)-point['t'],1) if hits else 0
   out=summary(events,net);out.update(poolStats=snapshot.get('stats'),clientPeak=metrics['peak'],completed=metrics['completed'],failed=metrics['failed']);out.update(name=label,slowConfiguredMs=slow_delay*1000,visiblePaintWaitMs=waits);results.append(out);(OUT/(label+'.json')).write_text(json.dumps({'summary':out,'events':events,'network':net,'unexpected':unknown},indent=2));print(out,flush=True);await c.close()
  await browser.close()
 (OUT/'summary.json').write_text(json.dumps({'mode':MODE,'results':results},indent=2))
asyncio.run(main())
