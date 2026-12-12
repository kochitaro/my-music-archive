"""Actual existing detail/edit/save/delete from Listening Insights, synthetic IDB only."""
import asyncio,json,time
from playwright.async_api import async_playwright
from insights_detail_support import *
async def main():
 results=[]
 async with async_playwright() as pw:
  b=await pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
  for lang,width in [('ja',393),('en',1280)]:
   c,p,errors,net,dialogs=await setup(b,lang,width);await insights(p);block=await select(p);await more(p,block);await more(p,block)
   assert await block.locator('.insight-score-row').count()==45
   await p.evaluate('window.keptRows=[...document.querySelectorAll(".insight-score-row")];window.beforeAgg=aggregateCalls;window.beforeRender=insightRenders.length')
   for id in ['insight-20','insight-21']:
    await open_row(p,id);assert 'Marker '+id in await p.locator('#view-content').inner_text();assert await p.evaluate('document.body.style.position==="fixed"&&document.querySelector("main.shell").inert');await p.locator('#view-close').click();await returned(p)
   assert await p.evaluate('aggregateCalls===beforeAgg&&insightRenders.length===beforeRender&&keptRows.every(e=>e.isConnected)')
   await open_row(p,'insight-35');await edit(p);await field(p,'memo','Cancelled draft');await p.locator('#close').click();await returned(p)
   await open_row(p,'insight-35');await edit(p);await field(p,'memo','Saved synthetic memo');await save(p)
   assert await p.evaluate('aggregateCalls===beforeAgg&&insightRenders.length===beforeRender&&pngCalls===0&&adapterObservers===0&&keptRows.every(e=>e.isConnected)')
   await open_row(p,'insight-35');assert 'Saved synthetic memo' in await p.locator('#view-content').inner_text();await p.locator('#view-close').click();await returned(p)
   # Added rows are interactive; preserve position around a record moving to rank 1.
   row=p.locator('.insight-score-row[data-entry-id=insight-40]');await row.scroll_into_view_if_needed();oldY=await p.evaluate('scrollY')
   if lang=='ja':await p.screenshot(path=str(OUT/'insights-ranking-before.png'))
   await open_row(p,'insight-40')
   if lang=='ja':await p.screenshot(path=str(OUT/'insights-detail.png'))
   await edit(p);await field(p,'rating','10')
   if lang=='ja':await p.screenshot(path=str(OUT/'insights-edit.png'))
   await save(p);newY=await p.evaluate('scrollY');assert abs(newY-oldY)<150,(oldY,newY)
   assert await block.locator('.insight-score-row').count()==45 and await block.locator('.insight-year').input_value()=='2026'
   assert await block.locator('.insight-switch button').first.get_attribute('aria-pressed')=='true'
   ranks=await block.locator('.insight-score-row .insight-rank').all_text_contents();assert ranks[:3]==['1','1','1'],ranks[:4]
   assert 'insight-40' in await block.locator('.insight-score-row').nth(2).get_attribute('data-entry-id')
   if lang=='ja':await p.screenshot(path=str(OUT/'insights-returned.png'));await block.screenshot(path=str(OUT/'insights-ranking-after.png'))
   await open_row(p,'insight-41');await edit(p);await field(p,'rating','0');await save(p)
   while not await block.locator('.insight-score-row[data-entry-id=insight-41]').count():await more(p,block)
   assert await block.locator('.insight-score-row[data-entry-id=insight-41] .rating-number').inner_text()=='0.0/5'
   await open_row(p,'insight-41');await edit(p);await p.locator('.rating-widget[data-target=rating] .rating-clear').click();await save(p);assert not await block.locator('.insight-score-row[data-entry-id=insight-41]').count()
   # Statistics outside ranking update too.
   await open_row(p,'insight-10');await edit(p);await field(p,'manual-title','Edited synthetic album');await field(p,'manual-artist','Unique edited artist');await save(p)
   assert 'Edited synthetic album' in await block.inner_text();assert await p.locator('#listening-insights .insight-metrics strong').nth(1).inner_text()=='47'
   await open_row(p,'insight-10');await edit(p);await field(p,'date','2025-12-02');await save(p);assert not await block.locator('.insight-score-row[data-entry-id=insight-10]').count();assert await block.locator('.insight-year').input_value()=='2026'
   await select(p,'release','2026');await more(p,block);await more(p,block);await open_row(p,'insight-31');await edit(p);await field(p,'release-edit','2025');await save(p);assert not await block.locator('.insight-score-row[data-entry-id=insight-31]').count();assert await block.locator('.insight-year').input_value()=='2026'
   if lang=='ja':await p.screenshot(path=str(OUT/'insights-release-year-preserved.png'))
   await open_row(p,'insight-32');await edit(p);await p.locator('#album-photo').set_input_files({'name':'synthetic.png','mimeType':'image/png','buffer':PNG});await save(p)
   await open_row(p,'insight-32');await edit(p);await p.locator('#delete').click();await p.locator('#delete-cancel').click();assert await p.locator('#modal').evaluate('(e)=>e.classList.contains("open")');await p.locator('#delete').click();await p.locator('#delete-accept').click();await returned(p);assert not await block.locator('.insight-score-row[data-entry-id=insight-32]').count();assert await p.locator('#listening-insights .insight-metrics strong').first.inner_text()=='74'
   # Drag is not a tap; keyboard is supported without changing ranking appearance.
   row=block.locator('.insight-score-row').first;await row.dispatch_event('pointerdown',{'isPrimary':True,'button':0,'clientX':40,'clientY':100});await row.dispatch_event('pointermove',{'clientX':40,'clientY':150});await row.dispatch_event('click',{'detail':1});await p.wait_for_timeout(60);assert not await p.locator('#view-modal').evaluate('(e)=>e.classList.contains("open")')
   await row.focus();await p.keyboard.press('Enter');await p.wait_for_function('document.querySelector("#view-modal").classList.contains("open")');await p.keyboard.press('Escape');await returned(p)
   assert await p.evaluate('adapterObservers===0&&pngCalls===0');assert not errors and not net and not dialogs,(errors,net,dialogs)
   results.append({'lang':lang,'width':width,'duplicateIDs':['insight-20','insight-21'],'expandedRowsPreserved':45,'scrollBefore':oldY,'scrollAfter':newY,'memoAndViewAggregateDelta':0,'PNGCalls':0,'observerResidue':0,'unexpectedRequests':len(net)});await c.close()
  # Last match leaves its year: retain explicit selected year and show an empty ranking.
  for mode,fieldName in [('date','date'),('release','release-edit')]:
   c,p,errors,net,dialogs=await setup(b,n=1);await insights(p);block=await select(p,mode);await open_row(p,'insight-0');await edit(p);await field(p,fieldName,'2025-12-02');await save(p);assert await block.locator('.insight-year').input_value()=='2026';assert not await block.locator('.insight-score-row').count();assert await p.locator('#listening-insights .insight-metrics strong').first.inner_text()=='1';assert not errors and not dialogs;results.append({'case':'last year match excluded','mode':mode,'selectedYear':'2026','rankingRows':0});await c.close()
  # Repeated visits to an expanded large ranking keep DOM and do not start PNG/network work.
  c,p,errors,net,dialogs=await setup(b,n=1200);await insights(p);block=await select(p);await more(p,block);await more(p,block);await p.evaluate('window.beforeAgg=aggregateCalls;window.beforeRender=insightRenders.length');timings=[]
  for _ in range(10):
   start=time.perf_counter();await open_row(p,'insight-71');await p.keyboard.press('Escape');await returned(p);timings.append(round((time.perf_counter()-start)*1000,1))
  assert await block.locator('.insight-score-row').count()==45;assert await p.evaluate('aggregateCalls===beforeAgg&&insightRenders.length===beforeRender&&adapterObservers===0&&pngCalls===0');assert not net and not errors and not dialogs
  results.append({'case':'1200 records,10 visits','visibleRows':45,'visitMs':timings,'additionalAggregations':0,'additionalRenders':0,'PNGCalls':0,'unexpectedRequests':len(net)});await c.close();await b.close()
 (OUT/'details-results.json').write_text(json.dumps({'status':'passed','realDevice':False,'cases':results},ensure_ascii=False,indent=2)+'\n');print(json.dumps(results,ensure_ascii=False))
asyncio.run(main())
