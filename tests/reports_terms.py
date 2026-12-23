"""Focused bilingual terms revision; synthetic isolated browser, no real requests."""
import hashlib,json,mimetypes,subprocess
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect

ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'docs/reports-rework';OUT.mkdir(parents=True,exist_ok=True)
BASE='8d508111533e099841d52ef84120cb18a7e4ffb5'
JA='利用者は、本サービスで生成したレポート画像をSNS等で公開する際には、第三者の著作権その他の権利を尊重し、適用される法令を遵守するものとします。'
EN='When publishing report images generated using the Service on social media or elsewhere, users must respect third parties’ copyrights and other rights and comply with applicable laws.'
def original(name):return subprocess.check_output(['git','show',BASE+':'+name],cwd=ROOT)
text=(ROOT/'terms.html').read_text()
reverted=text.replace(JA,'利用者が本サービスで生成・保存した画像等をSNSその他の外部サービスへ公開する場合は、第三者の著作権その他の権利を尊重し、利用者自身の判断と責任で行うものとします。').replace(EN,'When publishing images or other material generated or saved using the Service on social media or other external services, users must respect third parties’ copyrights and other rights and do so at their own discretion and responsibility.').replace('外部サービスから提供されるデータや画像（レポートに含まれるアルバムジャケット等）に関する権利は、それぞれの権利者に帰属します。','外部サービスから提供されるデータや画像に関する権利は、それぞれの権利者に帰属します。').replace('Rights in data and images provided by external services, including album artwork contained in reports, belong to their respective rights holders.','Rights in data and images provided by external services belong to their respective rights holders.')
assert reverted.encode()==original('terms.html'),'Unexpected unrelated terms change'
unchanged={}
for name in ['privacy.html','legal.js','legal.css','analytics.js']:
 data=(ROOT/name).read_bytes();assert data==original(name),name
 unchanged[name]=hashlib.sha256(data).hexdigest()
results=[];errors=[];external=[]
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 for width in [390,1280]:
  c=b.new_context(viewport={'width':width,'height':844},service_workers='block')
  def route(r):
   u=urlsplit(r.request.url)
   if u.netloc!='terms-review.invalid':external.append(r.request.url);r.abort();return
   f=ROOT/u.path.lstrip('/')
   if not f.is_file():r.fulfill(status=404,body='missing');return
   r.fulfill(body=f.read_bytes(),content_type=mimetypes.guess_type(str(f))[0] or 'application/octet-stream')
  c.route('**/*',route)
  c.add_init_script("""(()=>{window.storageCalls=[];for(const key of ['localStorage','sessionStorage','indexedDB'])Object.defineProperty(window,key,{get(){storageCalls.push(key);throw Error('Storage forbidden in terms review')}})})()""")
  p=c.new_page();p.on('pageerror',lambda e:errors.append(str(e)))
  for lang,clause in [('ja',JA),('en',EN)]:
   p.goto('https://terms-review.invalid/terms.html?lang='+lang+'#'+lang)
   expect(p.locator('#'+lang)).to_be_visible()
   assert p.locator('article:visible').count()==1
   assert p.locator('#'+lang+' > section').count()==13
   expect(p.locator(f'section[aria-labelledby="{lang}-4"] li').nth(5)).to_have_text(clause)
   assert p.locator(f'section[aria-labelledby="{lang}-4"] li').count()==6
   header=p.locator('#'+lang+' header').inner_text()
   assert ('未確定' in header and '2026年12月1日' in header) if lang=='ja' else ('Pending' in header and 'Originally effective: December 1, 2026' in header)
   assert p.locator(f'#{lang} a[href="mailto:mylisteningarchive@gmail.com"]').count()==1
   assert p.evaluate('storageCalls')==[]
   assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
   other='en' if lang=='ja' else 'ja'
   p.locator(f'[data-language={other}]').click();expect(p.locator('#'+other)).to_be_visible()
   p.go_back();expect(p.locator('#'+lang)).to_be_visible()
   results.append({'width':width,'language':lang,'article4Items':6,'pendingDates':True,'switchAndBack':True,'noOverflow':True,'storageCalls':[]})
  c.close()
 b.close()
assert not errors and not external,(errors,external)
report={'status':'passed','termsChangesOnlyArticles4_6And5_4':True,'cases':results,'unchangedFromPreviousPR':unchanged,'externalRequests':external,'pageErrors':errors,'releaseDateFinalization':'Before Production publication, set revised/effective dates in both languages to the approved actual publication schedule; rebuild and re-hash. Do not treat Preview date as effective date.'}
(OUT/'terms-review-results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps(report,ensure_ascii=False,indent=2))
