"""Complement full JA-mobile/EN-desktop workflows with JA-desktop/EN-mobile detail smoke checks."""
import asyncio,json
from playwright.async_api import async_playwright
from insights_detail_support import *
async def main():
 results=[]
 async with async_playwright() as pw:
  b=await pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
  for lang,width in [('ja',1280),('en',393)]:
   c,p,errors,net,dialogs=await setup(b,lang,width);await insights(p);block=await select(p,'release');await more(p,block);await p.evaluate('window.aggBefore=aggregateCalls')
   await open_row(p,'insight-20');assert 'Marker insight-20' in await p.locator('#view-content').inner_text();await p.locator('#view-close').click();await returned(p);assert await p.evaluate('aggregateCalls===aggBefore')
   row=block.locator('.insight-score-row[data-entry-id=insight-25]');await row.scroll_into_view_if_needed();before=await p.evaluate('scrollY');await open_row(p,'insight-25');await edit(p);await field(p,'rating','0');await save(p);assert await block.locator('select').input_value()=='2026' and await block.locator('.insight-switch button').nth(1).get_attribute('aria-pressed')=='true';assert await block.locator('.insight-score-row').count()==30;assert abs(await p.evaluate('scrollY')-before)<150;assert await p.evaluate('pngCalls===0&&adapterObservers===0');assert not errors and not net and not dialogs
   results.append({'lang':lang,'width':width,'releaseYear':'2026','rows':30,'PNGCalls':0,'observerResidue':0});await c.close()
  await b.close()
 (OUT/'details-cross-results.json').write_text(json.dumps({'status':'passed','realDevice':False,'cases':results},indent=2)+'\n');print(json.dumps(results))
asyncio.run(main())
