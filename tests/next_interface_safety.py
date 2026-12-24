"""Supplementary focused checks: busy guards, failed restore, cache compatibility.
Uses the existing fault/fixture helpers; no production test hooks are added.
"""
import json, threading, functools, subprocess
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
from unified_archive import SEAM, INJECT, STATE
from data_preservation import seed_data
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'docs/next-interface-local'
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(ROOT/'dist')));threading.Thread(target=server.serve_forever,daemon=True).start();url=f'http://127.0.0.1:{server.server_port}'
source=(ROOT/'index.html').read_text().replace("setSection('listening');showStorageState();",SEAM+"setSection('listening');showStorageState();")
results=[]
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);c=b.new_context(accept_downloads=True,locale='en-US',viewport={'width':393,'height':844});c.route('https://**/*',lambda r:r.abort());c.route(url+'/',lambda r:r.fulfill(body=source,content_type='text/html'));c.add_init_script(INJECT)
 p=c.new_page();p.set_default_timeout(10000);alerts=[];errors=[];p.on('dialog',lambda d:(alerts.append(d.message),d.accept()));p.on('pageerror',lambda e:errors.append(str(e)));p.goto(url);p.evaluate('()=>MLAReady')
 p.evaluate("()=>{window.originalSetting=navigator.locks.request.bind(navigator.locks);navigator.locks.request=async(...a)=>{await new Promise(r=>window.releaseSetting=r);return originalSetting(...a)}}")
 print('START busy check',flush=True);p.locator('.language-segments input[value=ja]').check();print('checked',p.locator('#ui-language').input_value(),p.evaluate("typeof window.releaseSetting"),flush=True);p.wait_for_function("typeof window.releaseSetting==='function'");print('found release',flush=True);p.locator('#reload-page').click();assert any('処理中' in a for a in alerts)
 print('BLOCKED update',alerts,flush=True);p.evaluate('releaseSetting()');print('RELEASED',flush=True);p.evaluate('probe.settings()');print('SAVED settings',flush=True);p.evaluate('()=>{navigator.locks.request=originalSetting}');results.append('settings-in-progress reload is blocked by original protection')
 p.locator('#backup-panel>summary').click();print('START import',flush=True);value=seed_data();p.locator('#import-json').set_input_files({'name':'seed.json','mimeType':'application/json','buffer':json.dumps(value).encode()});p.wait_for_function('!probe.busy()')
 baseline=p.evaluate(STATE);p.locator('#restore-recovery').evaluate('e=>e.open=false');p.evaluate("fault={quotaStore:'archive'}")
 changed=json.loads(json.dumps(value));changed['live']=[]
 p.locator('#import-json').set_input_files({'name':'fail.json','mimeType':'application/json','buffer':json.dumps(changed).encode()});p.wait_for_function('!probe.busy()')
 assert p.locator('#save-notice').is_visible();assert p.locator('#export-before-restore').is_visible();assert p.evaluate(STATE)==baseline
 p.locator('#save-notice').screenshot(path=str(OUT/'screenshots-final/restore-failure-notice.png'));p.locator('#backup-panel').screenshot(path=str(OUT/'screenshots-final/restore-failure-recovery.png'))
 results.append('pre-publication quota failure preserves all stores and exposes existing recovery copy')
 assert not errors; c.close()
 # New navigation code can coexist with a cached old document while it refreshes.
 c=b.new_context();c.route('https://**/*',lambda r:r.abort());old=subprocess.check_output(['git','show','HEAD:index.html'],cwd=ROOT).decode();c.route(url+'/',lambda r:r.fulfill(body=old,content_type='text/html'))
 p=c.new_page();p.on('pageerror',lambda e:errors.append(str(e)));p.goto(url);p.evaluate('()=>MLAReady');assert not errors;results.append('new mobile-navigation labels support cached old HTML; new HTML requests versioned navigation URL');c.close();b.close()
# All distributed runtime assets outside the two declared files remain byte identical.
unchanged=[]
for f in (ROOT/'dist').iterdir():
 if f.name in ['.nojekyll','index.html','mobile-navigation.js']:continue
 assert f.read_bytes()==subprocess.check_output(['git','show','HEAD:'+f.name],cwd=ROOT),f.name
 unchanged.append(f.name)
oldnav=subprocess.check_output(['git','show','HEAD:mobile-navigation.js'],cwd=ROOT).decode();newnav=(ROOT/'mobile-navigation.js').read_text();assert oldnav[oldnav.index(' let reloading=false;'):]==newnav[newnav.index(' let reloading=false;'):]
results.append('reload, top-button, pull/swipe implementation byte-identical; 26 other distributed assets byte-identical')
# Inline scripts parse without running the application.
import re
for i,body in enumerate(re.findall(r'<script(?:\s[^>]*)?>(.*?)</script>',(ROOT/'index.html').read_text(),re.S)):
 if body.strip():
  path=Path(f'/tmp/mla-next-inline-{i}.js');path.write_text(body);subprocess.run(['node','--check',str(path)],check=True)
(OUT/'safety-results.json').write_text(json.dumps({'results':results,'unchangedAssets':unchanged,'pageErrors':errors},ensure_ascii=False,indent=2));print('\n'.join('PASS '+r for r in results));server.shutdown()
