"""Browser UI regression and before/after mock traffic comparison. No external traffic."""
import json, subprocess, threading, functools
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs/final-polish-06'
BASE='c90afd09892cb8ba487233e7d1e7f158d873bb47'
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(ROOT)))
threading.Thread(target=server.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{server.server_port}'
results=[]
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    for phase in ['before','after']:
      html=subprocess.check_output(['git','show',BASE+':index.html'],cwd=ROOT).decode() if phase=='before' else (ROOT/'index.html').read_text()
      # Test-only exports in the served copy; repository HTML is unchanged.
      html=html.replace("setSection('listening');showStorageState();","Object.assign(window,{addAlbum,clearSearch,fetchSearch,searchNotice});setSection('listening');showStorageState();")
      for area in ['listening','collection']:
       for lang in ['ja','en']:
        for mode in ['artist','title']:
          c=browser.new_context(viewport={'width':393,'height':852})
          c.route('https://**/*',lambda r:r.abort())
          c.route(base+'/',lambda r:r.fulfill(body=html,content_type='text/html'))
          calls=[]
          rows=[{'id':str(i),'title':'Twin','primary-type':'Album','artist-credit':[{'name':'Twin'}]} for i in range(105)]
          def api(r):
            u=urlparse(r.request.url); q=parse_qs(u.query); calls.append(r.request.url)
            if '/artist/' in u.path: data={'artists':[{'id':'a','name':'Twin','aliases':[]},{'id':'b','name':'Twin','aliases':[]}]}
            else:
              off=int(q.get('offset',['0'])[0]); data={'count':105,'release-group-count':105,'release-groups':rows[off:off+100]}
            r.fulfill(json=data)
          c.route('https://musicbrainz.org/**',api)
          p=c.new_page(); errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
          p.goto(base); p.evaluate('()=>MLAReady')
          p.locator('#ui-language').select_option(lang);p.locator(f'[data-section={area}]').click()
          p.locator(f'[data-search-mode={mode}]').click();p.locator('#query').fill('Twin')
          # Force the first request into normal scheduling wait, retaining production timing.
          p.evaluate('()=>localStorage.setItem("mla:musicbrainz:traffic:v1",JSON.stringify({version:1,lastStartAt:Date.now(),cooldownUntil:0}))')
          p.locator('#search-btn').click()
          searching='検索中…' if lang=='ja' else 'Searching…'
          if phase=='after':
            expect(p.locator('#status')).to_have_text(searching)
            p.wait_for_timeout(250);expect(p.locator('#status')).to_have_text(searching)
            other='en' if lang=='ja' else 'ja';p.locator('#ui-language').select_option(other)
            expect(p.locator('#status')).to_have_text('Searching…' if other=='en' else '検索中…')
            p.locator('#ui-language').select_option(lang)
          if mode=='artist':
            expect(p.locator('#artist-candidates button')).to_have_count(2)
            p.locator('#artist-candidates button').first.click()
            if phase=='after':expect(p.locator('#status')).to_have_text(searching)
          expect(p.locator('#results .result')).to_have_count(30,timeout=15000)
          for n in [60,90,105]:
            p.locator('#more-results').click();expect(p.locator('#results .result')).to_have_count(n,timeout=15000)
          items=p.locator('#results .title').all_text_contents()
          # Test exact UI callbacks with a deferred metadata/error mock; transport tested separately.
          if phase=='after':
            p.evaluate('''()=>{MMASearch.ensureCredit=(r,ctx)=>{window.metaCtx=ctx;return new Promise(resolve=>window.finishMeta=()=>resolve({...r,'artist-credit':[{name:'Twin'}]}))};addAlbum({id:'metadata',title:'Synthetic'})}''')
            checking='アーティスト情報を確認中…' if lang=='ja' else 'Checking artist metadata…'
            expect(p.locator('#status')).to_have_text(checking)
            p.evaluate('()=>metaCtx.onWait()');expect(p.locator('#status')).to_have_text(checking)
            p.locator('#ui-language').select_option('en' if lang=='ja' else 'ja')
            expect(p.locator('#status')).to_have_text('Checking artist metadata…' if lang=='ja' else 'アーティスト情報を確認中…')
            p.locator('#ui-language').select_option(lang)
            p.evaluate('()=>clearSearch()');p.evaluate('()=>finishMeta()');expect(p.locator('#status')).to_have_text('')
            for code in ['unsupported','storage','clock','cooldown','waiting','background','cancelled',None]:
              p.evaluate('''code=>{MMASearch.start=async(q,ctx)=>{ctx.onWait();throw Object.assign(new Error('mock'),{searchCode:code})};searchQuery='error';fetchSearch()}''',code)
              expected=p.evaluate('code=>searchNotice(code)',code);expect(p.locator('#status')).to_have_text(expected)
              baseline=subprocess.check_output(['git','show',BASE+':index.html'],cwd=ROOT).decode()
              if code: assert expected in baseline
            p.evaluate("()=>{MMASearch.start=async()=>({mode:'title',items:[],offset:0,exhausted:true});fetchSearch()}")
            expect(p.locator('#results .result')).to_have_count(0)
            expect(p.locator('#status')).to_have_text('作品が見つかりませんでした。' if lang=='ja' else ('No artists found. Try another spelling.' if mode=='artist' else 'No albums found. Try another spelling.'))
            p.evaluate("()=>{MMASearch.start=(q,ctx)=>{window.pendingCtx=ctx;return new Promise(r=>window.finishSearch=()=>r({mode:'title',items:[],exhausted:true}))};fetchSearch()}")
            p.locator('#clear-search').click();p.evaluate('()=>{pendingCtx.onWait();finishSearch()}');expect(p.locator('#status')).to_have_text('')
          assert not errors,errors
          results.append(dict(phase=phase,area=area,lang=lang,mode=mode,requests=calls,items=items))
          print('PASS',phase,area,lang,mode,len(calls),flush=True)
          c.close()
    for before,after in zip(results[:8],results[8:]):
      assert before['requests']==after['requests']
      assert before['items']==after['items']
    browser.close()
server.shutdown()
OUT.joinpath('ui-traffic-comparison.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
print('PASS all 8 before/after request sequences and result sets identical; UI notices, languages, errors, cancellation verified')
