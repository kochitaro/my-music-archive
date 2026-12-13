"""Synthetic browser fixtures for Insights detail and incremental paging."""
import asyncio,base64,io,json,mimetypes,os,subprocess
from pathlib import Path
from datetime import datetime,timezone
from urllib.parse import urlsplit
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
OUT=Path(os.environ.get('MLA_INSIGHTS_EVIDENCE_DIR',str(ROOT/'docs/insights-detail')));OUT.mkdir(parents=True,exist_ok=True)
ORIGIN='https://insights-details.invalid';KEY='my-music-archive-pilot-v03'
f=io.BytesIO();Image.new('RGB',(250,250),'#97c4ce').save(f,format='PNG');PNG=f.getvalue();PHOTO='data:image/png;base64,'+base64.b64encode(PNG).decode()
def rows(n=75):
 r=[dict(entryId='insight-'+str(i),id='',title='Synthetic Album '+str(i),artist='Artist '+str(i%45),rating='' if n>1 and i==n-1 else str(round(10-i%70*.1,1)),date='2026-12-02',release='2026',photo=PHOTO,memo='Marker insight-'+str(i),genre='Genre '+str(i%40),label='Label '+str(i%40),tags=['Tag '+str(i%40)]) for i in range(n)]
 for i in [20,21]:
  if len(r)>i:r[i].update(id='same-musicbrainz-id',title='Identical Album',artist='Same Artist',rating='8',photo=PHOTO,date='2026-11-'+str(i-18).zfill(2))
 return r
async def setup(browser,lang='ja',width=393,n=75,seed=None,revision=None,cover=None):
 c=await browser.new_context(viewport={'width':width,'height':852},has_touch=width<600,service_workers='block');p=await c.new_page();errors=[];network=[];dialogs=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 async def dialog(d):dialogs.append(d.message);await d.accept()
 p.on('dialog',dialog)
 def asset(name):return subprocess.check_output(['git','show',revision+':'+name],cwd=ROOT) if revision else (ROOT/name).read_bytes()
 source=asset('insights.js').decode().replace('function aggregate(records,area){','function aggregate(records,area){window.aggregateCalls=(window.aggregateCalls||0)+1;').replace(' let snapshot=snapshots.get(records);',' window.insightRenders=(window.insightRenders||[]);insightRenders.push({area,onlyId,appendFrom:typeof appendFrom==="undefined"?null:appendFrom});let snapshot=snapshots.get(records);')
 async def route(r):
  u=urlsplit(r.request.url)
  if u.netloc!='insights-details.invalid':
   network.append(r.request.url)
   if u.netloc=='coverartarchive.org' and cover is not None:
    await asyncio.sleep(1.6)
    try:await r.fulfill(status=404 if cover=='fail' else 200,body=b'missing' if cover=='fail' else PNG,content_type='image/png')
    except Exception:pass
   else:await r.abort()
   return
  name=u.path.lstrip('/') or 'index.html'
  if name=='seed':await r.fulfill(body='<html></html>',content_type='text/html');return
  f=ROOT/name
  if not f.is_file():await r.fulfill(status=404,body='missing');return
  await r.fulfill(body=source if name=='insights.js' else asset(name),content_type=(mimetypes.guess_type(name)[0] or 'application/octet-stream')+('; charset=utf-8' if name.endswith(('.html','.js','.css')) else ''))
 await c.route('**/*',route);await p.clock.set_fixed_time(datetime(2026,12,12,12,tzinfo=timezone.utc));await p.goto(ORIGIN+'/seed')
 seed=seed or dict(version=3,listening=rows(n),collection=[],live=[])
 await p.evaluate('([key,seed,lang])=>{localStorage.setItem(key,JSON.stringify(seed));localStorage.setItem("mma-ui-language",lang);localStorage.setItem("umami.disabled","1")}',[KEY,seed,lang]);await p.goto(ORIGIN+'/');await p.evaluate('MLAReady')
 await p.evaluate('''()=>{window.pngCalls=0;const render=MLAReportsRenderer.render;MLAReportsRenderer.render=(...a)=>{pngCalls++;return render(...a)};window.adapterObservers=0;const MO=MutationObserver;window.MutationObserver=function(fn){const o=new MO(fn),observe=o.observe.bind(o),disconnect=o.disconnect.bind(o);let tracked=false;o.observe=(target,...a)=>{if(target.id==='view-modal'&&!tracked){tracked=true;adapterObservers++}return observe(target,...a)};o.disconnect=()=>{if(tracked){tracked=false;adapterObservers--}disconnect()};return o}}''')
 return c,p,errors,network,dialogs
async def insights(p):await p.locator('#insights-screen').click();await p.wait_for_timeout(50)
async def select(p,mode='date',year='2026'):
 block=p.locator('#listening-insights [data-insight=score]');await block.locator('.insight-switch button').nth(int(mode=='release')).click();await block.locator('.insight-year').select_option(year);return block
async def more(p,block):await block.get_by_role('button',name='さらに表示' if await p.locator('html').get_attribute('lang')=='ja' else 'Show more',exact=True).click()
async def open_row(p,id):
 row=p.locator('.insight-score-row[data-entry-id="'+id+'"]');
 while not await row.count():await more(p,p.locator('#listening-insights [data-insight=score]'))
 await row.scroll_into_view_if_needed();await row.click();await p.wait_for_function('document.querySelector("#view-modal").classList.contains("open")');return row
async def returned(p):await p.wait_for_function('!document.querySelector("#view-modal").classList.contains("open")&&!document.querySelector("#modal").classList.contains("open")&&!document.querySelector("main.shell").inert');await p.wait_for_timeout(60)
async def edit(p):await p.locator('#view-edit').click();await p.wait_for_function('document.querySelector("#modal").classList.contains("open")')
async def field(p,id,value):
 if id in ['date','release-edit']:
  a=(value.split('-')+['',''])[:3];controls=p.locator('#'+id+'-parts .date-part');await controls.nth(0).fill(a[0]);await controls.nth(1).select_option(a[1]);
  if not await controls.nth(2).is_disabled():await controls.nth(2).select_option(a[2])
 elif id=='rating' and value in ['0','10']:await p.locator('.rating-widget[data-target=rating] .star-rating').press('Home' if value=='0' else 'End')
 else:await p.locator('#'+id).evaluate('(e,v)=>{e.value=v;e.dispatchEvent(new Event("input",{bubbles:true}));e.dispatchEvent(new Event("change",{bubbles:true}))}',value)
async def save(p):await p.locator('#save').click();await returned(p)
