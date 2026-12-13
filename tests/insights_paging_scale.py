"""Appending older release years preserves the existing visible-row scale definition."""
import asyncio,json
from playwright.async_api import async_playwright
from insights_detail_support import *
async def main():
 results=[];data=rows(30)
 for i,r in enumerate(data):r.update(release=str(2026-i) if i<10 else '2016',rating='8')
 seed=dict(version=3,listening=data,collection=[{**r,'entryId':'purchase-'+str(i)} for i,r in enumerate(data)],live=[])
 async with async_playwright() as pw:
  b=await pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);c,p,errors,net,dialogs=await setup(b,seed=seed)
  for area in ['listening','collection']:
   await p.locator('[data-section='+area+']').click();await insights(p);block=p.locator('#'+area+'-insights [data-insight=release]');assert await block.locator('li').count()==10
   assert await block.locator('.insight-fill').first.evaluate('(e)=>e.style.width')=='100%'
   await p.evaluate('area=>window.kept=document.querySelector("#"+area+"-insights [data-insight=release] li")',area)
   button=block.get_by_role('button',name='さらに表示',exact=True);await button.scroll_into_view_if_needed();before=await p.evaluate('scrollY');await button.click();await p.wait_for_timeout(50)
   assert await block.locator('li').count()==11 and await p.evaluate('kept.isConnected');assert await block.locator('.insight-fill').first.evaluate('(e)=>e.style.width')=='5%';assert await block.locator('.insight-fill').last.evaluate('(e)=>e.style.width')=='100%';assert abs(await p.evaluate('scrollY')-before)<=2
   results.append({'area':area,'firstCount':1,'newMaximum':20,'oldFillAfterAppend':'5%','newFill':'100%','oldRowRetained':True,'scrollDrift':await p.evaluate('scrollY')-before})
  assert not errors and not net and not dialogs;await c.close();await b.close()
 (OUT/'paging-scale-results.json').write_text(json.dumps({'status':'passed','cases':results},indent=2)+'\n');print(json.dumps(results))
asyncio.run(main())
