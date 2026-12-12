# PR #71：AOTY最終調整・Yearly詳細画面連携

2026-12-12。基準 `dc18f9fc9e078e48b9b6236ca49297f77b342983`。実装・検証は合成データのみ。既存PRとGit連携Previewを更新する範囲で、merge・Production・LAB・Cloudflare/Access設定変更・Token発行は行わない。

## 実装結果

**コード確認済み**：AOTY描画の番号だけを掲載index+1へ変更。modelの競技順位・同点安定順・採点値・Insightsは不変。score非表示・少数作品でも1〜掲載件数の連番。traceは元順位を`rankingRank`にも保持し、変換範囲を検証する。

**コード確認済み**：Yearlyの作品行全体だけに詳細起動を追加。Weekly/Monthly/Insightsには適用していない。pointerの移動10px以上／cancelはクリック起動を抑止し、縦スクロールをpreventDefaultしない。キーボードEnter/Spaceとフォーカス表示・日英のアクセシブル名も用意した。

## AOTYの余白・文字組み

1080×1512、タイトル76px、背景・星・ブランドのサイズと比率は維持。10作品時のジャケット寸法も変更なし。

| 掲載位置 | 絞り込みOFF | ON |
|---|---:|---:|
| 1 | 280 | 312 |
| 2〜3 | 256 | 288 |
| 4〜6 | 216 | 240 |
| 7〜10 | 192 | 212 |

タイトルbaseline96→100、OFFの数値欄上の線118→130、数値baseline164→180、Top Albums baseline208→232。ONの見出し128→154。最上段の基準yはOFF254→292／ON174→212。ヘッダーの作品開始を38px下げ、タイトル・見出し・番号の間に余白を確保した。

タイトル26/24/23px、artist23/22/21pxは維持。AOTYだけタイトル行送りをsize+6→size+2、artistをsize+6→size+3へ。タイトル最終baselineからartistはartistSize+4→artistSize+2。各段の最も低いartistに合わせて星・数値を整列し、段間の過剰な高さを詰めてヘッダーとフッターへ振り向けた。全段の横線は維持し、次段番号・文字との非重複を検証。

フッター線1440→1420、ワードマークbaseline1482→1468、B-4のy1450→1436。サイズ・左右配置・中央揃えは不変。今回の長文テストでは最下段スコア等の下端は1398以下、線まで22px以上、ブランド文字の下端から画像下端まで35px以上を実描画境界で確認した。固定空欄や装飾を増やしていない。

`aotyLines()`をAOTYに限定して追加。grapheme単位の幅計測を維持し、長音符・句読点・小書き仮名・閉じ括弧を行頭へ、開き括弧を行末へ残さないよう前行の文字を送り直す。末尾1文字だけの行も抑止し、英語の単語境界と混在表記も考慮。最大行数と省略幅を守り、登録文字列は変更しない。共通の従来`lines()`を残すことでWeekly/Monthlyに禁則の仕様変更を広げていない。

**旧描画と比較した模擬確認**：212px幅・23pxの「マリアード・ベイビー」は旧版で`マリアード・ベイビ`／`ー`、新版で`マリアード・ベイ`／`ビー`。全員同点4.3の10作品で、旧model順位は全件1、新PNGの番号だけ1〜10。文字サイズの縮小なし。

## 既存詳細画面の再利用と安全な復帰

`index.html`の小さな`openReportRecord(entryId, {createArtwork})`が既存`openView`→`openEdit`→既存save/deleteを呼ぶ。識別には内部の鑑賞記録`entryId`と既存`operationRecord('listening',id)`を使用し、タイトル・artist・MusicBrainz IDで照合しない。同じアルバム・同じスコアでも、異なる鑑賞記録を別々に開く。保存・削除・排他制御・失敗時の下書き保護は書き換えない。

詳細／編集／既存削除確認のclassだけを監視する一時的なreturn sessionを設ける。Yearly DOMとPNG/File、年・設定・表示件数を保持し、詳細の間はレポートを非表示・inertにする。背景mainのinertとbody固定は継続。詳細のEscape/Tabを当該session内で扱い、削除確認キャンセルは編集へ戻す。全画面が閉じ、既存保存処理が終わってからYearlyを再開する。observer・rAF・keydown・画像leaseは毎回解放し、通常Archiveのfocus/起動経路はそのまま使う。

スクロールは旧scrollTopと画面内の`entryId`／見出しからの相対位置を保持する。編集された行が上位へ移動する場合は、残った近傍行を優先して復元する。対象行が消えれば生存するanchorか安全なscrollTopへクランプする。追加済み60件などの上限は保持し、年／絞り込みの既存リセット条件だけを維持する。

### 変更検知とPNG再生成条件

