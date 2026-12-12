"""Verify the return adapter does not modify existing CRUD/storage/legal/analytics code."""
import hashlib,json,re,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];BASE='dc18f9fc9e078e48b9b6236ca49297f77b342983';OUT=ROOT/'docs/reports-detail-final'
def old(name):return subprocess.check_output(['git','show',BASE+':'+name],cwd=ROOT)
protected=['reports-model.js','insights.js','insights.css','archive-store.js','photo-store.js','photo-lifecycle.js','recovery-export.js','analytics.js','search.js','archive-toolbar.js','mobile-navigation.js','terms.html','privacy.html','legal.js','legal.css','brand.css','B-4.svg','josefin-sans.woff2','scripts/build-static.cjs']
checks={}
for name in protected:
 data=(ROOT/name).read_bytes();assert data==old(name),name;checks[name]=hashlib.sha256(data).hexdigest()
s=(ROOT/'index.html').read_text();s=s.replace('reports.css?v=20261212-reports-09','reports.css?v=20261211-reports-07').replace('reports-renderer.js?v=20261212-reports-09','reports-renderer.js?v=20261211-reports-08').replace('reports.js?v=20261212-reports-09','reports.js?v=20261211-reports-08').replace('archivePositionEpoch=0,reportDetailSession=null','archivePositionEpoch=0').replace('MLAReports?.VERSION!==8','MLAReports?.VERSION!==7').replace(',openRecord:openReportRecord','').replace('function focusArchiveEntry(id){if(reportDetailSession)return;','function focusArchiveEntry(id){').replace('function openView(id,artwork=null){','function openView(id){').replace('hero.append(artwork||art(r))','hero.append(art(r))')
start=s.index('// A scoped return route for report callers;');end=s.index('function prepareRating',start);s=s[:start]+s[end:];assert s.encode()==old('index.html'),'Existing app code outside adapter/version/optional artwork must remain byte identical'
r=(ROOT/'reports-renderer.js').read_text();assert r.split('let brandPromise;')[0].encode()==old('reports-renderer.js').split(b'let brandPromise;')[0],'Queue/cache/communication unchanged'
css=(ROOT/'reports.css').read_text();assert css.replace('\n.report-album[role=button]{cursor:pointer}.report-album[role=button]:focus-visible{outline:2px solid #97c4ce;outline-offset:3px}\n','').encode()==old('reports.css'),'Other report styling unchanged'
result={'status':'passed','baseline':BASE,'protectedSHA256':checks,'existingCRUDStorageAndOtherAppCodeByteIdenticalAfterRemovingScopedAdapter':True,'resourcePoolByteIdentical':True,'reportCSSOnlyClickableFocusStyles':True};(OUT/'protected-results.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS protected files:',len(checks),'; scoped adapter; unchanged CRUD/storage, pool and old CSS')
