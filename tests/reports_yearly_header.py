"""Period detail expansion and equal Yearly top row: baseline pixels and summary invariants."""
import asyncio,base64,io,json,mimetypes,subprocess
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urlsplit
from PIL import Image,ImageChops
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'docs/reports-period-details';OUT.mkdir(exist_ok=True)
BASE='e4675f917ac84d3dcd868f7a34ddfed815ae0901';ORIGIN='https://yearly-header.invalid'
source=(ROOT/'reports.js').read_text().replace('url=nextURL;prepared=result.file;','window.latestHeaderReport={model,snapshot,file:result.file,trace:result.trace};url=nextURL;prepared=result.file;')
results=[];errors=[];external=[]
def pixels(value):return Image.open(io.BytesIO(base64.b64decode(value['png']))).convert('RGB')
def same(a,b):assert ImageChops.difference(a,b).getbbox() is None
def check_summary(old,new,mode):
 yearly=mode=='yearly';left=48 if yearly else 70;right=1080-left;numberSize=54 if yearly else 76;labelSize=26 if yearly else 30;numberY=198 if yearly else 272;gap=18 if yearly else 20;upper=140 if yearly else 179;lower=210 if yearly else 291
 beforeNumbers=[t for t in old['drawn'] if t['font']==str(numberSize)+'px sans-serif' and t['y']==numberY];numbers=[t for t in new['drawn'] if t['font']==str(numberSize)+'px sans-serif' and t['y']==numberY];labels=[t for t in new['drawn'] if t['text'] in ['Albums','Artists']];assert [t['text'] for t in numbers]==[t['text'] for t in beforeNumbers]
 assert len(numbers)==len(labels)==2
 for i,(number,label) in enumerate(zip(numbers,labels)):
  expected=(left+540)/2 if i==0 else (540+right)/2;assert abs((number['x']+label['x']+label['width'])/2-expected)<.001
  assert abs(label['x']-(number['x']+number['width'])-gap)<.001;assert label['font']==str(labelSize)+'px sans-serif';assert number['color']=='#f0f1f3' and label['color']=='#a1adbc'
  assert number['x']>=(left if i==0 else 540) and label['x']+label['width']<=(540 if i==0 else right)
 lines=new['rules'];horizontal=[r for r in lines if r['x1']!=r['x2'] and r['y'] in [upper,lower]];assert len(horizontal)==2
 assert all(r['x1']==left and r['x2']==right and r['width']==1.5 and r['color']=='#414d5d' for r in horizontal)
 vertical=[r for r in lines if r['x1']==r['x2']];assert len(vertical)==1;v=vertical[0];assert v['x1']==540 and v['width']==1.5 and v['color']=='#414d5d' and v['y']>upper+5 and v['y2']<lower-5
 assert lower-max(t['bottom'] for t in numbers+labels)>=10
 heading=next(t for t in new['drawn'] if t['text'].startswith('Top Albums'));assert heading['top']-lower>=12
 for t in numbers+labels:assert t['top']>=v['y'] and t['bottom']<=v['y2']

