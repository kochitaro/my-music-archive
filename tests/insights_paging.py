"""All Insights show-more controls append rows without changing viewport or sibling sections."""
import asyncio,json
from playwright.async_api import async_playwright
from insights_detail_support import *
async def main():
 results=[]
 seedrows=rows(46)
 for i,r in enumerate(seedrows):r.update(artist='Artist '+str(i),genre='Genre '+str(i),label='Label '+str(i),tags=['Tag '+str(i)],date='2020-01-01' if i==0 else '2026-12-02',release=str(1980+i),store='Store '+str(i),format='Format '+str(i),rating='8')
 live=[dict(entryId='show-'+str(i),title='Show '+str(i),artists=['Artist '+str(i)],venue='Venue '+str(i),date='2020-01-01' if i==0 else '2026-12-02',rating='8') for i in range(46)]
 seed=dict(version=3,listening=seedrows,collection=[{**r,'entryId':'purchase-'+str(i)} for i,r in enumerate(seedrows)],live=live)
 async with async_playwright() as pw:
  b=await pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
  for lang,width in [('ja',393),('en',393),('ja',1280),('en',1280)]:
   c,p,errors,net,dialogs=await setup(b,lang,width,seed=seed)
   for area in ['listening','collection','live']:
    await p.locator('[data-section='+area+']').click();await insights(p);root=p.locator('#'+area+'-insights')
    for field in ['venue'] if area=='live' else ['genre','tags','label']+(['store','format'] if area=='collection' else []):await root.locator('[data-insight='+field+'] .insight-switch button').nth(1).click()
    if area!='live':
     await root.locator('[data-insight=score] .insight-switch button').first.click();await root.locator('[data-insight=score] select').select_option('2026')
    targets=['artists','score']+(['venue'] if area=='live' else ['genre','tags','label']+(['store','format'] if area=='collection' else [])+['time','release'])
    for id in targets:
     block=root.locator('[data-insight='+id+']');moreLabel='さらに表示' if lang=='ja' else 'Show more';btn=block.get_by_role('button',name=moreLabel,exact=True)
     # States can carry across tab changes but this fresh context starts each area at defaults.
     presses=0;drift=[]
     while await btn.count():
      await btn.scroll_into_view_if_needed();await p.wait_for_timeout(30)
      beforeY=await p.evaluate('scrollY');count=await block.locator(':scope > ol > li').count();beforeAgg=await p.evaluate('aggregateCalls');beforeFull=await p.evaluate('insightRenders.filter(r=>!r.onlyId).length')
      await p.evaluate('id=>{const root=document.querySelector("#'+area+'-insights");window.otherSections=[...root.querySelectorAll("[data-insight]")].filter(e=>e.dataset.insight!==id).map(e=>[e,e.innerHTML]);window.previousRows=[...root.querySelector("[data-insight="+id+"] > ol").children]}',id)
      selected=await root.locator('[data-insight=score] select').input_value() if area!='live' else None
      await btn.click();await p.wait_for_timeout(70);afterY=await p.evaluate('scrollY');delta=abs(afterY-beforeY);drift.append(delta)
      assert delta<=2,(area,id,lang,width,beforeY,afterY)
      assert await block.locator(':scope > ol > li').count()>count
      assert await p.evaluate('previousRows.every(e=>e.isConnected)&&otherSections.every(([e,s])=>e.isConnected&&e.innerHTML===s)')
      assert await p.evaluate('aggregateCalls')==beforeAgg and await p.evaluate('insightRenders.filter(r=>!r.onlyId).length')==beforeFull
      if area!='live':assert await root.locator('[data-insight=score] select').input_value()==selected
      presses+=1;assert presses<15,(area,id,'unexpected paging loop')
     assert presses>0,(area,id,'no tested show-more')
     results.append({'area':area,'field':id,'lang':lang,'width':width,'presses':presses,'maxScrollDrift':max(drift),'finalCount':await block.locator(':scope > ol > li').count(),'oldRowsRetained':True,'siblingsRetained':True,'aggregateCallsOnMore':0,'fullRendersOnMore':0})
    if area!='live':
     # All categories stay expanded while date mode's year/month timeline changes.
     block=root.locator('[data-insight=time]');await block.locator('.insight-switch button').nth(1).click();btn=block.get_by_role('button',name=moreLabel,exact=True);await btn.scroll_into_view_if_needed();before=await p.evaluate('scrollY');await btn.click();await p.wait_for_timeout(60);assert abs(await p.evaluate('scrollY')-before)<=2;assert await block.locator(':scope > ol > li').count()==7
     # Both ranking year modes also retain viewport through the final page.
     score=root.locator('[data-insight=score]');await score.locator('.insight-switch button').nth(1).click();await score.locator('select').select_option('');btn=score.get_by_role('button',name=moreLabel,exact=True)
     while await btn.count():await btn.scroll_into_view_if_needed();before=await p.evaluate('scrollY');await btn.click();await p.wait_for_timeout(40);assert abs(await p.evaluate('scrollY')-before)<=2
     assert await score.locator('.insight-score-row').count()==46
    else:assert not await root.locator('[data-insight=time]').get_by_role('button',name=moreLabel,exact=True).count()
    assert not await root.locator('[data-insight=artists] [role=button],[data-insight=genre] [role=button]').count()
   assert not errors and not net and not dialogs,(errors,net,dialogs);assert await p.evaluate('pngCalls')==0;await c.close()
  await b.close()
 (OUT/'paging-results.json').write_text(json.dumps({'status':'passed','realDevice':False,'cases':results},ensure_ascii=False,indent=2)+'\n');print('PASS all show-more controls',len(results),'area/section/language/width conditions')
asyncio.run(main())
