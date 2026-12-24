"""Headless local-only targeted UI/traffic checks. No public preview/API calls."""
import asyncio, base64, hashlib, json, mimetypes, subprocess, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs
from playwright.async_api import async_playwright

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs/mb-search-01/evidence'
BASELINE_HTML=subprocess.check_output(['git','show','b7c9dca:index.html'],cwd=ROOT)
BASELINE_JS=(ROOT/'tests/fixtures/mb-search-production.js').read_bytes()
KEY='mla:musicbrainz:traffic:v1'
class Handler(BaseHTTPRequestHandler):
 def log_message(self,*args): pass
 def do_GET(self):
  path=urlparse(self.path).path
  variant='before' if path.startswith('/before/') else 'after'
  name=path.split('/',2)[-1] if path.startswith(('/before/','/after/')) else path.lstrip('/')
  if name=='probe':
   body=b'<!doctype html><script src="search.js"></script>';kind='text/html'
  elif not name or name=='index.html':
   body=BASELINE_HTML if variant=='before' else (ROOT/'index.html').read_bytes();kind='text/html'
  elif name=='search.js':
   body=BASELINE_JS if variant=='before' else (ROOT/'search.js').read_bytes();kind='text/javascript'
  else:
   p=ROOT/name
   if not p.is_file() or ROOT not in p.resolve().parents:self.send_error(404);return
   body=p.read_bytes();kind=mimetypes.guess_type(name)[0] or 'application/octet-stream'
  self.send_response(200);self.send_header('Content-Type',kind);self.end_headers();self.wfile.write(body)

ROWS=[dict(id='rg-'+str(i),title='Fixture '+str(i),**{'primary-type':['Album','EP','Single'][i%3],
 'first-release-date':['2026','2026-01','2026-01-01','1980',''][i%5],
 'artist-credit':[dict(name='Twin')]}) for i in range(135)]