async def main():
 async with async_playwright() as pw:
  b=await pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
  async def setup(lang='ja',width=393):
   c=await b.new_context(viewport={'width':width,'height':852},has_touch=width<600,service_workers='block');p=await c.new_page();p.on('pageerror',lambda e:errors.append(str(e)))
   async def route(r):
    u=urlsplit(r.request.url)
    if u.netloc!='yearly-header.invalid':external.append(r.request.url);await r.abort();return
    name=u.path.lstrip('/') or 'index.html';f=ROOT/name
    await r.fulfill(body=source if name=='reports.js' else f.read_bytes(),content_type=mimetypes.guess_type(name)[0] or 'application/octet-stream')
   await c.route('**/*',route);await p.add_init_script("localStorage.setItem('umami.disabled','1')");await p.clock.set_fixed_time(datetime(2026,12,12,12,tzinfo=timezone.utc));await p.goto(ORIGIN+'/');await p.evaluate('MLAReady');await p.add_script_tag(content=(ROOT/'tests/report-fixtures.js').read_text())
   await p.evaluate("""lang=>{document.getElementById('ui-language').value=lang;document.getElementById('ui-language').dispatchEvent(new Event('change'));window.headerRows=year=>{const titles=['静かな軌道','Across the Pale Horizon','記憶の風景','夜明けのかけら','The Shape of Silence','Echoes at Dawn','光と影の間','Letters to Winter','An Open Window','マリアード・ベイビー'];return Array.from({length:12},(_,i)=>({entryId:year+'-row-'+i,date:year+'-12-01',release:String(i<10?year:year-1),rating:'8.6',title:titles[i%10],artist:i%2?'Imaginary Ensemble':'架空の演奏家',photo:syntheticCover(i%5)}))};window.rows=[...headerRows(2026),...headerRows(2025)];window.shared=[];window.rendererCalls=0;const render=MLAReportsRenderer.render;MLAReportsRenderer.render=async opts=>{rendererCalls++;if(window.holdHeader){window.holdHeader=false;await new Promise(resolve=>window.releaseHeader=resolve)}return render(opts)};Object.defineProperty(navigator,'canShare',{configurable:true,value:()=>true});Object.defineProperty(navigator,'share',{configurable:true,value:({files})=>{shared.push({file:files[0],active:navigator.userActivation.isActive});return Promise.resolve()}})}""",lang)
   return c,p
  async def ready(p):await p.wait_for_function("document.querySelector('.report-share')&&!document.querySelector('.report-share').disabled")
  c,p=await setup();await p.evaluate('window.currentHeaderRenderer=MLAReportsRenderer');await p.add_script_tag(content=subprocess.check_output(['git','show',BASE+':reports-renderer.js'],cwd=ROOT).decode());await p.evaluate('window.baselineHeaderRenderer=MLAReportsRenderer;window.MLAReportsRenderer=currentHeaderRenderer')
  await p.evaluate("""()=>window.captureHeader=async(renderer,model,score)=>{
   const resources=renderer.createResources(),drawn=[],rules=[],proto=CanvasRenderingContext2D.prototype,names=['fillText','beginPath','moveTo','lineTo','stroke'],saved=Object.fromEntries(names.map(n=>[n,proto[n]])),paths=new WeakMap();
   proto.fillText=function(text,x,y,...rest){if(this.canvas.width===1080){const m=this.measureText(text);drawn.push({text:String(text),x,y,font:this.font,color:this.fillStyle,width:m.width,top:y-m.actualBoundingBoxAscent,bottom:y+m.actualBoundingBoxDescent})}return saved.fillText.call(this,text,x,y,...rest)};
   proto.beginPath=function(...args){paths.set(this,[]);return saved.beginPath.apply(this,args)};
   for(const name of ['moveTo','lineTo'])proto[name]=function(x,y){paths.get(this)?.push({x,y});return saved[name].call(this,x,y)};
   proto.stroke=function(...args){const path=paths.get(this);if(this.canvas.width===1080&&path?.length===2&&(path[0].y===path[1].y||path[0].x===path[1].x))rules.push({y:path[0].y,y2:path[1].y,x1:path[0].x,x2:path[1].x,width:this.lineWidth,color:this.strokeStyle});return saved.stroke.apply(this,args)};
   let result;try{result=await renderer.render({model,score,resources})}finally{for(const name of names)proto[name]=saved[name];resources.dispose()}
   const png=await new Promise(resolve=>{const r=new FileReader();r.onload=()=>resolve(r.result.split(',')[1]);r.readAsDataURL(result.file)});return {png,trace:result.trace,drawn,rules}
  }""")
  # Compare every Weekly/Monthly filter/score combination against the exact requested base.
  for mode in ['weekly','monthly']:
   for filtered in [False,True]:
    for score in [False,True]:
     pair=await p.evaluate("""async({mode,filtered,score})=>{const range=MLAReportsModel.period(mode,'2026-12-01','2026-12-12'),model=MLAReportsModel.summarize(rows,range,{releaseOnly:filtered});return [await captureHeader(baselineHeaderRenderer,model,score),await captureHeader(currentHeaderRenderer,model,score)]}""",{'mode':mode,'filtered':filtered,'score':score});old,new=pair;before,after=pixels(old),pixels(new);same(before,after);assert old['trace']==new['trace'];check_summary(old,new,mode)
     if not filtered and score:
      (OUT/(mode+'-before.png')).write_bytes(base64.b64decode(old['png']));(OUT/(mode+'-after.png')).write_bytes(base64.b64decode(new['png']))
     results.append({'case':'Weekly/Monthly summary change; all other pixels identical','mode':mode,'filtered':filtered,'score':score,'before':{'drawn':old['drawn'],'rules':old['rules']},'after':{'drawn':new['drawn'],'rules':new['rules']}})
  for year,n in [(2026,0),(2026,1),(2026,4),(2026,10),(2025,10)]:
   for filtered in [False,True]:
    for score in [False,True]:
     pair=await p.evaluate("""async({year,n,filtered,score})=>{const range=MLAReportsModel.period('yearly',year+'-12-01','2026-12-12'),model=MLAReportsModel.summarize(headerRows(year).slice(0,n),range,{releaseOnly:filtered});return [await captureHeader(baselineHeaderRenderer,model,score),await captureHeader(currentHeaderRenderer,model,score)]}""",{'year':year,'n':n,'filtered':filtered,'score':score})
     old,new=pair;oldpng,newpng=pixels(old),pixels(new);assert newpng.size==(1080,1512);same(oldpng.crop((0,1420,1080,1512)),newpng.crop((0,1420,1080,1512)))
     if filtered:
      same(oldpng,newpng);assert old['trace']==new['trace']
      assert len([r for r in new['rules'] if r['x1']==r['x2']])==0
      assert [r['y'] for r in new['rules'] if r['width']==1.5]==[128,1420]
      top=new['trace']['cards'][:3]
      assert all(c['size']==296 and c['rankSize']==32 for c in top)
      for field in ['y','rankY','titleY','scoreY']:assert len({c[field] for c in top})<=1
      if len(top)==3:assert top[1]['x']-top[0]['x']-296==top[2]['x']-top[1]['x']-296==48
     else:
      check_summary(old,new,'yearly');same(oldpng.crop((0,0,1080,265)),newpng.crop((0,0,1080,265)))
      top=new['trace']['cards'][:3];assert all(c['size']==264 and c['rankSize']==32 for c in top)
      for field in ['y','rankY','titleY','scoreY']:assert len({c[field] for c in top})<=1
      if len(top)==3:assert top[1]['x']-top[0]['x']-264==top[2]['x']-top[1]['x']-264==96
     texts=[d['text'] for d in new['drawn']];assert not any('In Progress' in t or ' — ' in t for t in texts)
     if filtered:assert 'AOTY '+str(year) in texts and not any('Top Albums' in t or 'Releases Only' in t for t in texts) and not any(t in texts for t in ['Albums','Artists','Yearly Listening Report'])
     else:assert all(t in texts for t in ['Yearly Listening Report',str(year),'Albums','Artists','Top Albums']) and not any('AOTY' in t for t in texts)
     title=next(t for t in new['drawn'] if t['text']==('AOTY '+str(year) if filtered else 'Yearly Listening Report'));assert title['font']==('76px sans-serif' if filtered else '48px sans-serif');assert title['x']+title['width']<=1032
     assert [r['rank'] for r in new['trace']['cards']]==list(range(1,n+1))
     for before,after in zip(old['trace']['cards'],new['trace']['cards']):
      for key in ['titleSize','artistSize','rank','rankingRank','starSize']:assert before[key]==after[key],key
      if filtered or after['group']>0:
       for key in ['size','titleRows','artistRows']:assert before[key]==after[key],key
      if score:assert after['artistEnd']<after['scoreY']
     for line in new['trace']['rowRules']:
      afterGroup=line['afterGroup']+1;rankGlyphs=[t for t in new['drawn'] if t['text'] in [str(c['rank']) for c in new['trace']['cards'] if c['group']==afterGroup] and t['font']=='24px sans-serif'];assert min(t['top'] for t in rankGlyphs)-line['y']>=7
      beforeCards=[c for c in new['trace']['cards'] if c['group']==line['afterGroup']]
      if score:assert line['y']-max(c['scoreY']+c['starSize'] for c in beforeCards)>=8
     if n:
      firstRank=next(t for t in new['drawn'] if t['text']=='1' and t['font']=='32px sans-serif');lastHeader=title if filtered else next(t for t in new['drawn'] if t['text']=='Top Albums');assert firstRank['top']>lastHeader['bottom']+10
      if filtered:assert new['rules'][0]['y']-title['bottom']>=24 and firstRank['top']-new['rules'][0]['y']>=10
     assert all(t['x']>=0 and t['x']+t['width']<=1081 for t in new['drawn'])
     if n==10 and filtered:
      assert [c['size'] for c in new['trace']['cards']]==[296,296,296,240,240,240,212,212,212,212]
      assert new['trace']['cards'][9]['titleRows']==['マリアード・ベイ','ビー']
     if year==2026 and n==10:
      name=('aoty' if filtered else 'yearly')+('' if score else '-no-scores');(OUT/(name+'-before.png')).write_bytes(base64.b64decode(old['png']));(OUT/(name+'-after.png')).write_bytes(base64.b64decode(new['png']))
     results.append({'case':'Yearly header baseline comparison','year':year,'rated':n,'filtered':filtered,'score':score,'before':{'drawn':old['drawn'],'cards':old['trace']['cards'],'rules':old['rules']},'after':{'drawn':new['drawn'],'cards':new['trace']['cards'],'rules':new['rules']}})
  for mode in ['weekly','monthly','yearly']:
   for count in [0,7,42,428,1234,12345,1234567,99999999]:
    pair=await p.evaluate("""async({mode,count})=>{const range=MLAReportsModel.period(mode,'2026-12-01','2026-12-12'),model={...MLAReportsModel.summarize(headerRows(2026).slice(0,1),range),total:count,artists:count};return [await captureHeader(baselineHeaderRenderer,model,true),await captureHeader(currentHeaderRenderer,model,true)]}""",{'mode':mode,'count':count});check_summary(pair[0],pair[1],mode);results.append({'case':'synthetic aggregate digit stress','mode':mode,'count':count,'drawn':pair[1]['drawn'],'rules':pair[1]['rules']})
  await c.close()
  # The unchanged report UI still shows its original metrics/heading, with current prepared PNG sharing.
  for lang,width in [('ja',393),('en',1280)]:
   c,p=await setup(lang,width);await p.evaluate("MLAReports.open({mode:'yearly',getRecords:()=>rows,getLanguage:()=>document.getElementById('ui-language').value})");await ready(p)
   assert await p.locator('.report-metrics dd').all_text_contents()==['12','2'];assert await p.locator('.report-top-albums h3').inner_text()=='Top Albums'
   await p.evaluate('window.oldHeaderFile=latestHeaderReport.file;window.holdHeader=true');await p.locator('#report-release-only').check();assert await p.locator('.report-share').is_disabled();await p.locator('.report-share').evaluate('(el)=>el.onclick()');assert await p.evaluate('shared.length')==0
   await p.wait_for_function('typeof releaseHeader==="function"');await p.evaluate('releaseHeader()');await ready(p);assert await p.evaluate('latestHeaderReport.file!==oldHeaderFile');assert await p.locator('.report-metrics dd').all_text_contents()==['10','2'];assert await p.locator('.report-top-albums h3').inner_text()=='Top Albums (2026 Releases Only)';assert await p.locator('#report-release-only').is_checked()
   await p.locator('.report-share').click();await ready(p);assert await p.evaluate('shared.at(-1).active&&shared.at(-1).file===latestHeaderReport.file');assert await p.evaluate("async()=>{const a=new Uint8Array(await latestHeaderReport.file.arrayBuffer()),b=new Uint8Array(await(await fetch(document.querySelector('.report-preview').src)).arrayBuffer());return a.length===b.length&&a.every((v,i)=>v===b[i])}")
   await p.evaluate("window.keptHeaderFile=latestHeaderReport.file;Object.defineProperty(navigator,'share',{configurable:true,value:()=>Promise.reject(new DOMException('cancel','AbortError'))})");await p.locator('.report-share').click();await ready(p);assert await p.locator('.report-status').is_hidden() and await p.evaluate('latestHeaderReport.file===keptHeaderFile')
   await p.evaluate("Object.defineProperty(navigator,'share',{configurable:true,value:()=>Promise.reject(new Error('synthetic failure'))})");await p.locator('.report-share').click();await ready(p);assert not await p.locator('.report-status').is_hidden() and await p.locator('.report-preview').is_visible()
   await p.locator('#report-score').uncheck();assert await p.locator('.report-share').is_disabled();await ready(p);assert not await p.locator('.report-rating').count();assert await p.locator('.report-top-albums h3').inner_text()=='Top Albums (2026 Releases Only)'
   picker=p.locator('.report-period-picker');await picker.fill('2025');await picker.press('Tab');await ready(p);assert await p.evaluate('latestHeaderReport.model.releaseYear')==2025;assert await p.locator('.report-top-albums h3').inner_text()=='Top Albums (2025 Releases Only)'
   await p.locator('#report-release-only').uncheck();await ready(p);assert await p.locator('.report-metrics dd').all_text_contents()==['12','2'];assert await p.locator('.report-top-albums h3').inner_text()=='Top Albums';await p.locator('.report-close').click();results.append({'case':'unchanged UI, filter switch, stale sharing guard, preview/File equality, activation, cancellation, failure, scores and past year','language':lang,'width':width});await c.close()
  await b.close()
 assert not errors and not external,(errors,external)
 # Protect the model/assets and normalize only the intentional controller eligibility/count/focus changes.
 protected={}
 for name in ['reports.css','reports-model.js','archive-store.js','analytics.js','terms.html','privacy.html']:
  data=(ROOT/name).read_bytes();assert data==subprocess.check_output(['git','show',BASE+':'+name],cwd=ROOT),name;protected[name]='byte identical'
 assert (ROOT/'index.html').read_bytes().replace(b'reports.js?v=20261212-reports-13',b'reports.js?v=20261212-reports-09').replace(b'MLAReports?.VERSION!==9',b'MLAReports?.VERSION!==8').replace(b'reports-renderer.js?v=20261212-reports-13',b'reports-renderer.js?v=20261212-reports-12')==subprocess.check_output(['git','show',BASE+':index.html'],cwd=ROOT)
 ui=(ROOT/'reports.js').read_text().replace('const VERSION=9;','const VERSION=8;').replace("if(typeof openRecord==='function'){","if(model.range.mode==='yearly'&&typeof openRecord==='function'){").replace("if(closed||detailPending||sharing||!prepared||typeof openRecord!=='function')","if(closed||detailPending||sharing||!prepared||range.mode!=='yearly'||typeof openRecord!=='function')").replace("(b.range.mode==='yearly'&&b.releaseOnly||","(b.releaseOnly||").replace('summary,[tabindex="0"]', 'summary')
 assert ui.encode()==subprocess.check_output(['git','show',BASE+':reports.js'],cwd=ROOT),'Controller changes limited to mode eligibility, totals visibility and version'
 (OUT/'header-results.json').write_text(json.dumps({'status':'passed','baseline':BASE,'cases':results,'protected':protected,'pageErrors':errors,'externalRequests':external,'realDeviceAcceptance':False},ensure_ascii=False,indent=2)+'\n');print('PASS: 8 W/M full pixel comparisons;AOTY full pixels;Yearly264 top row;24 digit layouts;ja/en UI/share;scoped controller changes')
asyncio.run(main())
