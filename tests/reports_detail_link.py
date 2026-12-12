"""All report periods -> existing details/edit -> origin report; synthetic IDB and mocked HTTP."""
import asyncio,base64,io,json,mimetypes,time,os,sys
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urlsplit
from PIL import Image
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[1];OUT=Path(os.environ.get('MLA_REPORT_EVIDENCE_DIR',str(ROOT/'docs/reports-detail-final')));OUT.mkdir(exist_ok=True)
ORIGIN='https://report-details.invalid';KEY='my-music-archive-pilot-v03'
source=(ROOT/'reports.js').read_text().replace('url=nextURL;prepared=result.file;','window.latestReport={model,snapshot,file:result.file,trace:result.trace};url=nextURL;prepared=result.file;').replace('renderedModel=model;','window.readingModel=model;renderedModel=model;')
image=io.BytesIO();Image.new('RGB',(250,250),'#97c4ce').save(image,format='PNG');COVER=image.getvalue()
results=[];errors=[];unexpected=[]
async def main():
 async with async_playwright() as pw:
  browser=await pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
  async def setup(lang='ja',width=393,n=75,cold=False,period='yearly'):
   c=await browser.new_context(viewport={'width':width,'height':852},service_workers='block',has_touch=width<600);p=await c.new_page();p.on('pageerror',lambda e:errors.append(str(e)));net=[]
   async def route(r):
    u=urlsplit(r.request.url)
    if u.hostname=='coverartarchive.org':
     net.append(r.request.url)
     if '/synthetic-cold/' in u.path:
      await asyncio.sleep(1.6)
      try:await r.fulfill(body=COVER,content_type='image/png',headers={'Access-Control-Allow-Origin':'*','Cache-Control':'no-store'})
      except Exception:pass
     else:await r.fulfill(status=404,body='synthetic missing')
     return
    if u.netloc!='report-details.invalid':unexpected.append(r.request.url);await r.abort();return
    name=u.path.lstrip('/') or 'index.html'
    if name=='seed':await r.fulfill(body='<html></html>',content_type='text/html');return
    f=ROOT/name;await r.fulfill(body=source if name=='reports.js' else f.read_bytes(),content_type=mimetypes.guess_type(name)[0] or 'application/octet-stream')
   await c.route('**/*',route);await p.clock.set_fixed_time(datetime(2026,12,12,12,tzinfo=timezone.utc));await p.goto(ORIGIN+'/seed');await p.add_script_tag(content=(ROOT/'tests/report-fixtures.js').read_text())
   await p.evaluate("""([n,lang,key,cold,period])=>{const covers=Array.from({length:5},(_,i)=>{if(n<=100)return syntheticCover(i);const c=document.createElement('canvas');c.width=c.height=8;const x=c.getContext('2d');x.fillStyle=['#445d55','#806f5f','#666080','#467a8b','#927480'][i];x.fillRect(0,0,8,8);return c.toDataURL()});const listened=period==='monthly'?'2026-11-01':period==='cross-weekly'?'2025-12-29':'2026-12-01',release=period==='cross-weekly'?'2025':'2026';const rows=Array.from({length:n},(_,i)=>({entryId:'entry-'+i,id:'',title:'Synthetic Album '+i,artist:'Artist '+i%6,date:listened,release,rating:i>=n-4?'':Math.max(0,10-i*.12).toFixed(1),photo:covers[i%5],memo:'Record marker entry-'+i,genre:'Jazz',label:'Synthetic label',tags:[]}));for(const i of [20,21])if(rows[i])Object.assign(rows[i],{id:'same-musicbrainz-album',title:'Identical Album',artist:'Same Artist',rating:'7.4',photo:covers[0],date:period==='yearly'?(i===20?'2026-01-12':'2026-02-13'):period==='monthly'?(i===20?'2026-11-02':'2026-11-03'):period==='cross-weekly'?(i===20?'2025-12-30':'2026-01-02'):(i===20?'2026-11-30':'2026-12-01')});if(cold)Object.assign(rows[n-1],{photo:'',id:'synthetic-cold'});localStorage.setItem(key,JSON.stringify({version:3,listening:rows,collection:[{...rows[0],entryId:'collection-fixture',title:'Collection fixture'}],live:[]}));localStorage.setItem('mma-ui-language',lang);localStorage.setItem('umami.disabled','1')}""",[n,lang,KEY,cold,period]);await p.goto(ORIGIN+'/');await p.evaluate('MLAReady')
   await p.evaluate("""()=>{window.reportCalls=[];window.pools=[];window.renderCount=0;const create=MLAReportsRenderer.createResources,render=MLAReportsRenderer.render;MLAReportsRenderer.createResources=()=>{const r=create();pools.push(r);return r};MLAReportsRenderer.render=async opts=>{renderCount++;if(window.holdReport){window.holdReport=false;await new Promise(resolve=>window.releaseReport=resolve)}return render(opts)};Object.defineProperty(navigator,'canShare',{configurable:true,value:()=>true});Object.defineProperty(navigator,'share',{configurable:true,value:({files})=>{reportCalls.push({file:files[0],active:navigator.userActivation.isActive});return Promise.resolve()}});window.activeDetailObservers=0;const MO=window.MutationObserver;window.MutationObserver=function(callback){const obs=new MO(callback),disconnect=obs.disconnect.bind(obs),observe=obs.observe.bind(obs);let tracked=false;obs.observe=(target,options)=>{if(target.id==='view-modal'&&!tracked){tracked=true;activeDetailObservers++}return observe(target,options)};obs.disconnect=()=>{if(tracked){tracked=false;activeDetailObservers--}disconnect()};return obs}}""")
   return c,p,net
  async def ready(p):await p.wait_for_function("document.querySelector('.report-share')&&!document.querySelector('.report-share').disabled");await p.wait_for_timeout(40)
  async def returned(p):await p.wait_for_function("document.querySelector('.report-modal')?.style.visibility!== 'hidden'&&!document.querySelector('#view-modal').classList.contains('open')&&!document.querySelector('#modal').classList.contains('open')");await ready(p)
  async def open_row(p,id):
   row=p.locator('.report-album[data-entry-id="'+id+'"]');await row.scroll_into_view_if_needed();await row.click();await p.wait_for_function("document.querySelector('#view-modal').classList.contains('open')&&document.querySelector('.report-modal').style.visibility==='hidden'");assert await p.locator('#view-content').inner_text();assert id in await p.locator('#view-content').inner_text() or id=='entry-45' and 'Updated synthetic memo' in await p.locator('#view-content').inner_text();assert await p.evaluate("document.body.style.position==='fixed'&&document.querySelector('main.shell').inert&&document.querySelector('.report-modal').inert")
  async def edit(p):await p.locator('#view-edit').click();await p.wait_for_function("document.querySelector('#modal').classList.contains('open')")
  async def field(p,id,value):
   if id in ['date','release-edit']:
    parts=(value.split('-')+['',''])[:3];controls=p.locator('#'+id+'-parts .date-part');await controls.nth(0).fill(parts[0]);await controls.nth(1).select_option(parts[1]);
    if not await controls.nth(2).is_disabled():await controls.nth(2).select_option(parts[2])
    return
   if id=='rating' and value in ['0','10']:
    await p.locator('.rating-widget[data-target=rating] .star-rating').press('Home' if value=='0' else 'End');return
   await p.locator('#'+id).evaluate('(el,value)=>{el.value=value;el.dispatchEvent(new Event("input",{bubbles:true}));el.dispatchEvent(new Event("change",{bubbles:true}))}',value)
  async def save(p):await p.locator('#save').click();await returned(p)
  async def png(p,name):
   data=base64.b64decode(await p.evaluate("async()=>{let s='';for(const b of new Uint8Array(await latestReport.file.arrayBuffer()))s+=String.fromCharCode(b);return btoa(s)}"));assert Image.open(io.BytesIO(data)).size==((1080,1512) if await p.evaluate('latestReport.model.range.mode')=='yearly' else (1080,1350));(OUT/name).write_bytes(data)
  async def launch(p,period):
   await p.locator('#'+('weekly' if period=='cross-weekly' else period)+'-report').click();await ready(p)
   if period!='yearly':
    picker=p.locator('.report-period-picker');await picker.fill({'monthly':'2026-11','weekly':'2026-12-02','cross-weekly':'2026-01-01'}[period]);await picker.press('Tab');await ready(p)
   return await p.locator('.report-period-picker').input_value()
  async def expand(p,period):
   if period=='yearly':await p.locator('.report-more').click()
  cases=[(period,lang,width) for period in ['yearly','monthly','weekly','cross-weekly'] for lang,width in [('ja',393),('en',1280)] if '--performance-only' not in sys.argv and ('--yearly-only' not in sys.argv or period=='yearly') and ('--periods-only' not in sys.argv or period!='yearly')]
  for period,lang,width in cases:
   annual=period=='yearly';limit=60 if annual else 75;topLimit=10 if annual else 5
   c,p,net=await setup(lang,width,n=3 if '--keyboard-only' in sys.argv else 75,period=period);selected=await launch(p,period);assert await p.locator('.report-album').count()==(3 if '--keyboard-only' in sys.argv else 30 if annual else 75)
   expectedMode='weekly' if period=='cross-weekly' else period;expectedYear=2025 if period=='cross-weekly' else 2026
   assert await p.evaluate('latestReport.model.range.mode')==expectedMode and await p.evaluate('latestReport.model.releaseYear')==expectedYear
   if period=='cross-weekly':assert await p.evaluate('latestReport.model.range.start')=='2025-12-29' and await p.evaluate('latestReport.model.range.last')=='2026-01-04'
   dates={'yearly':['2026/01/12','2026/02/13'],'monthly':['2026/11/02','2026/11/03'],'weekly':['2026/11/30','2026/12/01'],'cross-weekly':['2025/12/30','2026/01/02']}[period]
   if '--keyboard-only' in sys.argv:
    count=await p.evaluate('renderCount');await p.evaluate('window.keptFile=latestReport.file');await p.locator('#report-release-only').focus();await p.keyboard.press('Tab');assert await p.evaluate("document.activeElement.dataset.entryId==='entry-0'");await p.keyboard.press('Enter');await p.wait_for_function("document.querySelector('#view-modal').classList.contains('open')");assert 'entry-0' in await p.locator('#view-content').inner_text();await p.keyboard.press('Escape');await returned(p)
    await p.locator('.report-share').focus();await p.keyboard.press('Shift+Tab');assert await p.evaluate("document.activeElement.dataset.entryId==='entry-2'");await p.keyboard.press('Tab');assert await p.locator('.report-share').evaluate('(e)=>e===document.activeElement');assert await p.evaluate('latestReport.file===keptFile&&renderCount')==count and await p.locator('.report-period-picker').input_value()==selected
    await p.locator('.report-close').click()
    await p.locator('[data-entry-id="entry-1"]').first.click();await p.wait_for_function("document.querySelector('#view-modal').classList.contains('open')");await edit(p);await field(p,'memo','Archive save regression marker');await p.locator('#save').click();await p.wait_for_function("!document.querySelector('#modal').classList.contains('open')");await p.locator('[data-entry-id="entry-1"]').first.click();await p.wait_for_function("document.querySelector('#view-modal').classList.contains('open')");assert 'Archive save regression marker' in await p.locator('#view-content').inner_text();await p.locator('#view-close').click();assert await p.evaluate("!document.querySelector('main.shell').inert&&document.body.style.position!=='fixed'")
    if period=='monthly' and lang=='ja':
     await p.locator('#yearly-report').click();await ready(p);await p.locator('.report-modes button').nth(1).click();await ready(p);picker=p.locator('.report-period-picker');await picker.fill('2026-11');await picker.press('Tab');await ready(p);await open_row(p,'entry-0');await p.keyboard.press('Escape');await returned(p);assert await p.evaluate('latestReport.model.range.mode')=='monthly'
     await p.locator('.report-modes button').first.click();await ready(p);await open_row(p,'entry-0');await p.keyboard.press('Escape');await returned(p);assert await p.evaluate('latestReport.model.range.mode')=='weekly';await p.locator('.report-close').click()
    results.append({'period':period,'language':lang,'case':'Tab enters/wraps rows; Enter/Escape returns without regeneration; Archive existing edit/save remains usable','modeSwitchRoutesVerified':period=='monthly' and lang=='ja'});await c.close();continue
   # Duplicate release ID/title/artist/score, distinct listening entry IDs.
   before=await p.evaluate('renderCount');await p.evaluate('window.keptFile=latestReport.file;window.keptURL=document.querySelector(".report-preview").src')
   for id,date in zip(['entry-20','entry-21'],dates):
    await open_row(p,id);assert date.replace('/','-') in (await p.locator('#view-content').inner_text()).replace('/','-');await p.locator('.report-share').evaluate('(el)=>el.onclick()');assert not await p.evaluate('reportCalls.length');await p.locator('#view-close').click();await returned(p)
   assert await p.evaluate('renderCount')==before and await p.evaluate('latestReport.file===keptFile&&document.querySelector(".report-preview").src===keptURL');assert not net
   await expand(p,period);assert await p.locator('.report-album').count()==limit
   for _ in range(6):await open_row(p,'entry-45');await p.locator('#view-close').click();await returned(p)
   assert await p.locator('.report-album').count()==limit and await p.evaluate('renderCount')==before and await p.evaluate('activeDetailObservers')==0,await p.evaluate('({rows:document.querySelectorAll(".report-album").length,renderCount,beforeObserver:activeDetailObservers})')
   await open_row(p,'entry-45');await edit(p);await field(p,'rating','10');await p.locator('#close').click();await returned(p);assert await p.evaluate('renderCount')==before and await p.evaluate("readingModel.rows.find(r=>r.record.entryId==='entry-45').record.rating")!='10'
   # Nonvisual memo save updates storage but keeps PNG/File and exact report state.
   await open_row(p,'entry-45');await edit(p);await field(p,'memo','Updated synthetic memo');await save(p);assert await p.evaluate('renderCount')==before and await p.evaluate('latestReport.file===keptFile')
   await open_row(p,'entry-45');assert 'Updated synthetic memo' in await p.locator('#view-content').inner_text();await p.locator('#view-close').click();await returned(p)
   if lang=='ja':await png(p,period+'-png-before-score.png')
   row=p.locator('.report-album[data-entry-id="entry-40"]');await row.scroll_into_view_if_needed();old_scroll=await p.locator('.report-dialog').evaluate('(e)=>e.scrollTop')
   if lang=='ja':await p.screenshot(path=str(OUT/(period+'-list-before-score.png')))
   await open_row(p,'entry-40')
   if lang=='ja':await p.screenshot(path=str(OUT/(period+'-detail.png')))
   await edit(p);await field(p,'rating','10');
   if lang=='ja':await p.locator('.rating-widget[data-target=rating]').scroll_into_view_if_needed();await p.screenshot(path=str(OUT/(period+'-edit.png')))
   await p.evaluate('window.holdReport=true');await p.locator('#save').click();await p.wait_for_function('typeof releaseReport==="function"');assert await p.locator('.report-share').is_disabled() and await p.locator('.report-preview').is_hidden();await p.locator('.report-share').evaluate('(el)=>el.onclick()');assert not await p.evaluate('reportCalls.length');await p.evaluate('releaseReport()');await returned(p)
   assert await p.evaluate("latestReport.model.top.some(r=>r.record.entryId==='entry-40')") and await p.evaluate('latestReport.file!==keptFile')
   cards=await p.evaluate('latestReport.trace.cards');assert len(cards)==topLimit
   if annual:assert [a['rank'] for a in cards]==list(range(1,topLimit+1))
   else:assert [a['entryId'] for a in cards]==[r['record']['entryId'] for r in await p.evaluate('latestReport.model.top')]
   assert await p.locator('.report-album').count()==limit
   new_scroll=await p.locator('.report-dialog').evaluate('(e)=>e.scrollTop');assert abs(new_scroll-old_scroll)<300,(new_scroll,old_scroll)
   if lang=='ja':await p.screenshot(path=str(OUT/(period+'-returned.png')));await png(p,period+'-png-after-score.png')
   await p.locator('#report-score').uncheck();await ready(p);assert await p.locator('.report-album').count()==limit;await open_row(p,'entry-41');await edit(p);await field(p,'rating','0');await save(p);assert not await p.locator('.report-rating').count();assert await p.evaluate("readingModel.rows.find(r=>r.record.entryId==='entry-41').score") ==0
   # Saving a non-top title changes only the reading view; selected year/count/scroll retained.
   count=await p.evaluate('renderCount');await open_row(p,'entry-42');await edit(p);await field(p,'manual-title','Edited synthetic title');await save(p);assert await p.evaluate('renderCount')==count and await p.locator('.report-album[data-entry-id="entry-42"] .report-album-title').inner_text()=='Edited synthetic title'
   count=await p.evaluate('renderCount');await open_row(p,'entry-42');await edit(p);await field(p,'manual-artist','Unique synthetic artist');await save(p);assert await p.evaluate('renderCount')==count+1
   await p.locator('#report-release-only').check();await ready(p);assert await p.locator('.report-album').count()==(30 if annual else 75);await expand(p,period);count=await p.evaluate('renderCount');await p.evaluate('window.beforeCountFile=latestReport.file');await open_row(p,'entry-43');await edit(p);await field(p,'release-edit','2024' if period=='cross-weekly' else '2025');await save(p);assert not await p.locator('.report-album[data-entry-id="entry-43"]').count();assert await p.locator('.report-metrics dd').first.inner_text()=='74';assert await p.locator('#report-release-only').is_checked() and await p.locator('.report-album').count()==(60 if annual else 74)
   assert await p.evaluate('renderCount')==count+(0 if annual else 1) and await p.evaluate('latestReport.file===beforeCountFile')==annual
   await open_row(p,'entry-44');await edit(p);await field(p,'date','2025-12-01');await save(p);assert await p.locator('.report-metrics dd').first.inner_text()=='73';assert not await p.locator('.report-album[data-entry-id="entry-44"]').count()
   # Delete confirmation cancel retains editing; confirmed delete uses existing handler.
   await open_row(p,'entry-45');await edit(p);await p.locator('#delete').click();await p.locator('#delete-cancel').click();await p.wait_for_timeout(50);assert await p.locator('#modal').evaluate('(e)=>e.classList.contains("open")');await p.locator('#delete').click();await p.locator('#delete-accept').click();await returned(p);assert await p.locator('.report-metrics dd').first.inner_text()=='72' and not await p.locator('.report-album[data-entry-id="entry-45"]').count()
   # Unrated item after expansion, score 0.0 adds it to rated pool; then clears to unrated.
   await expand(p,period);await open_row(p,'entry-74');await edit(p);await field(p,'rating','0');await save(p);assert await p.evaluate("readingModel.rows.find(r=>r.record.entryId==='entry-74').score")==0
   await open_row(p,'entry-74');await edit(p);await p.locator('.rating-widget[data-target="rating"] .rating-clear').click();await save(p);assert await p.evaluate("readingModel.rows.find(r=>r.record.entryId==='entry-74').score") is None
   if lang=='ja':
    count=await p.evaluate('renderCount');await open_row(p,'entry-40');await edit(p);await field(p,'manual-title','Edited top album');await field(p,'manual-artist','Edited synthetic artist');await save(p);assert await p.evaluate('renderCount')==count+1 and await p.evaluate("latestReport.model.top.find(r=>r.record.entryId==='entry-40').record.artist==='Edited synthetic artist'")
    await open_row(p,'entry-40');await edit(p);await p.locator('#album-photo').set_input_files({'name':'synthetic.png','mimeType':'image/png','buffer':COVER});count=await p.evaluate('renderCount');await save(p);assert await p.evaluate('renderCount')==count+1
   await p.locator('.report-share').click();await ready(p);assert await p.evaluate('reportCalls.at(-1).active&&reportCalls.at(-1).file===latestReport.file')
   assert await p.evaluate('activeDetailObservers')==0 and await p.evaluate('pools.at(-1).stats().peakActive')<=2 and not net
   assert await p.locator('.report-period-picker').input_value()==selected and await p.evaluate('latestReport.model.range.mode')==expectedMode
   await p.locator('.report-close').click();assert await p.evaluate("!document.querySelector('main.shell').inert&&document.body.style.position!== 'fixed'")
   # Existing Archive route; all report modes now share the same opt-in detail path.
   await p.locator('[data-entry-id="entry-1"]').first.click();await p.wait_for_function("document.querySelector('#view-modal').classList.contains('open')");assert 'entry-1' in await p.locator('#view-content').inner_text();await p.locator('#view-close').click()
   for mode in ['weekly','monthly']:
    await p.locator('#'+mode+'-report').click();await ready(p);assert await p.locator('.report-album[role="button"]').count()==await p.locator('.report-album').count();await p.locator('.report-close').click()
   results.append({'period':period,'selected':selected,'language':lang,'width':width,'noChangePNGRegenerations':0,'oldScroll':old_scroll,'afterScoreScroll':new_scroll,'viewedDuplicateIDs':['entry-20','entry-21'],'remainingRecords':72,'activeAdapterObservers':0,'unexpectedCoverRequests':len(net)});await c.close()
  if '--periods-only' not in sys.argv and '--keyboard-only' not in sys.argv:
   c,p,net=await setup(n=1);await p.locator('#yearly-report').click();await ready(p);await p.locator('#report-release-only').check();await ready(p);await open_row(p,'entry-0');await edit(p);await field(p,'release-edit','2025');await save(p);assert await p.locator('.report-album').count()==0 and await p.locator('.report-metrics dd').all_text_contents()==['0','0'] and await p.evaluate('activeDetailObservers')==0;results.append({'case':'last visible record excluded safely; empty Yearly return','albums':0,'artists':0});await c.close()
   # A cold visible cover is owned by list and detail; pausing the list must not abort it.
   c,p,net=await setup(cold=True);await p.locator('#yearly-report').click();await ready(p)
   await p.locator('.report-more').click();await p.locator('.report-more').click();count=await p.evaluate('renderCount');await p.locator('.report-album[data-entry-id="entry-74"]').scroll_into_view_if_needed();await p.wait_for_function('pools.at(-1).stats().active>0');start=time.perf_counter();await open_row(p,'entry-74');await p.wait_for_function("document.querySelector('#view-content .detail-hero img.art')?.complete");assert len(net)==1,net
   await p.keyboard.press('Escape');await returned(p);await p.wait_for_function("document.querySelector('.report-album:last-child .report-cover canvas')");assert len(net)==1 and await p.evaluate('renderCount')==count;stats=await p.evaluate('pools.at(-1).stats()');assert stats['peakActive']<=2;results.append({'case':'cold shared list/detail request','requests':len(net),'readyRoundTripMs':round((time.perf_counter()-start)*1000,1),'stats':stats});await c.close()
   # Large Yearly, repeated keyboard visits: no full redraw, no PNG regeneration or network.
   c,p,net=await setup(n=1200);await p.locator('#yearly-report').click();await ready(p);await p.locator('.report-more').click();count=await p.evaluate('renderCount');await p.evaluate('window.keptFile=latestReport.file');timings=[]
   for i in range(10):
    row=p.locator('.report-album[data-entry-id="entry-45"]');await row.scroll_into_view_if_needed();await row.focus();start=time.perf_counter();await p.keyboard.press('Enter');await p.wait_for_function("document.querySelector('#view-modal').classList.contains('open')");await p.keyboard.press('Escape');await returned(p);timings.append(round((time.perf_counter()-start)*1000,1))
   assert await p.locator('.report-album').count()==60 and await p.evaluate('renderCount')==count and await p.evaluate('latestReport.file===keptFile&&activeDetailObservers===0') and not net
   # A drag followed by a click cannot open a detail view.
   await row.dispatch_event('pointerdown',{'isPrimary':True,'button':0,'clientX':40,'clientY':100});await row.dispatch_event('pointermove',{'clientX':40,'clientY':150});await row.dispatch_event('click',{'detail':1});await p.wait_for_timeout(30);assert not await p.locator('#view-modal').evaluate('(e)=>e.classList.contains("open")')
   stats=await p.evaluate('pools.at(-1).stats()');assert stats['decodedCount']<=10 and stats['decodedBytes']<=16777216 and stats['thumbnailCount']<=24;await p.locator('.report-close').click();assert await p.evaluate('pools.at(-1).stats().pending===0&&pools.at(-1).stats().thumbnailCount===0');results.append({'case':'1200 records, 10 keyboard open/close visits, drag suppression','visibleRows':60,'visitRoundTripMs':timings,'PNGRegenerations':0,'externalRequests':0,'stats':stats});await c.close()
  if '--yearly-only' not in sys.argv and '--keyboard-only' not in sys.argv:
   for period in ['monthly','weekly']:
    if '--performance-only' not in sys.argv:
     c,p,net=await setup(n=1,period=period);await launch(p,period);await p.locator('#report-release-only').check();await ready(p);await open_row(p,'entry-0');await edit(p);await field(p,'release-edit','2025');await save(p);assert await p.locator('.report-metrics dd').all_text_contents()==['0','0'] and await p.locator('.report-album').count()==0;results.append({'period':period,'case':'last record excluded safely; PNG total0'});await c.close()
     c,p,net=await setup(cold=True,period=period);await launch(p,period);await p.locator('.report-album[data-entry-id="entry-74"]').scroll_into_view_if_needed();await p.wait_for_function('pools.at(-1).stats().active>0');count=await p.evaluate('renderCount');await open_row(p,'entry-74');await p.wait_for_function("document.querySelector('#view-content .detail-hero img.art')?.complete");await p.keyboard.press('Escape');await returned(p);await p.wait_for_function("document.querySelector('.report-album:last-child .report-cover canvas')");assert len(net)==1 and await p.evaluate('renderCount')==count and await p.evaluate('activeDetailObservers')==0;results.append({'period':period,'case':'cold list/detail shared request','requests':1,'PNGRegenerations':0,'stats':await p.evaluate('pools.at(-1).stats()')});await c.close()
    c,p,net=await setup(n=300,period=period);await launch(p,period);count=await p.evaluate('renderCount');await p.evaluate('window.keptFile=latestReport.file');timings=[]
    for i in range(6):
     row=p.locator('.report-album[data-entry-id="entry-45"]');await row.scroll_into_view_if_needed();await row.focus();start=time.perf_counter();await p.keyboard.press('Enter');await p.wait_for_function("document.querySelector('#view-modal').classList.contains('open')");await p.keyboard.press('Escape');await returned(p);timings.append(round((time.perf_counter()-start)*1000,1))
    assert await p.locator('.report-album').count()==300 and await p.evaluate('renderCount')==count and await p.evaluate('latestReport.file===keptFile&&activeDetailObservers===0') and not net
    await row.dispatch_event('pointerdown',{'isPrimary':True,'button':0,'clientX':40,'clientY':100});await row.dispatch_event('pointermove',{'clientX':40,'clientY':150});await row.dispatch_event('click',{'detail':1});await p.wait_for_timeout(30);assert not await p.locator('#view-modal').evaluate('(e)=>e.classList.contains("open")')
    stats=await p.evaluate('pools.at(-1).stats()');assert stats['peakActive']<=2 and stats['decodedCount']<=10 and stats['decodedBytes']<=16777216 and stats['thumbnailCount']<=24;await p.locator('.report-close').click();assert await p.evaluate('pools.at(-1).stats().pending===0&&pools.at(-1).stats().thumbnailCount===0');results.append({'period':period,'case':'300 records,6 keyboard visits,drag suppression','PNGRegenerations':0,'externalRequests':0,'roundTripMs':timings,'stats':stats});await c.close()
  await browser.close()
 assert not errors and not unexpected,(errors,unexpected)
 (OUT/('keyboard-results.json' if '--keyboard-only' in sys.argv else 'performance-details-results.json' if '--performance-only' in sys.argv else 'period-details-results.json' if '--periods-only' in sys.argv else 'yearly-details-results.json')).write_text(json.dumps({'status':'passed','cases':results,'pageErrors':errors,'unexpectedRequests':unexpected,'realDeviceAcceptance':False},ensure_ascii=False,indent=2)+'\n');print(json.dumps(results,ensure_ascii=False),flush=True)
asyncio.run(main())