開閉前後の`archiveDataRevision`を比較。閲覧だけ・保存せず閉じる場合は再集計もPNG再生成もしない。保存等でrevisionが変わった場合だけ、現在DBから同じ期間・設定で共通modelを作る。

- PNG上位10件の記録ID／順序／タイトル／artist／画像source、表示中スコア、見出しが変われば再生成する。
- 絞り込みOFFでPNGのAlbums/Artistsが変わった場合も再生成。ONでPNGに載せない件数だけが変わった場合は閲覧更新に留める。
- PNGに影響しない一覧側の順位・作品情報・件数変更は表示済み件数だけ再描画する。
- メモ等、PNGにも一覧にも出ない変更はどちらも再描画しない。

再生成は既存invalidate→旧File/URL破棄→スピナー→共有無効→最新File/preview確定の経路を使う。詳細表示中も共有handlerで拒否する。再生成不要時は同じFile/URLのまま共有を再開する。

### 画像・性能

詳細に渡すartworkだけを任意引数とし、それ以外の既存詳細UIはbyte一致。reportの168pxサムネイルを再利用し、未取得の場合は同じURLプールのleaseを使う。詳細のleaseを確保してから一覧を一時停止するため、対象画像を共有している取得を誤ってabortしない。一覧のObserverを切り、不要な一覧leaseを解放しても、詳細の所有権を維持する。取得前に詳細を閉じた場合のdisposeではキャンセル結果を失敗サムネイルとして記憶しない。

画像取得プール自体は基準とbyte一致。最大2、先読み最大1・160px、可視優先、URL共有、LRU原画像10件／推定16MiB・thumb24件／約2.58MiBを維持。Yearlyの30+30も維持し、往復のため全作品を描画／取得しない。原画像を保持している他のconsumerをcache evictionで無効化しない。

## 限定検証

**すべてCloud Chromiumの合成・HTTPモック検証。iPhone Safari/WebKit・ホーム画面版・Androidの実機合格ではない。**

| テスト | 結果・範囲 |
|---|---|
| `reports_detail_link.py` | 日英393/1280px、同一作品の別ID、未採点・0.0・score OFF・追加行、閲覧／編集cancel、メモのみ保存、scoreでtop10入り、作品名／artist／画像編集、年／鑑賞日で除外、削除cancel/確定、最後の1件除外→0件、古いPNG共有防止、復帰、Archive既存経路、W/M非適用、warm反復・cold共有・1200件 |
| `reports_aoty_final.py` | 旧rendererと比較する4組合せ（filter×score）、同点連番・元順不変、禁則再現、実描画境界と余白、同寸法 |
| `reports_yearly.py --acceptance-only` | 4グループ、0〜11作品／長文・失敗・30件追加・設定保持・年境界・共有／キャンセル |
| `reports_browser.py` | 関連15グループ、Weekly/Monthlyの対応PNGが基準と全画素一致、Insights DOM、共有6経路・analytics正対照 |
| `reports_lifecycle.py` | 7グループ、月／年の生成中変更・終了・Observerなし、共有File一致・queue/cache解放 |
| `reports_cache.py` | 旧CSS07・JS08とunversioned cacheを残し新09で起動、API不整合で局所停止 |
| `reports.test.cjs` | 関連集計13テスト合格。今回modelは無変更 |
| `reports_detail_boundaries.py` | 保護19ファイルとプールbyte一致。追加adapter等を除く既存indexコード（save/delete/backup/CSV含む）全byte一致。CSSは操作行cursor/focusの2規則のみ |
| `static_build.py` | 配布境界6テスト合格 |

75件・日英のscore編集で60件表示を維持。スクロール復帰はja5084→5197、en5298→5411（113pxの変化、移動した作品ではなく近傍をanchorに復元）。warmの閲覧／cancel往復はPNG再生成0、追加CAA要求0、session observer残留0。cold画像1.6秒応答では一覧→詳細→復帰を通じて要求1回、PNG再生成0、同時1で約1729ms。固定clockを利用しているがスケジューラは実経過で計測する。

1200件・表示済み60件で10回のキーボード開閉：往復97〜161ms（Playwright操作・待機約40msを含む単回群）、PNG再生成0、外部要求0、observer残留0。8px合成画像5種の反復fixtureであり、実ジャケット1200種のメモリ見積もりではない。別の250px mock画像試験も併記する。

| 合成レコード／応答 | 初回PNG生成 | 開いて準備完了 | 初回画像要求 | 追加30件script | 観測ピーク通信 |
|---|---:|---:|---:|---:|---:|
| 300／25ms | 461ms | 576ms | 10 | 7ms | 2 |
| 1200／25ms | 402ms | 492ms | 10 | 9ms | 2 |
| 1200／250ms | 2681ms | 2831ms | 10 | 3ms | 2 |