PNG=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aNioAAAAASUVORK5CYII=')
async def run():
 OUT.mkdir(parents=True,exist_ok=True)
 server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
 threading.Thread(target=server.serve_forever,daemon=True).start()
 base='http://127.0.0.1:'+str(server.server_port)
 results=[];errors=[];external=[]
 async with async_playwright() as pw:
  browser=await pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
  async def context(lang='en'):
   ctx=await browser.new_context(viewport=dict(width=390,height=844))
   await ctx.add_init_script("localStorage.setItem('mma-ui-language',"+json.dumps(lang)+");")
   await ctx.add_init_script("""(()=>{const native=window.fetch;window.mbStarts=[];window.fetch=(...a)=>{
    if(String(a[0]).includes('musicbrainz.org'))mbStarts.push(performance.timeOrigin+performance.now());
    return native(...a).then(r=>{const json=r.json.bind(r);r.json=async()=>{const d=await json();window.mbDataAt=performance.now();return d};return r})}})()""")
   state=dict(mode='ok',calls=[],counter=0)
   async def route(r):
    u=urlparse(r.request.url)
    if u.hostname=='127.0.0.1':await r.continue_();return
    external.append(u.hostname)
    if u.hostname=='coverartarchive.org':
     await r.fulfill(body=PNG,content_type='image/png');return
    if u.hostname!='musicbrainz.org':await r.abort();return
    if r.request.method=='OPTIONS':
     await r.fulfill(status=200,headers={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Methods':'GET, OPTIONS','Access-Control-Allow-Headers':'User-Agent, Accept'});return
    state['counter']+=1;n=state['counter'];mode=state['mode']
    state['calls'].append(dict(at=time.monotonic(),url=r.request.url,mode=mode))
    if mode=='late503' and n==1:
     await asyncio.sleep(3)
     await r.fulfill(status=503,headers={'Retry-After':'4','Access-Control-Allow-Origin':'*','Access-Control-Expose-Headers':'Retry-After'},json={});return
    if mode=='retry503' and n==1:
     await r.fulfill(status=503,headers={'Retry-After':'4','Access-Control-Allow-Origin':'*','Access-Control-Expose-Headers':'Retry-After'},json={});return
    if mode=='fail400':await r.fulfill(status=400,json={});return
    await asyncio.sleep(.25)
    q=parse_qs(u.query)
    if '/artist/' in u.path:data={'artists':[dict(id='a',name='Twin',aliases=[])]}
    else:
     off=int(q.get('offset',['0'])[0]);data={'count':len(ROWS),'release-group-count':len(ROWS),'release-groups':ROWS[off:off+100]}
    await r.fulfill(json=data)
   await ctx.route('**/*',route)
   return ctx,state
  for lang in ['ja','en']:
   for phase in ['before','after']:
    ctx,state=await context(lang);p=await ctx.new_page();p.on('pageerror',lambda e:errors.append(str(e)))
    await p.goto(base+'/'+phase+'/')
    await p.wait_for_function("typeof MMASearch==='object' && !document.querySelector('#loading-screen')")
    for mode in ['title','artist']:
     for warm in [False,True]:
      await p.locator('[data-search-mode='+mode+']').click();await p.locator('#query').fill('Twin')
      before=len(state['calls'])
      await p.evaluate("""()=>{window.mbStart=performance.now();window.mbFirst=null;window.mbDataAt=null;
       const obs=new MutationObserver(()=>{const b=document.querySelector('#results .result button:not(:disabled)');
       if(b&&mbFirst===null)requestAnimationFrame(()=>requestAnimationFrame(()=>{if(mbFirst===null)mbFirst=performance.now()-mbStart;obs.disconnect()}))});
       obs.observe(document.querySelector('#results'),{childList:true,subtree:true});document.querySelector('#search-form').requestSubmit()}""")
      await p.wait_for_function("window.mbFirst!==null && document.querySelectorAll('#results .result').length===30",timeout=25000)
      first=await p.evaluate('mbFirst')
      full=await p.evaluate('mbDataAt===null?null:mbDataAt-mbStart')
      await p.wait_for_function("""[...document.querySelectorAll('#results img')].filter(i=>{const r=i.getBoundingClientRect();return r.top<innerHeight&&r.bottom>0}).every(i=>i.complete&&i.naturalWidth>0)""")
      art=await p.evaluate('performance.now()-mbStart')
      results.append(dict(kind='UI timing',phase=phase,lang=lang,mode=mode,warm=warm,firstUsableMs=first,fullCatalogDataMs=full if mode=='artist' else None,visibleViewportImagesCompleteMs=art,calls=len(state['calls'])-before))
      if not warm and mode=='artist':
       await p.screenshot(path=str(OUT/(phase+'-'+lang+'-results.png')))
      # Full identity/order comparison at each next 30-card step.
      if mode=='artist' and not warm:
       expected=await p.evaluate("MMASearch.unique("+json.dumps(ROWS)+").sort(MMASearch.sort).map(r=>r.id)")
       for k in [30,60,90,120,135]:
        if k>30:await p.locator('#more-results').click()
        await p.wait_for_function('(k)=>document.querySelectorAll("#results .result").length===k',arg=min(k,135))
        names=await p.locator('#results .result .title').all_text_contents()
        assert names==['Fixture '+i.split('-')[1] for i in expected[:k]]
    assert not errors,errors
    await ctx.close()
  # Real browser: cancellation during a slow request must not cancel its headers.
  ctx,state=await context();state['mode']='late503';p=await ctx.new_page();p.on('pageerror',lambda e:errors.append(str(e)))
  await p.goto(base+'/after/');await p.locator('[data-search-mode=title]').click();await p.locator('#query').fill('Old')
  await p.locator('#search-btn').click()
  await p.wait_for_function("document.querySelector('#status').textContent.includes('Waiting for MusicBrainz')")
  await p.screenshot(path=str(OUT/'after-en-response.png'))
  await p.locator('#cancel-search').click();assert await p.locator('#cancel-search').is_hidden()
  assert await p.locator('#status').inner_text()=='Search cancelled.'
  await p.screenshot(path=str(OUT/'after-en-cancelled.png'))
  await p.locator('#query').fill('New');await p.locator('#search-btn').click()
  await p.wait_for_function("document.querySelector('#status').textContent.includes('request limit')",timeout=6000)
  await p.screenshot(path=str(OUT/'after-en-limited.png'))
  await p.set_viewport_size(dict(width=320,height=844))
  assert await p.evaluate('document.documentElement.scrollWidth<=innerWidth')
  await p.screenshot(path=str(OUT/'after-en-limited-320.png'))
  await p.set_viewport_size(dict(width=390,height=844))
  await p.wait_for_function("document.querySelectorAll('#results .result').length===30",timeout=15000)
  delta=state['calls'][1]['at']-state['calls'][0]['at'];assert delta>=7,delta
  results.append(dict(kind='cancel inflight, late Retry-After',nextRequestSeconds=delta,minimumSeconds=7))
  await ctx.close()
  # Native Web Locks in two documents, shared cooldown, no interval shortening.
  ctx,state=await context();a=await ctx.new_page();b=await ctx.new_page()
  await a.goto(base+'/after/probe');await b.goto(base+'/after/probe')
  await asyncio.gather(a.evaluate("MMASearch.request('https://musicbrainz.org/ws/2/release-group/?x=a')"),b.evaluate("MMASearch.request('https://musicbrainz.org/ws/2/release-group/?x=b')"))
  delta=state['calls'][1]['at']-state['calls'][0]['at'];assert delta>=1.24,delta
  # Route arrival timestamps can jitter; the invariant is the Fetch invocation.
  starts=sorted(await a.evaluate('mbStarts')+await b.evaluate('mbStarts'))
  assert starts[1]-starts[0]>=1250,starts
  results.append(dict(kind='native two document serialization',observedRouteSeconds=delta,fetchIntervalMs=starts[1]-starts[0]))
  await ctx.close()
  # Known forward jump: same lock/schema as a concurrently open old client.
  ctx,state=await context();a=await ctx.new_page();b=await ctx.new_page()
  await a.goto(base+'/after/probe');await b.goto(base+'/before/probe')
  await a.evaluate("MMASearch.request('https://musicbrainz.org/ws/2/release-group/?x=warm')")
  for p in [a,b]:await p.evaluate("()=>{const native=Date.now;Date.now=()=>native()+60000}")
  stopped=await b.evaluate("MMASearch.request('https://musicbrainz.org/ws/2/release-group/?x=old').then(()=>null,e=>e.searchCode)")
  assert stopped=='clock'
  await a.evaluate("MMASearch.request('https://musicbrainz.org/ws/2/release-group/?x=recovered')")
  delta=state['calls'][1]['at']-state['calls'][0]['at'];assert delta>=1.24
  st=await a.evaluate("JSON.parse(localStorage.getItem("+json.dumps(KEY)+"))")
  assert sorted(st)==['cooldownUntil','lastStartAt','version'] and st['cooldownUntil'] is not None
  results.append(dict(kind='safe clock recovery, old client retained',oldStopped=stopped,observedRouteSeconds=delta,schema=sorted(st)))
  await ctx.close()
  # Error classification and JP text, no broad app regression suite.
  ctx,state=await context('ja');state['mode']='fail400';p=await ctx.new_page()
  await p.goto(base+'/after/');await p.locator('[data-search-mode=title]').click();await p.locator('#query').fill('Error');await p.locator('#search-btn').click()
  await p.wait_for_function("document.querySelector('#status').textContent.includes('完了できません')")
  await p.screenshot(path=str(OUT/'after-ja-error.png'));results.append(dict(kind='JP HTTP failure',text=await p.locator('#status').inner_text()))
  await ctx.close()
  await browser.close()
 server.shutdown()
 assert not errors,errors
 (OUT/'browser-results.json').write_text(json.dumps(dict(environment='Headless Chromium, 390x844, local HTTP and intercepted synthetic API/CAA',searchSHA256=hashlib.sha256((ROOT/'search.js').read_bytes()).hexdigest(),indexSHA256=hashlib.sha256((ROOT/'index.html').read_bytes()).hexdigest(),results=results,JS_errors=errors,externalRequestsIntercepted=True),ensure_ascii=False,indent=2))
 print(json.dumps(results,ensure_ascii=False))
if __name__=='__main__':asyncio.run(run())
