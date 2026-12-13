"""Carry the same in-flight image into existing details; retain native failure fallback on return."""
import asyncio,json
from playwright.async_api import async_playwright
from insights_detail_support import *
async def main():
 results=[]
 async with async_playwright() as pw:
  b=await pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
  for response in ['success','fail']:
   seed=rows();seed[60].update(photo='',id='synthetic-cold',rating='10')
   c,p,errors,net,dialogs=await setup(b,seed=dict(version=3,listening=seed,collection=[],live=[]),cover=response);await insights(p);block=await select(p);row=block.locator('[data-entry-id=insight-60]');await row.scroll_into_view_if_needed();await p.evaluate('window.carriedArt=document.querySelector(".insight-score-row[data-entry-id=insight-60] .art")');await p.wait_for_function('carriedArt.tagName==="IMG"');await row.click();await p.wait_for_function('document.querySelector("#view-modal").classList.contains("open")');assert await p.evaluate('document.querySelector("#view-content .art")===carriedArt')
   if response=='success':await p.wait_for_function('carriedArt.complete&&carriedArt.naturalWidth===250')
   else:await p.wait_for_function('document.querySelector("#view-content .art.placeholder")')
   await p.locator('#view-close').click();await returned(p)
   assert len(net)==1,net
   if response=='success':assert await row.locator('.art').evaluate('(e)=>e===carriedArt')
   else:assert await row.locator('.art.placeholder').inner_text()=='♫'
   before=len(net)
   for _ in range(5):await row.click();await p.wait_for_function('document.querySelector("#view-modal").classList.contains("open")');await p.locator('#view-close').click();await returned(p)
   assert len(net)==before and await p.evaluate('adapterObservers===0&&pngCalls===0');assert not errors and not dialogs
   results.append({'response':response,'coverRequests':len(net),'repeatedVisits':5,'additionalRequests':0,'observerResidue':0,'PNGCalls':0,'placeholderPreserved':response=='fail'});await c.close()
  await b.close()
 (OUT/'artwork-results.json').write_text(json.dumps({'status':'passed','cases':results,'realDevice':False},indent=2)+'\n');print(json.dumps(results))
asyncio.run(main())
