"""Reproduce the old section-top jump under the same fixture/viewport as the new append path."""
import asyncio,json
from playwright.async_api import async_playwright
from insights_detail_support import *
async def main():
 results=[]
 async with async_playwright() as pw:
  b=await pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
  for revision in ['881c053',None]:
   c,p,errors,net,dialogs=await setup(b,revision=revision);await insights(p);block=p.locator('#listening-insights [data-insight=artists]');btn=block.get_by_role('button',name='さらに表示',exact=True);await btn.scroll_into_view_if_needed();await p.wait_for_timeout(40);before=await p.evaluate('scrollY');await btn.click();await p.wait_for_timeout(80);after=await p.evaluate('scrollY');results.append({'revision':revision or 'working candidate','beforeScrollY':before,'afterScrollY':after,'drift':after-before,'rows':await block.locator('li').count()});assert not errors and not dialogs;await c.close()
  await b.close()
 assert abs(results[0]['drift'])>100 and abs(results[1]['drift'])<=2,results
 (OUT/'paging-comparison.json').write_text(json.dumps(results,indent=2)+'\n');print(json.dumps(results))
asyncio.run(main())
