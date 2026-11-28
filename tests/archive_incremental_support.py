"""Disposable synthetic fixtures and closure access, injected into tests only."""
import base64,functools,hashlib,io,json,threading
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs/archive-incremental-display';OUT.mkdir(exist_ok=True)
BASE='c2e5ce1dac274b43548aefb35ff317e39007f4b9'
AREAS=['listening','collection','live']
SEAM="""const probeCalls={items:0,filters:0},probeItems=items,probeFilters=filters;items=()=>{probeCalls.items++;return probeItems()};filters=()=>{probeCalls.filters++;return probeFilters()};window.incrementalProbe={
 editMemory:()=>{db={...db,[section]:db[section].map((r,i)=>i?r:{...r,memo:(r.memo||'')+' synthetic edit'})};if(typeof invalidateArchiveData==='function')invalidateArchiveData();render()},
 calls:()=>({...probeCalls}),position:()=>typeof captureArchivePosition==='function'?captureArchivePosition():null,
 data:()=>db,settings:()=>settingsQueue,busy:()=>saving||operationBusy||settingsBusy,section:setSection,view,screen:setScreen,render,
 expected:()=>{const groups=new Map();for(const r of items()){const key=groupName(r);if(!groups.has(key))groups.set(key,[]);groups.get(key).push(r.entryId)}return [...groups.values()].flat()},
 commit:async data=>{await settingsQueue;await commitDB(data);render()},
 memory:(data,area='listening')=>{db=migrate(data);if(typeof invalidateArchiveData==='function'){invalidateArchiveData();for(const s of Object.values(archiveViews))Object.assign(s,{limit:50,anchor:null,visited:false,insightsY:0})}$('library').replaceChildren();setSection(area)},
 revision:()=>typeof archiveDataRevision==='undefined'?null:archiveDataRevision,
 state:()=>typeof archiveSnapshot==='undefined'?null:({limit:archiveViews[section].limit,rendered:archiveSnapshot?.rendered,revision:archiveDataRevision,snapshotRevision:archiveSnapshot?.revision}),
 stale:()=>{if(typeof invalidateArchiveData==='function')invalidateArchiveData()},
 inputs:()=>({sort:$('sort').value,group:$('group').value}),
 counts:()=>Object.fromEntries(['listening','collection','live'].map(a=>[a,db[a].length]))
};"""
def injected(source):
 seam="setSection('listening');showStorageState();"
 assert source.count(seam)==1
 return source.replace(seam,SEAM+seam)
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass

def serve(root=ROOT):
 s=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(root)));threading.Thread(target=s.serve_forever,daemon=True).start();return s,f'http://127.0.0.1:{s.server_port}/'
def frames(page):page.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>requestAnimationFrame(r))))')
def open_page(browser,url,source=None,width=393):
 c=browser.new_context(viewport={'width':width,'height':852},locale='en-US',accept_downloads=True,has_touch=width<600)
 c.route('https://**/*',lambda r:r.abort())
 source=injected(source if source is not None else (ROOT/'index.html').read_text())
 c.route(url,lambda r:r.fulfill(body=source,content_type='text/html'))
 p=c.new_page();p.set_default_timeout(20000);errors=[];p.on('pageerror',lambda e:errors.append(str(e)));p.on('dialog',lambda d:d.accept());p.goto(url);p.evaluate('MLAReady');p.evaluate('document.fonts.ready');frames(p)
 return c,p,errors

def image_bank(count=24):
 result=[]
 for i in range(count):
  im=Image.new('RGB',(900,600),(31+i*7%180,42,55));d=ImageDraw.Draw(im)
  for j in range(70):
   x=(j*97+i*31)%900;y=(j*59+i*37)%600;d.rectangle((x,y,min(899,x+40+j%70),min(599,y+30+j%80)),fill=((i*19+j*29)%256,(j*31+i*11)%256,(j*13+i*23)%256))
  d.text((30,30),'SYNTHETIC MLA '+str(i),fill='white');b=io.BytesIO();im.save(b,'JPEG',quality=65)
  result.append(b.getvalue())
 return result

def dataset(n,areas=AREAS,photos=False,bank=None):
 bank=bank or ([image_bank(1)[0]] if photos else [])
 result={'version':3,'listening':[],'collection':[],'live':[],'synthetic':'No personal data'}
 for area in areas:
  for i in range(n):
   date='' if i%11==0 else '2024' if i%13==0 else '2024-02' if i%17==0 else f'{2020+i%7}-{1+i%12:02}-{1+i%28:02}'
   r=dict(entryId=f'synthetic-{area}-{i}',title=f'合成 {area} {i:04} & Album',artist=f'Artist {i%17}',id='',date=date,release='' if i%19==0 else str(1990+i%32) if i%3 else f'{1990+i%32}-02-12',added='2026-11-01T12:00:00Z',rating='' if i%7==0 else str((i%51)/5),genre=f'Genre {i%9}, Jazz',label=f'Label {i%13}, Shared',tags=[f'Tag {i%7}','shared'],memo='Synthetic notes\n日本語 / English',custom={'keep':[i,True]})
   if area=='collection':r.update(store=f'Store {i%11}',format=['CD','Vinyl','Digital'][i%3],price=str(i*10),condition='New')
   if area=='live':
    for k in ['artist','release','genre','label','id']:r.pop(k,None)
    r.update(venue=f'Venue {i%13}',artists=[f'Artist {i%17}',f'Artist {i%7}'])
   if photos and i%5==0:
    # A distinct byte sequence per record, with ordinary JPEG decoding and 900px dimensions.
    data=bank[i%len(bank)]+b'\nMLA-SYNTHETIC-'+area.encode()+b'-'+str(i).encode()
    r['photo']='data:image/jpeg;base64,'+base64.b64encode(data).decode()
   result[area].append(r)
 return result

def ids(page):return page.locator('#library [data-entry-id]').evaluate_all('els=>els.map(e=>e.dataset.entryId)')
def complete(page):
 return page.evaluate("""async()=>{let sizes=[document.querySelectorAll('#library [data-entry-id]').length];while(!document.querySelector('#archive-more-actions').hidden){const b=document.querySelector('#archive-more');b.click();await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>requestAnimationFrame(r))));sizes.push(document.querySelectorAll('#library [data-entry-id]').length)}return sizes}""")

def export_bytes(page,kind):
 page.evaluate('incrementalProbe.settings()')
 with page.expect_download() as e:page.locator('#export-'+kind).click()
 return Path(e.value.path()).read_bytes()

def file_hashes(root):return {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(root.iterdir()) if p.is_file()}

def choose(page,selector,value):
 page.locator(selector).evaluate("(el,value)=>{el.value=value;if(el.value!==value)throw Error('missing option ' + value);el.dispatchEvent(new Event('change',{bubbles:true}))}",value)
