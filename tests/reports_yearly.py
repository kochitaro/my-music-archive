"""Synthetic Yearly acceptance and bounded performance observations; no live external requests."""
import asyncio,base64,io,json,mimetypes,time,sys,os
from pathlib import Path
from urllib.parse import urlsplit
from datetime import datetime,timezone
from PIL import Image
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[1];OUT=Path(os.environ.get('MLA_REPORT_EVIDENCE_DIR',str(ROOT/'docs/reports-detail-final')));OUT.mkdir(exist_ok=True)
ORIGIN='https://yearly-test.invalid';source=(ROOT/'reports.js').read_text().replace('url=nextURL;prepared=result.file;','window.latest={file:result.file,model,snapshot,trace:result.trace};url=nextURL;prepared=result.file;')
f=io.BytesIO();Image.new('RGB',(250,250),'#97c4ce').save(f,format='PNG');COVER=f.getvalue()
results=[];errors=[];unexpected=[];performance=[]
async def main():
 async with async_playwright() as pw:
  browser=await pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
  async def setup(n=67,lang='ja',width=393,network=False,delay=.025,zone='UTC'):
   c=await browser.new_context(viewport={'width':width,'height':852},timezone_id=zone,has_touch=width<600,service_workers='block');p=await c.new_page();requests=[];pending=set();peak=0
   def begin(r):
    nonlocal peak
    if 'coverartarchive.org' in r.url:pending.add(r);peak=max(peak,len(pending))
   def end(r):pending.discard(r)
   p.on('request',begin);p.on('requestfinished',end);p.on('requestfailed',end);p.on('pageerror',lambda e:errors.append(str(e)))
   async def route(r):
    u=urlsplit(r.request.url)
    if u.hostname=='coverartarchive.org':
     requests.append(r.request.url);await asyncio.sleep(delay)
     try:await r.fulfill(body=COVER,content_type='image/png',headers={'Access-Control-Allow-Origin':'*','Cache-Control':'no-store'})
     except Exception:pass
     return
    if u.netloc!='yearly-test.invalid':unexpected.append(r.request.url);await r.abort();return
    name=u.path.lstrip('/') or 'index.html';f=ROOT/name;await r.fulfill(body=source if name=='reports.js' else f.read_bytes(),content_type=mimetypes.guess_type(name)[0] or 'application/octet-stream')
   await c.route('**/*',route);await p.clock.set_fixed_time(datetime(2026,12,11,12,tzinfo=timezone.utc));await p.goto(ORIGIN+'/');await p.evaluate('MLAReady');await p.add_script_tag(content=(ROOT/'tests/report-fixtures.js').read_text())
   await p.evaluate("""([n,lang,network])=>{document.getElementById('ui-language').value=lang;document.getElementById('ui-language').dispatchEvent(new Event('change'));const covers=Array.from({length:5},(_,i)=>syntheticCover(i));window.makeRows=n=>Array.from({length:n},(_,i)=>({entryId:'year-'+i,id:network?'synthetic-'+i:'',title:['静かな軌道','Across the Pale Horizon','記憶の風景','夜明けのかけら','The Shape of Silence'][i%5]+' '+(i+1),artist:['架空の演奏家','Imaginary Ensemble','Northern Trio'][i%3],date:'2026-'+String(i%12+1).padStart(2,'0')+'-01',release:i%3===0?'2025':'2026',rating:i===n-1?'10':i%17===0?'':String((i%10)),photo:network?'':covers[i%5]}));window.rows=makeRows(n);window.generations=[];window.pools=[];window.drawn=[];window.calls=[];const create=MLAReportsRenderer.createResources,render=MLAReportsRenderer.render;MLAReportsRenderer.createResources=()=>{const r=create();pools.push(r);return r};MLAReportsRenderer.render=async opts=>{window.drawn=[];const start=performance.now();const result=await render(opts);generations.push({mode:opts.model.range.mode,ms:performance.now()-start,bytes:result.file.size,top:opts.model.top.length,score:opts.score,poolAtPNG:opts.resources.stats()});return result};const fill=CanvasRenderingContext2D.prototype.fillText;CanvasRenderingContext2D.prototype.fillText=function(text,x,y,...rest){if(this.canvas.width===1080&&[1350,1512].includes(this.canvas.height))drawn.push({text:String(text),x,y,width:this.measureText(text).width,color:this.fillStyle,font:this.font,ascent:this.measureText(text).actualBoundingBoxAscent,descent:this.measureText(text).actualBoundingBoxDescent});return fill.call(this,text,x,y,...rest)};Object.defineProperty(navigator,'canShare',{configurable:true,value:()=>true});Object.defineProperty(navigator,'share',{configurable:true,value:({files})=>{calls.push({file:files[0],active:navigator.userActivation.isActive});return Promise.resolve()}})}""",[n,lang,network])
   return c,p,requests,lambda:peak
  async def ready(p):await p.wait_for_function("document.querySelector('.report-share')&&!document.querySelector('.report-share').disabled");await p.wait_for_timeout(30)
  async def open_report(p,mode='yearly'):
   start=time.perf_counter();await p.evaluate("mode=>MLAReports.open({mode,getRecords:()=>rows,getLanguage:()=>document.getElementById('ui-language').value})",mode);await ready(p);return (time.perf_counter()-start)*1000
  async def png(p,name):
   raw=base64.b64decode(await p.evaluate("async()=>{let s='';for(const b of new Uint8Array(await latest.file.arrayBuffer()))s+=String.fromCharCode(b);return btoa(s)}"));assert Image.open(io.BytesIO(raw)).size==((1080,1512) if await p.evaluate('latest.model.range.mode')=='yearly' else (1080,1350));(OUT/name).write_bytes(raw)
  async def check(p):
   model=await p.evaluate('latest.model');visible=await p.locator('.report-album').count();ids=await p.locator('.report-album').evaluate_all('(nodes)=>nodes.map(n=>n.dataset.entryId)');assert ids==[r['record']['entryId'] for r in model['rows'][:visible]]
   assert await p.locator('.report-metrics dd').all_text_contents()==[str(model['total']),str(model['artists'])];assert await p.locator('.report-top-albums h3').inner_text()==model['topTitle']
   trace=await p.evaluate('latest.trace.cards');assert len(trace)==len(model['top'])<=10
   for card in trace:
    assert card['x']>=47 and card['x']+card['size']<=1033 and card['artistEnd']<1440,card
    assert card['titleEnd']<card['artistY'];assert card['scoreY'] is None or card['artistEnd']<card['scoreY']
   for text in await p.evaluate('drawn'):assert text['x']>=0 and text['x']+text['width']<=1081 and text['y']<1512,text
   if model['range']['mode']=='yearly':
    trace=await p.evaluate('latest.trace');assert trace['imageSize']==[1080,1512] and trace['summaryVisible']==(not model['releaseOnly'])
    assert await p.locator('.report-preview').get_attribute('width')=='1080' and await p.locator('.report-preview').get_attribute('height')=='1512'
    box=await p.locator('.report-preview').bounding_box();assert abs(box['width']/box['height']-5/7)<.002
    drawn=await p.evaluate('drawn');texts=[t['text'] for t in drawn];assert 'In Progress' not in texts and model['range']['start']+' — '+model['range']['last'] not in texts
    assert ('Albums' in texts)==(not model['releaseOnly']) and ('Artists' in texts)==(not model['releaseOnly'])
    assert (('AOTY '+str(model['releaseYear'])) in texts)==model['releaseOnly'] and ('Yearly Listening Report' in texts)==(not model['releaseOnly'])
    assert any(t.startswith('Top Albums') for t in texts)==(not model['releaseOnly'])
    if not model['releaseOnly']:assert str(model['releaseYear']) in texts
    assert [t['text'] for t in drawn if t['color'].lower()=='#97c4ce']==[str(i+1) for i in range(len(model['top']))]
    groups=max((card['group'] for card in trace['cards']),default=-1)+1;assert len(trace['rowRules'])==max(0,groups-1)
    for i,(card,row) in enumerate(zip(trace['cards'],model['top'])):
     assert card['rank']==i+1 and card['rankingRank']==row['rank'] and card['rankX']==card['x'] and card['rankY']+4<card['y'];assert card['rankSize']==(32 if card['group']==0 else 24)
     assert card['artistY']==card['titleEnd']+card['artistSize']+2
     if len(card['titleRows'])==1:assert len(card['artistRows'])<=2
    for group in range(groups):assert len({card['scoreY'] for card in trace['cards'] if card['group']==group})==1
    for rule in trace['rowRules']:
     before=[c for c in trace['cards'] if c['group']==rule['afterGroup']];after=[c for c in trace['cards'] if c['group']==rule['afterGroup']+1]
     assert max(c['scoreY']+c['starSize']+5 if c['scoreY'] is not None else c['artistEnd']+8 for c in before)<rule['y']
     assert min(c['rankY']-c['rankSize'] for c in after)>rule['y']
    if len(trace['cards'])==10:
     assert [c['size'] for c in trace['cards']]==([296,296,296,240,240,240,212,212,212,212] if model['releaseOnly'] else [280,256,256,216,216,216,192,192,192,192])
   assert await p.locator('.report-dialog').evaluate('(e)=>e.scrollWidth<=e.clientWidth')
   assert await p.evaluate("async()=>{const a=new Uint8Array(await latest.file.arrayBuffer()),b=new Uint8Array(await(await fetch(document.querySelector('.report-preview').src)).arrayBuffer());return a.length===b.length&&a.every((x,i)=>x===b[i])}")
   return model
  if '--performance-only' not in sys.argv:
   # Actual entry and tabs: no wrapping, equal widths, both languages/phone widths.
   for lang,width in [('ja',320),('ja',393),('en',393),('en',1280)]:
    c,p,_,_=await setup(lang=lang,width=width);buttons=p.locator('#listening-report-actions .report-entry button');assert await buttons.all_text_contents()==['Weekly','Monthly','Yearly']
    boxes=[await buttons.nth(i).bounding_box() for i in range(3)];assert max(x['width'] for x in boxes)-min(x['width'] for x in boxes)<1;assert max(x['y'] for x in boxes)-min(x['y'] for x in boxes)<1
    assert await buttons.evaluate_all("ns=>ns.every(n=>n.scrollWidth<=n.clientWidth&&getComputedStyle(n).whiteSpace==='nowrap'&&parseFloat(getComputedStyle(n).fontSize)>=14)")
    await buttons.last.scroll_into_view_if_needed()
    if lang=='ja' and width==393:await p.screenshot(path=str(OUT/'archive-three-buttons.png'))
    for i,mode in enumerate(['weekly','monthly','yearly']):
     await buttons.nth(i).click();await ready(p);assert await p.evaluate('latest.model.range.mode')==mode;assert await p.locator('.report-modes button').all_text_contents()==['Weekly','Monthly','Yearly'];assert await p.locator('.report-modes button').evaluate_all("ns=>ns.every(n=>n.scrollWidth<=n.clientWidth&&getComputedStyle(n).whiteSpace==='nowrap')");await p.locator('.report-close').click()
    await c.close()
   results.append('three equal one-line entry/tabs in ja/en and 320/393/1280px; direct modes')
   # Annual paging, reset/retain rules, filter, year picker, share/cancel.
   for lang,width in [('ja',393),('en',1280)]:
    c,p,_,_=await setup(n=67,lang=lang,width=width);await open_report(p);m=await check(p);assert m['total']==67 and len(m['top'])==10 and await p.locator('.report-album').count()==30;assert m['top'][0]['record']['entryId']=='year-66'
    assert await p.locator('.report-period-picker').input_value()=='2026';assert await p.locator('.report-period-controls button').last.is_disabled();assert await p.evaluate("drawn.some(t=>t.text==='Yearly Listening Report')&&drawn.some(t=>t.text==='2026')&&!drawn.some(t=>t.text==='In Progress')")
    if lang=='ja':await p.screenshot(path=str(OUT/'yearly-reading.png'));await png(p,'aoty-off.png')
    else:await p.screenshot(path=str(OUT/'yearly-reading-en.png'))
    await p.locator('.report-more').scroll_into_view_if_needed()
    if lang=='ja':await p.screenshot(path=str(OUT/'yearly-show-more.png'))
    await p.evaluate('window.beforeMoreFile=latest.file;window.beforeMoreURL=document.querySelector(".report-preview").src;window.beforeMoreGenerations=generations.length');await p.locator('.report-more').click();assert await p.locator('.report-album').count()==60;assert await p.evaluate('latest.file===beforeMoreFile&&generations.length===beforeMoreGenerations&&document.querySelector(".report-preview").src===beforeMoreURL')
    if lang=='ja':await p.locator('.report-album').nth(30).scroll_into_view_if_needed();await p.screenshot(path=str(OUT/'yearly-added-thirty.png'))
    await p.locator('#report-score').uncheck();assert await p.locator('.report-share').is_disabled();await ready(p);assert await p.locator('.report-album').count()==60 and not await p.locator('.report-rating').count();await check(p)
    if lang=='ja':await png(p,'aoty-score-off.png')
    await p.locator('.report-more').click();assert await p.locator('.report-album').count()==67;assert await p.locator('.report-more').is_hidden()
    await p.locator('#report-release-only').check();await ready(p);m=await check(p);assert m['total']==44 and await p.locator('.report-album').count()==30;await p.locator('#report-score').check();await ready(p);assert await p.locator('.report-album').count()==30
    if lang=='ja':await png(p,'aoty-filtered.png')
    await p.locator('.report-more').click();assert await p.locator('.report-album').count()==44
    await p.locator('.report-period-controls button').first.click();await ready(p);assert await p.locator('.report-period-picker').input_value()=='2025' and await p.locator('.report-album').count()==0;assert '2025' in await p.locator('.report-preferences label').nth(1).inner_text();assert not (await p.evaluate('latest.model'))['range']['ongoing']
    await p.locator('.report-period-controls button').last.click();await ready(p);assert await p.locator('.report-album').count()==30
    picker=p.locator('.report-period-picker');await picker.fill('2027');await picker.dispatch_event('change');assert await picker.input_value()=='2026';await picker.fill('2024');await picker.dispatch_event('change');await ready(p);assert (await p.evaluate('latest.model.range'))['last']=='2024-12-31'
    await picker.fill('2026');await picker.dispatch_event('change');await ready(p);await p.locator('.report-more').click();assert await p.locator('.report-album').count()==44
    await p.locator('.report-modes button').first.click();await ready(p);await p.locator('.report-modes button').last.click();await ready(p);assert await p.locator('.report-album').count()==30
    await p.locator('.report-close').click();await open_report(p);assert await p.locator('.report-album').count()==30 and await p.locator('#report-release-only').is_checked()
    await p.evaluate("window.kept=latest.file;Object.defineProperty(navigator,'share',{configurable:true,value:()=>Promise.reject(new DOMException('cancel','AbortError'))})");await p.locator('.report-share').click();await ready(p);assert await p.locator('.report-status').is_hidden() and await p.evaluate('latest.file===kept')
    await p.evaluate("Object.defineProperty(navigator,'share',{configurable:true,value:({files})=>{calls.push({file:files[0],active:navigator.userActivation.isActive});return Promise.resolve()}})");await p.locator('.report-share').click();await ready(p);assert await p.evaluate('calls.at(-1).file===kept&&calls.at(-1).active');await p.evaluate("Object.defineProperty(navigator,'canShare',{configurable:true,value:()=>false})");await p.locator('.report-share').click();assert await p.locator('.report-preview').is_visible() and not await p.locator('.report-status').is_hidden()
    await p.locator('.report-close').click();await c.close()
   results.append('year selection/future limit, 30+30+remaining, score retains/filter resets, mode/reopen resets, shared PNG identity/cancel/fallback in ja/en')
   # Boundary counts and every PNG size, including long metadata and image failure.
   c,p,_,_=await setup(n=0)
   for n in [0,29,30,31,60,61]:
    await p.evaluate('n=>rows=makeRows(n)',n);await open_report(p);assert await p.locator('.report-album').count()==min(n,30);shown=min(n,30)
    while shown<n:await p.locator('.report-more').click();shown=min(n,shown+30);assert await p.locator('.report-album').count()==shown
    assert await p.locator('.report-more').is_hidden();await p.locator('.report-close').click()
   for n in range(12):
    await p.evaluate("n=>{rows=makeRows(n).map((r,i)=>({...r,rating:String(10-i*.4)}))}",n);await open_report(p)
    if not await p.locator('#report-score').is_checked():await p.locator('#report-score').check();await ready(p)
    m=await check(p);cards=await p.evaluate('latest.trace.cards');assert len(cards)==min(n,10)
    if n==10:
     assert [c['group'] for c in cards]==[0,0,0,1,1,1,2,2,2,2];assert cards[0]['x']<cards[1]['x']<cards[2]['x'];assert (cards[0]['size']==cards[1]['size'] if m['releaseOnly'] else cards[0]['size']>cards[1]['size']) and cards[1]['size']==cards[2]['size']>cards[3]['size']==cards[4]['size']==cards[5]['size']>cards[6]['size']==cards[7]['size']==cards[8]['size']==cards[9]['size']
     await png(p,'aoty-ten.png')
    if n in [0,1,2,4,6,8]:await png(p,'aoty-count'+str(n)+'.png')
    await p.locator('#report-score').uncheck();await ready(p);assert all(c['scoreY'] is None for c in await p.evaluate('latest.trace.cards'));await check(p);await p.locator('.report-close').click()
   await p.evaluate("()=>{rows=makeRows(12).map((r,i)=>({...r,rating:'8.6',title:'長い作品名：音楽と記憶の季節 / A Very Long Album Title '.repeat(4),artist:'The Imaginary Ensemble and 長いアーティスト名'.repeat(4),photo:i===0?'data:image/png;base64,invalid':r.photo}));}");await open_report(p);await p.locator('#report-score').check();await ready(p);await check(p);await png(p,'aoty-long.png');assert await p.evaluate('latest.model.top.every(r=>r.rank===1)')
   await p.locator('.report-close').click();await p.evaluate("()=>rows=makeRows(35).map((r,i)=>({...r,rating:i===34?'0':''}))");await open_report(p);m=await check(p);assert len(m['top'])==1 and m['top'][0]['score']==0 and m['rows'][-1]['score'] is None;await p.locator('.report-close').click();await p.evaluate("()=>rows=makeRows(35).map(r=>({...r,rating:''}))");await open_report(p);m=await check(p);assert m['total']==35 and not m['top'] and await p.locator('.report-album').count()==30;await p.locator('.report-more').click();assert await p.locator('.report-album').count()==35;await p.locator('.report-close').click();await c.close()
   results.append('paging counts 0/29/30/31/60/61; PNG rated counts 0..11, 3/3/4 geometry, score both ways, long Japanese/English, failed image, ties/unrated/zero')
   # Operator review samples: same 14 synthetic records, unique ranked top10, both filter states.
   c,p,_,_=await setup(n=14)
   await p.evaluate("()=>{const titles=['静かな軌道','Across the Pale Horizon','記憶の風景','夜明けのかけら','The Shape of Silence','Echoes at Dawn','光と影の間','Letters to Winter','An Open Window','旅の続き'];const artists=['架空の演奏家','Imaginary Ensemble','Northern Trio','海辺の楽団','Paper Lanterns','Silent Coast','架空の四重奏団','Aster Bloom','遠い日の声','The Morning Circle'];rows=makeRows(14).map((r,i)=>({...r,title:titles[i%10],artist:artists[i%10],release:i<10?'2026':'2025',rating:(10-i*.4).toFixed(1)}))}")
   await open_report(p);await check(p);await png(p,'aoty-design-off.png')
   await p.locator('#report-release-only').check();await ready(p);m=await check(p);assert m['total']==10;await png(p,'aoty-design-on.png');await p.screenshot(path=str(OUT/'yearly-filtered-reading.png'))
   await p.locator('#report-score').uncheck();await ready(p);await check(p);await png(p,'aoty-design-score-off.png');await p.locator('.report-close').click()
   await p.evaluate("()=>rows=rows.slice(0,4)");await open_report(p);await p.locator('#report-score').check();await ready(p);await check(p);await png(p,'aoty-design-small.png');await p.locator('.report-close').click()
   await p.evaluate("()=>rows=makeRows(12).map((r,i)=>({...r,release:'2026',rating:(10-i*.4).toFixed(1),title:i%2?'Long Album Title: Melodies Across the Quiet Winter Landscape':'長い作品名：音楽と記憶の季節を旅するアルバムの記録',artist:'The Imaginary Ensemble with Friends / 架空の演奏家たち'}))");await open_report(p);await check(p);await png(p,'aoty-design-long.png');await p.locator('.report-close').click();await c.close()
   results.append('design-specific 1512px, ordinal numbers with unchanged model ranks outside covers, summaries only OFF, no dates/progress, artist adjacency, aligned scores and rule bounds; five review PNGs')

  if '--acceptance-only' not in sys.argv:
   # Synthetic network performance. Initial list stays offscreen below PNG; no all-row image sweep.
   for n,delay in [(300,.025),(1200,.025),(1200,.25)]:
    c,p,requests,get_peak=await setup(n=n,network=True,delay=delay);cdp=await c.new_cdp_session(p);await cdp.send('Performance.enable');before=(await cdp.send('Runtime.getHeapUsage'))['usedSize'];elapsed=await open_report(p);m=await check(p);assert m['total']==n and await p.locator('.report-album').count()==30;await p.wait_for_timeout(80);initial_requests=len(requests);assert initial_requests<=15
    await p.locator('.report-more').scroll_into_view_if_needed();await p.wait_for_timeout(80);oldgens=await p.evaluate('generations.length');await p.evaluate("()=>{const b=document.querySelector('.report-more'),f=b.onclick;b.onclick=e=>{const t=performance.now();try{return f(e)}finally{window.appendScriptMs=performance.now()-t}}}");t=time.perf_counter();await p.locator('.report-more').click();append_ms=(time.perf_counter()-t)*1000;assert await p.locator('.report-album').count()==60 and await p.evaluate('generations.length')==oldgens
    for index in [1,45,5,55,0]:await p.locator('.report-album').nth(index).scroll_into_view_if_needed();await p.wait_for_timeout(40)
    await p.wait_for_timeout(int(delay*2500));stats=await p.evaluate('pools.at(-1).stats()');assert get_peak()<=2 and stats['peakActive']<=2 and stats['decodedCount']<=10 and stats['decodedBytes']<=16777216 and stats['thumbnailCount']<=24,(n,delay,get_peak(),stats)
    heap=(await cdp.send('Runtime.getHeapUsage'))['usedSize'];event=(await p.evaluate('generations'))[0];performance.append({'records':n,'mockDelayMs':delay*1000,'openToReadyMs':round(elapsed,1),'PNGRenderMs':round(event['ms'],1),'PNGBytes':event['bytes'],'initialCoverRequests':initial_requests,'totalCoverRequests':len(requests),'clientPeak':get_peak(),'append30RoundTripMs':round(append_ms,1),'append30ScriptMs':round(await p.evaluate('appendScriptMs'),2),'poolAtPNG':event['poolAtPNG'],'JSHeapBefore':before,'JSHeapAfter':heap,'pool':stats})
    allowed={r['record']['entryId'].replace('year-','synthetic-') for r in m['rows'][:60]};assert all(u.split('/')[-2] in allowed for u in requests);assert len(requests)<100
    await p.locator('.report-close').click();await p.wait_for_timeout(100);assert await p.evaluate('pools.at(-1).stats().active===0&&pools.at(-1).stats().pending===0&&pools.at(-1).stats().thumbnailCount===0')
    if delay==.25:
     await p.evaluate("()=>rows=rows.map((r,i)=>({...r,id:'cold-monthly-'+i,date:'2026-12-01'}))");start=len(requests);monthly_ready=await open_report(p,'monthly');monthly=(await p.evaluate('generations')).pop();assert monthly['top']==5 and len(requests)-start>=5 and monthly['ms']>=1200;performance.append({'control':'same1200 records and ranking, cold resource pool and unique mock URL namespace, Monthly top5','mockDelayMs':250,'PNGRenderMs':round(monthly['ms'],1),'openToReadyMs':round(monthly_ready,1),'coverRequestsAtReady':len(requests)-start,'poolAtPNG':monthly['poolAtPNG'],'note':'brand font/symbol already loaded; fresh synthetic URL namespace prevents decoded-image reuse; HTTP mocked'});await p.locator('.report-close').click()
    await c.close()
   results.append('300/1200 records, mocked 25/250ms covers: initial30, global top10, no all-row image sweep, capped2, append avoids regeneration, memory counters and close cleanup')
  await browser.close()
 assert not errors and not unexpected,(errors,unexpected)
 (OUT/('yearly-performance.json' if '--performance-only' in sys.argv else 'yearly-results.json')).write_text(json.dumps({'status':'passed','groups':results,'performance':performance,'pageErrors':errors,'unexpectedRequests':unexpected,'realDeviceAcceptance':False},ensure_ascii=False,indent=2)+'\n');print('PASS yearly',len(results),'groups',json.dumps(performance),flush=True)
asyncio.run(main())