上記は初回全30件描画＋PNG上位10件。追加表示はPNG再生成なし。原画像cache最大10／2,500,000 bytes、thumb最大24／2,709,504 bytes、終了後active/pending/cacheは0。JS heap snapshotは約2.8〜8.1MBで、peak/process/canvas/GPUメモリではない。

性能テストの初回は複合上限制約assertで停止し、当該時点の値を記録していなかった。値を失敗ログへ含めるよう検証コードだけを改善して再実行した結果、3条件とも上限2・cache制限内で合格した。初回停止の原因は特定できていない。画像プールに修正や制限緩和を加えていない。安定性・端末負荷の断定はせず、この揺れと実機確認を残す。

AOTY10作品だけの基準／新版比較（25ms mock、font事前ロード、単回）：OFF493.2→399.7ms、ON374.9→368.3ms、同pool再利用19〜28ms。1600px保存画像反復55.9→46.9ms。計測のばらつきを含み、速度向上の保証ではない。1080×1512のRGBAは双方6,531,840 bytesで増加0。cache容量も同一、PNGは単色fixture約124〜141KB（実内容依存）。詳しい値はJSONを参照。

## 変更資産・配布

実行資産は`index.html`、`reports.js`、`reports-renderer.js`、`reports.css`のみ。関連テストと本証拠を追加・更新。変更3資産のURLを`20261212-reports-09`、UI/renderer API8にし、変更しないmodelはURL07/API5のまま。旧UI/renderer混在はversion guardで保存処理に進めず局所停止。実iPhoneの既存アイコンcache更新は未確認。

IndexedDB・既存記録・backup/restore/CSV・Insights・MusicBrainz・通信先・解析/MON-01・規約/privacy・ブランド資産は変更なし。検証で実CAAや個人記録を使用せず、記録編集は合成テストか利用者の明示操作だけ。

配布は既存buildの明示リスト29ファイル（`.nojekyll`含む）だけを候補Commitから抽出してSHA256照合する。既存`deploy/preview`へ同一tree・旧Previewの子commitを通常push。復旧`0cc377b3`を履歴保持。結果と固有URLは配信後のPR本文／作業領域の配信記録へ記載し、本報告自体の後追いcommitによる再配信は行わない。

## 残確認・判断事項

- 運営者による実際のAOTY画像のデザイン最終承認（ジャケット寸法変更の判断は不要、今回は無変更）。
- iPhone Safari／既存ホーム画面版で、タップ対スクロール・入力キーボード・編集／削除／失敗時下書き・詳細復帰位置・繰り返し開閉・背景復帰・旧cache更新・写真保存／共有／cancelを確認する。Chromiumのhas_touch/viewportは実Safariではない。
- Android、実端末のpeak memory・CPU・実CAA遅延、Access認証後画面／実配信HTTP hashはここで合格にしない。
- 日本語禁則は描画幅と端末fontに依存。既存fontを変更していないため、運営者が問題を見た実作品名で確認する。非常に長い名称は引き続き最大行数内で省略される。
- 初回性能テスト停止の原因は未特定。再実行で上限を確認したが、実機での安定性を置き換えない。
- 今回の機能上の独自判断事項はない。既存の即時アートワーク削除等も既存処理に従い、無保存で閉じても既に保存済みの変更があれば反映する。

将来のMonthly/Weekly連携は、同じ`openRecord(entryId, artwork)` adapterに呼出し側が明示opt-inし、それぞれの表示件数・anchor・再描画条件を検証する構造。Insightsはフィルタ／ランキングDOMとscrollを別に保持し、PNGのない呼出し元として必要な更新だけ行う。この段階ではどちらも適用していない。共通storeや全画面routerへ大規模に置き換える必要はない。

## 画像

合成画像・仮の作品名。番号比較用は全作品同点4.3。

- [AOTY・絞り込みON](aoty-design-on.png)／[OFF](aoty-design-off.png)／[score OFF](aoty-design-score-off.png)
- [同点連番とマリアード・ベイビー（ON）](aoty-final-on.png)／[同点OFF](aoty-final-off.png)／[同点score OFF](aoty-final-on-no-score.png)
- [長い日本語・英語](aoty-design-long.png)／[4作品](aoty-design-small.png)
- [Yearly一覧](yearly-list.png)／[そこから開いた既存詳細](existing-detail.png)／[復帰](yearly-returned.png)
- [score編集前PNG](aoty-before-score.png)／[編集後PNG](aoty-after-score.png)（entry-40が新しくtop10に入る）

生データ：`details-results.json`、`aoty-final-results.json`、`yearly-results.json`、`yearly-performance.json`、`performance-results.json`、`results.json`、`lifecycle-results.json`、`cache-results.json`、`protected-results.json`と各実行ログ。生成画像はpreviewのFileから取り出し、保存共有の一致をテストしている。
