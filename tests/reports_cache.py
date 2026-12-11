"""Cache upgrade check: old unversioned report files cannot shadow this release.
Only local synthetic browser state, no PNG acceptance or real device claim.
"""
import json,threading,os
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from urllib.parse import urlsplit
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];requests=[]
class Handler(SimpleHTTPRequestHandler):
 def __init__(self,*args,**kw):super().__init__(*args,directory=str(ROOT),**kw)
 def log_message(self,*args):pass
 def do_GET(self):
  requests.append(self.path);u=urlsplit(self.path)
  if u.path=='/prime':body=b'<link rel="stylesheet" href="reports.css"><script src="reports-model.js"></script><script src="reports-renderer.js"></script><script src="reports.js"></script><link rel="stylesheet" href="reports.css?v=20261211-reports-04"><script src="reports-model.js?v=20261211-reports-01"></script><script src="reports-renderer.js?v=20261211-reports-04"></script><script src="reports.js?v=20261211-reports-04"></script>';kind='text/html'
  elif (not u.query or (u.path in ['/reports.js','/reports-renderer.js'] and u.query=='v=20261211-reports-04') or (u.path=='/reports-model.js' and u.query=='v=20261211-reports-01')) and u.path in ['/reports-model.js','/reports-renderer.js','/reports.js']:body=b'window.staleReportBundle=true;';kind='text/javascript'
  elif (not u.query or u.query=='v=20261211-reports-04') and u.path=='/reports.css':body=b'.report-entry{display:none}';kind='text/css'
  else:return super().do_GET()
  self.send_response(200);self.send_header('Content-Type',kind);self.send_header('Cache-Control','public,max-age=86400');self.end_headers();self.wfile.write(body)
server=ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);c=b.new_context();c.route('https://**/*',lambda r:r.abort());p=c.new_page();base=f'http://127.0.0.1:{server.server_port}'
 p.goto(base+'/prime');assert p.evaluate('staleReportBundle');p.goto(base+'/');p.evaluate('MLAReady')
 assert p.evaluate('typeof staleReportBundle')=='undefined'
 assert p.evaluate('[MLAReports.VERSION,MLAReportsModel.VERSION,MLAReportsRenderer.VERSION]')==[4,3,4]
 for name,version in [(n,'04' if n=='reports-model.js' else '05') for n in ['reports.js','reports.css','reports-model.js','reports-renderer.js']]:assert '/'+name+'?v=20261211-reports-'+version in requests
 p.locator('#archive-screen').click();assert p.locator('#weekly-report').is_visible();p.locator('#weekly-report').click();p.wait_for_function("!document.querySelector('.report-preview').hidden")
 assert p.evaluate("getComputedStyle(document.querySelector('#listening-report-actions .report-entry')).display")=='flex'
 p.locator('.report-close').click();p.evaluate('MLAReportsModel.VERSION=0');alerts=[];p.on('dialog',lambda d:(alerts.append(d.message),d.accept()));p.locator('#weekly-report').click();assert alerts and p.locator('.report-modal').count()==0
 p.locator('[data-section=collection]').click();assert p.locator('#library').is_visible()
 b.close()
server.shutdown();out={'status':'passed','primedOldUnversionedAssets':True,'primedPreviousVersionedAssets':True,'versionedBundleLoaded':True,'incompatibleModelFailsLocally':True,'missingAssetsAlsoCoveredIn':'reports_browser.py','realIPhoneCacheAcceptance':False};Path(os.environ.get('MLA_REPORT_CACHE_RESULT',str(ROOT/'docs/reports-evidence/cache-results.json'))).write_text(json.dumps(out,indent=2));print(json.dumps(out))
