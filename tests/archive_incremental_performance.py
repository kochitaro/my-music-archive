"""Pinned main/current under identical fixtures; isolated contexts and bounded runs.
No real MusicBrainz/CAA requests. A shared local JPEG supplies synthetic CAA covers.
"""
import argparse,csv,statistics,time,subprocess,json,io,base64,platform
from collections import defaultdict
from pathlib import Path
from playwright.sync_api import sync_playwright
from archive_incremental_support import *

MEASURE="""async code=>{const start=performance.now();eval(code);const sync=performance.now()-start;document.querySelector('#library').getBoundingClientRect();const layout=performance.now()-start;await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));return {sync,layout,settled:performance.now()-start,dom:document.querySelectorAll('*').length,cards:document.querySelectorAll('#library .tile,#library .listrow').length,heap:performance.memory?.usedJSHeapSize,actualMode:document.querySelector('#library .listrow')?'list':'grid'}}"""

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--counts',type=int,nargs='+',default=[100,200,500,1000,3000]);parser.add_argument('--repeats',type=int,default=3);args=parser.parse_args();server,url=serve();bank=image_bank(24)
 # The URL is constant in both versions so test-transport/image-cache growth cannot dominate.
 cover=Image.new('RGB',(250,250),(62,76,93));buf=io.BytesIO();cover.save(buf,'JPEG',quality=70);(OUT/'synthetic-cover.jpg').write_bytes(buf.getvalue())
 coverURL=url+'docs/archive-incremental-display/synthetic-cover.jpg'
 baseline=subprocess.check_output(['git','show',BASE+':index.html'],cwd=ROOT,text=True)
 sources={v:injected(src).replace("'https://coverartarchive.org/release-group/'+encodeURIComponent(r.id)+'/front-250'",json.dumps(coverURL)) for v,src in [('main',baseline),('incremental',(ROOT/'index.html').read_text())]}
 rows=[];boot=[];errors=[]
 meta={'currentSourceSHA256':hashlib.sha256((ROOT/'index.html').read_bytes()).hexdigest(),'mainSourceSHA256':hashlib.sha256(baseline.encode()).hexdigest(),'fontSHA256':hashlib.sha256((ROOT/'josefin-sans.woff2').read_bytes()).hexdigest(),'dateUTC':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'platform':platform.platform(),'viewport':[393,852],'repeats':args.repeats,'records':'N in measured area; one record in each other area','photos':'20% of measured records have distinct 900x600 JPEG byte sequences; 24 procedural image bases, ordinary quality 65 JPEG; no personal images','CAA':'same local 250px JPEG URL in both versions; runtime src only rewritten in intercepted test HTML; native loading attributes unchanged','font':'repository Josefin Sans woff2 loaded locally','isolation':'fresh browser context per version/area/mode/photo/N; reload per repeat; close after case','timing':'JS handler synchronous; forced layout; two rAF. Startup to selected area/mode includes any necessary area/view switch. editRedraw excludes storage publication. mode is the starting layout; actualMode records the layout at each operation. All values ms; memory is JS heap only.'}
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--enable-precise-memory-info']);meta['browser']=b.version
  for n in args.counts:
   for photos in [False,True]:
    for area in AREAS:
     data=dataset(n,areas=[area],photos=photos,bank=bank)
     for other in AREAS:
      if other!=area:data[other]=dataset(1,areas=[other])[other]
     for a in ['listening','collection']:
      for i,r in enumerate(data[a]):r['id']='synthetic-release-'+str(i)
     for mode in ['grid','list']:
      for version,source in sources.items():
       c=b.new_context(viewport={'width':393,'height':852},locale='en-US');c.route('https://**/*',lambda r:r.abort());c.route(url,lambda r,request,s=source:r.fulfill(body=s,content_type='text/html'));p=c.new_page();p.set_default_timeout(20000);p.on('pageerror',lambda e:errors.append(str(e)));p.goto(url);p.evaluate('MLAReady');p.evaluate('(d)=>incrementalProbe.commit(d)',data)
       for rep in range(args.repeats):
        p.reload(wait_until='domcontentloaded');p.evaluate('MLAReady');p.evaluate('document.fonts.ready');p.evaluate('([a,m])=>{incrementalProbe.section(a);incrementalProbe.view(m)}',[area,mode]);frames(p);boot.append(dict(n=n,photos=photos,area=area,mode=mode,version=version,rep=rep,ms=p.evaluate('performance.now()')))
        operations=[('initial','incrementalProbe.render()')]
        if version=='incremental':operations.append(('more100',"document.querySelector('#archive-more').click()"))
        else:operations.append(('fullRedraw','incrementalProbe.render()'))
        operations += [('sort',"document.querySelector('#sort').value='date-asc';document.querySelector('#sort').dispatchEvent(new Event('change'))"),('filter',"document.querySelector('#tag-filter').value='Tag 1';document.querySelector('#tag-filter').dispatchEvent(new Event('change'))"),('clear',"document.querySelector('#tag-filter').value='';document.querySelector('#tag-filter').dispatchEvent(new Event('change'))"),('view',"incrementalProbe.view('"+('list' if mode=='grid' else 'grid')+"')"),('editRedraw',"incrementalProbe.editMemory()")]
        for op,code in operations:
         r=p.evaluate(MEASURE,code);rows.append(dict(n=n,photos=photos,area=area,mode=mode,version=version,rep=rep,op=op,**r))
        # Switch away then time a return to the measured area; no data changes.
        other='collection' if area=='listening' else 'listening';p.evaluate('(a)=>incrementalProbe.section(a)',other);frames(p);r=p.evaluate(MEASURE,'incrementalProbe.section('+json.dumps(area)+')');rows.append(dict(n=n,photos=photos,area=area,mode=mode,version=version,rep=rep,op='section',**r))
        (OUT/'performance-raw.json').write_text(json.dumps(dict(meta=meta,rows=rows,startups=boot,pageErrors=errors),indent=2))
       c.close();print('DONE',n,photos,area,mode,version,flush=True)
  b.close()
 server.shutdown()
 grouped=defaultdict(list)
 keys=['n','photos','area','mode','version','op']
 for r in rows:grouped[tuple(r[k] for k in keys)].append(r)
 fields=keys+['runs','syncMs','layoutMs','twoRAFMs','DOM','cards','JSHeapMiB','actualMode']
 with (OUT/'performance-medians.csv').open('w') as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
  for k,v in grouped.items():w.writerow(dict(zip(keys,k),runs=len(v),syncMs=statistics.median(r['sync'] for r in v),layoutMs=statistics.median(r['layout'] for r in v),twoRAFMs=statistics.median(r['settled'] for r in v),DOM=statistics.median(r['dom'] for r in v),cards=statistics.median(r['cards'] for r in v),JSHeapMiB=statistics.median(r['heap'] for r in v)/1048576,actualMode=v[0]['actualMode']))
 assert not errors,errors;print('COMPLETE',len(rows),len(boot),flush=True)
if __name__=='__main__':main()
