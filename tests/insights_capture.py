"""Operator review images from actual Insights/detail UI, synthetic data only."""
import asyncio
from playwright.async_api import async_playwright
from insights_detail_support import *
async def main():
 async with async_playwright() as pw:
  b=await pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);c,p,errors,net,dialogs=await setup(b);await insights(p);block=await select(p);await more(p,block);await more(p,block)
  async def header(name):
   await block.evaluate('(e)=>window.scrollTo({top:e.getBoundingClientRect().top+scrollY-16,behavior:"instant"})');await p.screenshot(path=str(OUT/name))
  await header('insights-ranking.png');await block.screenshot(path=str(OUT/'insights-score-before-full.png'))
  await open_row(p,'insight-40');await edit(p);await field(p,'rating','10');await save(p);await header('insights-listening-year-preserved.png');await block.screenshot(path=str(OUT/'insights-score-after-full.png'))
  await select(p,'release','2026');await more(p,block);await open_row(p,'insight-35');await p.locator('#view-close').click();await returned(p);assert await block.locator('.insight-year').input_value()=='2026';await header('insights-release-year-preserved.png')
  assert not errors and not net and not dialogs and await p.evaluate('pngCalls')==0;await c.close();await b.close()
 print('PASS review screenshots; actual existing detail/save/return; synthetic data')
asyncio.run(main())
