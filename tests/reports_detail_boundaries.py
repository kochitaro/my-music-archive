"""Protected report/CRUD/communication boundaries during the scoped Insights integration."""
import hashlib,json,subprocess,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];BASE='881c053957c9e5c05b17c2a79ab3a8b5c3fed848';OUT=Path(os.environ.get('MLA_REPORT_EVIDENCE_DIR',str(ROOT/'docs/insights-detail')));OUT.mkdir(parents=True,exist_ok=True)
def old(name):return subprocess.check_output(['git','show',BASE+':'+name],cwd=ROOT)
protected=['reports.js','reports-renderer.js','reports-model.js','reports.css','archive-store.js','photo-store.js','photo-lifecycle.js','recovery-export.js','analytics.js','search.js','archive-toolbar.js','mobile-navigation.js','terms.html','privacy.html','legal.js','legal.css','brand.css','B-4.svg','josefin-sans.woff2','scripts/build-static.cjs']
checks={}
for name in protected:
 data=(ROOT/name).read_bytes();assert data==old(name),name;checks[name]=hashlib.sha256(data).hexdigest()
s=(ROOT/'index.html').read_text();base=old('index.html').decode();a=s.index('function renderInsights(){');b=s.index('// Reports read the Listening snapshot',a);x=base.index('function renderInsights(){');y=base.index('// Reports read the Listening snapshot',x)
s=s[:a]+base[x:y]+s[b:];s=s.replace(',insightsDetailSession=null','').replace('insights.js?v=20261212-insights-05','insights.js?v=20261127-insights-04').replace('insights.css?v=20261212-insights-05','insights.css?v=20261127-insights-04');assert s==base,'Existing app outside scoped Insights integration/assets changed'
assert (ROOT/'insights.js').read_bytes().split(b'const states=')[0]==old('insights.js').split(b'const states=')[0],'Existing statistics/ranking changed'
result={'status':'passed','baseline':BASE,'protectedSHA256':checks,'existingCRUDAndReportAdapterUnchanged':True,'reportRuntimeAndPoolUnchanged':True,'existingStatisticsAndRankingUnchanged':True};(OUT/'protected-results.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS protected files:',len(checks),'; unchanged CRUD/report adapter, pool, pure stats/ranking')
