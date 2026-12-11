"""Bounded thumbnails and cache eviction; synthetic local images, intercepted HTTP."""
import json,mimetypes
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'docs/reports-final-addition'
errors=[];unexpected=[]
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);c=b.new_context(viewport={'width':393,'height':852},service_workers='block');p=c.new_page();p.on('pageerror',lambda e:errors.append(str(e)))
 def route(r):
  u=urlsplit(r.request.url)
  if u.netloc!='cover-test.invalid':unexpected.append(r.request.url);r.abort();return
  if u.path=='/seed':r.fulfill(body='<html></html>',content_type='text/html');return
  f=ROOT/(u.path.lstrip('/') or 'index.html');r.fulfill(body=f.read_bytes(),content_type=mimetypes.guess_type(str(f))[0] or 'application/octet-stream')
 c.route('**/*',route);p.goto('https://cover-test.invalid/seed');p.evaluate("""()=>{const canvas=document.createElement('canvas');canvas.width=canvas.height=8;const x=canvas.getContext('2d');const rows=Array.from({length:120},(_,i)=>{x.fillStyle=`hsl(${i*3} 60% 50%)`;x.fillRect(0,0,8,8);return {entryId:'scroll-'+i,title:'Synthetic '+i,artist:'Artist',rating:String(10-i%11),date:'2026-12-01',photo:canvas.toDataURL()}});localStorage.setItem('my-music-archive-pilot-v03',JSON.stringify({version:3,listening:rows,collection:[],live:[]}))}""")
 p.goto('https://cover-test.invalid/');p.evaluate('MLAReady');p.locator('#archive-screen').click();p.locator('#monthly-report').click();p.wait_for_function("!document.querySelector('.report-reading').hidden")
 counts=[]
 for y in [0,1500,7000,14000,0]:
  p.locator('.report-dialog').evaluate('(e,y)=>e.scrollTop=y',y);p.wait_for_timeout(150);counts.append(p.locator('.report-reading canvas').count());assert counts[-1]<25
 expect(p.locator('.report-cover canvas').first).to_be_visible();assert p.locator('.report-cover canvas').first.evaluate('(e)=>e.width===168')
 p.locator('.report-close').click();assert not p.locator('.report-reading canvas').count();b.close()
assert not errors and not unexpected,(errors,unexpected)
report={'status':'passed','records':120,'uniqueSavedCovers':120,'canvasCountsAtScrolls':counts,'firstCoverReturnsAfterCacheEviction':True,'disposedOnClose':True,'pageErrors':errors,'unexpectedRequests':unexpected};(OUT/'cover-scroll.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
