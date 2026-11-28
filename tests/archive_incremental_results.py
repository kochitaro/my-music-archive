"""Validate measured samples and generate review tables from their actual values."""
import csv,json,statistics,hashlib,subprocess
from collections import Counter,defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'docs/archive-incremental-display'

def main():
 data=json.loads((OUT/'performance-raw.json').read_text());rows=data['rows'];boots=data['startups'];fields=['n','photos','area','mode','version','op'];counts=Counter(tuple(r[k] for k in fields) for r in rows)
 assert len(rows)==2880 and len(boots)==360 and len(counts)==960 and all(n==3 for n in counts.values());assert not data['pageErrors'];assert data['meta']['currentSourceSHA256']==hashlib.sha256((ROOT/'index.html').read_bytes()).hexdigest()
 for r in rows:
  expected=(r['n'] if r['version']=='main' else 50)
  if r['op']=='filter':expected=min(expected,(r['n']+5)//7)
  elif r['op']=='more100':expected=min(r['n'],150)
  assert r['cards']==expected,(r['n'],r['version'],r['op'],r['cards'],expected)
 def group(n,ph,area,mode,version,op):return [r for r in rows if (r['n'],r['photos'],r['area'],r['mode'],r['version'],r['op'])==(n,ph,area,mode,version,op)]
 def median(rs,key):return statistics.median(r[key] for r in rs)
 head='|測定領域N|写真|領域|開始mode|main JS ms|実装 JS ms|main DOM|実装 DOM|追加≤100 JS ms|\n|---:|---|---|---|---:|---:|---:|---:|---:|\n';lines=[]
 for n in [100,200,500,1000,3000]:
  for ph in [False,True]:
   for area in ['listening','collection','live']:
    for mode in ['grid','list']:
     old=group(n,ph,area,mode,'main','initial');new=group(n,ph,area,mode,'incremental','initial');more=group(n,ph,area,mode,'incremental','more100')
     lines.append((n,f'|{n}|{"あり" if ph else "なし"}|{area}|{mode}|{median(old,"sync"):.1f}|{median(new,"sync"):.1f}|{int(median(old,"dom"))}|{int(median(new,"dom"))}|{median(more,"sync"):.1f}|'))
 intro='# 性能比較\n\n各条件3回の中央値。Nは測定対象領域の件数で他2領域は各1件（合計N+2件）。写真ありは20%に参照ごとに異なる900×600 JPEG。main/実装は同じデータ、ローカルフォント、同じローカルcover JPEG。初期上限での再描画JSを比較し、実際の起動・指定一覧までの時間は別CSV。全記録読み込み・保存検証は従来どおり。\n\ninitialは初期上限でのwarm再描画。more100は最大100件（N=100では残り50件）。mainのfullRedrawは比較用の全件再描画で、mainに追加ボタンがあるという意味ではない。viewはmodeを切り替え、その後のeditRedraw/sectionの実際のlayoutはCSVのactualModeに記録。メモリ編集の再描画は保存時間を含まない。\n\n'
 (OUT/'performance.md').write_text(intro+head+'\n'.join(x[1] for x in lines)+'\n\n全操作・layout・2rAF・heap: [performance-medians.csv](performance-medians.csv)。起動: [startup-medians.csv](startup-medians.csv)。環境・全試行: [performance-raw.json](performance-raw.json)。2rAFはpaint/decode完了・INPではない。異なる写真/件数条件だった調査値との直接倍率比較はしない。\n')
 groups=defaultdict(list)
 for b in boots:groups[tuple(b[k] for k in fields[:-1])].append(b['ms'])
 with (OUT/'startup-medians.csv').open('w') as f:
  w=csv.DictWriter(f,fieldnames=fields[:-1]+['runs','startupToTargetMs']);w.writeheader()
  for k,v in groups.items():assert len(v)==3;w.writerow(dict(zip(fields[:-1],k),runs=3,startupToTargetMs=statistics.median(v)))
 report=OUT/'report.md';text=report.read_text();replacement='全2,880操作試行・起動360試行、960条件が各3回、ページエラー0。全試行で対象の表示件数も一致。以下は最大3,000件の比較。全5件数と全操作は[性能比較表](performance.md)とCSVを参照。\n\n'+head+'\n'.join(row for n,row in lines if n==3000)
 text=text.replace('測定集計表は完了時に追記する。',replacement);report.write_text(text)
 proof={'operationSamples':len(rows),'startupSamples':len(boots),'conditions':len(counts),'repeatsPerCondition':3,'pageErrors':data['pageErrors'],'allVisibleCardCountsMatch':True,'currentSourceSHA256':data['meta']['currentSourceSHA256'],'browser':data['meta']['browser']};(OUT/'performance-validation.json').write_text(json.dumps(proof,indent=2));print(proof)
if __name__=='__main__':main()
