"""AOTY-only ordinal, Japanese wrapping and margins; previous renderer comparison."""
import asyncio,base64,json,mimetypes,subprocess,os
from pathlib import Path
from urllib.parse import urlsplit
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[1];OUT=Path(os.environ.get('MLA_REPORT_EVIDENCE_DIR',str(ROOT/'docs/reports-detail-final')))
BASE='dc18f9fc9e078e48b9b6236ca49297f77b342983'
async def main():
 results=[]
 async with async_playwright() as pw:
  b=await pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);p=await b.new_page()
  async def route(r):
   u=urlsplit(r.request.url);assert u.netloc=='aoty-final.invalid'
   if u.path=='/':await r.fulfill(body='<html></html>',content_type='text/html');return
   f=ROOT/u.path.lstrip('/');await r.fulfill(body=f.read_bytes(),content_type=mimetypes.guess_type(str(f))[0] or 'application/octet-stream')
  await p.route('**/*',route);await p.goto('https://aoty-final.invalid/')
  for name in ['insights.js','reports-model.js','tests/report-fixtures.js']:await p.add_script_tag(content=(ROOT/name).read_text())
  await p.add_script_tag(content=subprocess.check_output(['git','show',BASE+':reports-renderer.js'],cwd=ROOT).decode());await p.evaluate('window.previousRenderer=MLAReportsRenderer')
  await p.add_script_tag(content=(ROOT/'reports-renderer.js').read_text())
  for filtered in [False,True]:
   for score in [True,False]:
    value=await p.evaluate("""async({filtered,score})=>{
     const range=MLAReportsModel.period('yearly','2026-12-12','2026-12-12');
     const rows=Array.from({length:12},(_,i)=>({entryId:'final-'+i,date:'2026-01-01',release:'2026',rating:'8.6',title:i===9?'マリアード・ベイビー':i===8?'冬の記憶、（光と音楽）':i%2?'An Imaginary Journey Across the Sea':'架空の音楽と記憶の風景を巡る旅',artist:i%2?'Imaginary Ensemble / 架空の楽団':'架空の演奏家たち',photo:syntheticCover(i%5)}));
     const model=MLAReportsModel.summarize(rows,range,{releaseOnly:filtered}),observations=[];
     for(const renderer of [previousRenderer,MLAReportsRenderer]){
      const resources=renderer.createResources(),drawn=[],fill=CanvasRenderingContext2D.prototype.fillText;
      CanvasRenderingContext2D.prototype.fillText=function(text,x,y,...rest){if(this.canvas.width===1080&&this.canvas.height===1512){const m=this.measureText(text);drawn.push({text:String(text),x,y,width:m.width,top:y-m.actualBoundingBoxAscent,bottom:y+m.actualBoundingBoxDescent})}return fill.call(this,text,x,y,...rest)};
      let result;try{result=await renderer.render({model,resources,score})}finally{CanvasRenderingContext2D.prototype.fillText=fill;resources.dispose()}
      const bytes=new Uint8Array(await result.file.arrayBuffer());let raw='';for(const byte of bytes)raw+=String.fromCharCode(byte);
      observations.push({trace:result.trace,drawn,png:btoa(raw)});
     }
     return {modelRanks:model.top.map(r=>r.rank),ids:model.top.map(r=>r.record.entryId),observations};
    }""",{'filtered':filtered,'score':score})
    old,new=value['observations'];cards=new['trace']['cards'];assert value['modelRanks']==[1]*10
    assert [c['rank'] for c in cards]==list(range(1,11)) and [c['entryId'] for c in cards]==value['ids']
    assert [c['size'] for c in cards]==([296,296,296,240,240,240,212,212,212,212] if filtered else [c['size'] for c in old['trace']['cards']])
    texts=[t['text'] for t in new['drawn']]
    assert any(t.startswith('Top Albums') for t in texts)==(not filtered)
    heading=next(t for t in new['drawn'] if t['text']==('AOTY 2026' if filtered else 'Top Albums'))
    assert next(t['top'] for t in new['drawn'] if t['text']=='1')>heading['bottom']+10
    if not filtered:assert 'Yearly Listening Report' in texts and '2026' in texts and not any(t.startswith('AOTY') for t in texts)
    for c in cards:
     for rows in [c['titleRows'],c['artistRows']]:
      assert all(not r.startswith(tuple('ー、。，．・？！）」』】')) for r in rows),rows
      if len(rows)>1:assert len(rows[-1].strip('…'))>1,rows
    if filtered:assert old['trace']['cards'][9]['titleRows'][-1]=='ー' and cards[9]['titleRows']==['マリアード・ベイ','ビー']
    scoreBottom=max(c['scoreY']+c['starSize']+5 if c['scoreY'] is not None else c['artistEnd'] for c in cards)
    assert scoreBottom<=1398 and 1420-scoreBottom>=22,(filtered,score,scoreBottom,[{k:c[k] for k in ['group','y','size','titleRows','artistRows','scoreY']} for c in cards])
    brand=next(t for t in new['drawn'] if t['text']=='My Listening Archive');assert brand['top']>1420+14 and 1512-brand['bottom']>=35
    assert all(t['x']>=0 and t['x']+t['width']<=1081 for t in new['drawn'])
    name='aoty-final-'+('on' if filtered else 'off')+('' if score else '-no-score')+'.png';(OUT/name).write_bytes(base64.b64decode(new['png']))
    for observation in value['observations']:observation.pop('png')
    results.append({'filtered':filtered,'score':score,'comparison':value,'lastScoreBottom':scoreBottom,'footerRule':1420,'brand':brand})
  await b.close()
 (OUT/'aoty-final-results.json').write_text(json.dumps({'status':'passed','baseline':BASE,'cases':results,'realDeviceAcceptance':False},ensure_ascii=False,indent=2)+'\n');print('PASS AOTY final 4 combinations: ordinal ties, kinsoku reproduction, margins and requested cover dimensions')
asyncio.run(main())
