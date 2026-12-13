# PR #71：Listening Report共通集計デザイン・AOTY均等配置

2026-12-12。基準Commit `27e4db4cafaa4c323715d631c0fb6d3f02fffc36`。既存PRと既存Git連携Previewのみを更新し、merge・Production・LAB・Cloudflare/Access設定変更・Token発行は行わない。

## 共通集計描画（コード確認済み）

`reports-renderer.js`のCanvas render内に小さな`summary()`を設け、Weekly/Monthly（filter両設定）とYearly（filter OFF）で使用する。modelのAlbums/Artistsをそのまま描き、集計/ランキング/絞り込みは変更しない。AOTYでは呼ばない。

描画可能領域は既存ヘッダー線の左右端に合わせる。領域を画像中央x540で二分し、それぞれの中央に数字＋ラベルの組を配置する。数字とラベルをそれぞれ元のfontでmeasureTextし、`start = center - (numberWidth + gap + labelWidth)/2`で開始座標を求める。桁数で組の中心が移動しない。数字/ラベルのfont・色・baselineと間隔は維持する。

| 項目 | Weekly / Monthly | Yearly |
|---|---:|---:|
| 描画領域x | 70〜1010 | 48〜1032 |
| Albums / Artistsの組の中心x | 305 / 775 | 294 / 786 |
| 数字font / ラベルfont | 76 / 30px | 54 / 26px |
| 数字baseline / ラベルbaseline | 272 / 270 | 198 / 196 |
| 数字とラベルの間隔 | 20px | 18px |
| 上の横線y（維持） | 179 | 140 |
| 下の横線y（追加） | 291 | 210 |
| 中央縦線x | 540 | 540 |
| 中央縦線y：今回の比較画像例 | 215〜276 | 156〜203 |
| Top Albums baseline | 330（維持） | 242→248 |

中央縦線の長さは、数字/ラベル双方の実glyph上下端に4pxずつ加え、floor/ceilした範囲。数字の高さに合わせ、上下線に接続しない。例はWeekly12 Albums/2 Artists、Yearly10 Albums/2 ArtistsのCloud Chromiumでの値であり、実端末fontでも同じy値になると断定しない。

線は既存`rule()`と同じ`#414d5d`・1.5px。下線の左右端は上線と一致し、縦線も同じstyleを使用する。囲み枠や新しい背景・装飾は追加しない。数字は`#f0f1f3`、ラベルは`#a1adbc`のまま。

Yearlyの数値下端から追加下線までは比較例で11px、下線からTop Albumsの実文字上端までは15px。見出しを6px下げることで、集計部分と見出しの間を確保し、ジャケット/順位/作品情報の位置は維持する。Weekly/Monthlyも下線と見出しの離隔を確保し、見出しと全ジャケット位置は不変。今回の変更に伴う縮小は行っていない。

## AOTYの上位3作品

上位1〜3位をすべて296×296pxにした。10作品時の配置は以下。296pxは幅984pxの領域に3枚と48pxのgap2つで正確に収まり、変更は不要だった。

| 掲載位置 | 改修前の寸法 | 改修後 | 改修後x / y |
|---|---:|---:|---|
| 1位 | 312 | 296 | 48 / 176 |
| 2位 | 288 | 296 | 392 / 176 |
| 3位 | 288 | 296 | 736 / 176 |
| 4〜6位 | 240 | 240 | 既存の横配置を維持 |
| 7〜10位 | 212 | 212 | 既存の横配置を維持 |

上段の上端176・下端472、順位baseline164・font32px・水色、作品名の開始baseline502を3作品で揃える。artistはタイトルの実際の最終行の直下に置き、星/scoreは段内の最大情報高さに揃える既存仕様。3/3/4・左から右の掲載順・同点でも1〜10の連番は維持する。

上段の最大ジャケット高が312→296となり、標準10件の比較例で情報領域が16px上がる。段間余白の追加配分上限を50→58pxにし、確保した16pxを段間へ最大8pxずつ配分する。比較例では中段が8px上がり、最下段とフッターは不変。実際の配分量は文字の行数で変化するため、一律のy移動は強制しない。

少数作品でも最上段は296pxに統一し、1位だけの特別拡大は廃止する。4位以下は「寸法維持」を優先し、**4〜6作品時に中段を280pxにする既存の少数作品向け例外も維持**した。表の240/212は3段・10作品時の値。架空作品・空枠は追加しない。

Yearly（filter OFF）の上段280/256/256や既存の少数拡大は変更しない。Weekly/Monthlyの全ジャケット寸法も不変。AOTYタイトル76px、ヘッダー線y128、Albums/Artists/Top Albums非表示も維持する。

## 実装の境界

実行資産は`reports-renderer.js`と、そのURLをreports-11→reports-12にする`index.html`だけ。renderer/UI API8は維持し、UI/CSS09・model07は変更しない。タイトル/作品名/artistのfontと禁則関数・星の形/色・画像の正方形crop・正式ブランド資産・解像度・footerは維持。

`reports.js`、`reports.css`、`reports-model.js`は基準とbyte一致。閲覧画面、Yearlyの詳細起動/対象ID/編集/復帰/再集計、PNG再生成条件、画像取得/キャッシュ、保存/共有/キャンセル、IndexedDB、backup/restore/CSV、解析/MON-01、規約/privacy、通信先を変更していない。画像プールは以前の基準ともbyte一致し、最大2、可視優先、先読み1/160px、LRUと既存容量制限を維持する。

## 限定検証結果（模擬確認）

すべて合成レコード/ジャケットとHTTPモックのCloud Chromium。iPhone Safari/WebKit・ホーム画面版・Androidの実機確認ではない。画像/個人記録を外部へ送信せず、実CAAや運営者バックアップは使用しない。

- 描画/共通集計：54ケース合格。W/M 8通り（filter×score）、Yearly/AOTY 20通り（当年0/1/4/10件・過去年10件×filter×score）、集計値0・7・42・428・1234・12345・1234567・99999999の24通り、日英UI/共有2条件。最後の24条件は桁数確認用の合成集計modelを直接描画する試験で、実レコードの再集計結果と混同しない。
- 数字とラベルのadvance幅による中心、元の値/font/色/間隔、半領域内の収容、上下横線と縦線の実Canvas stroke座標・style、非接続・数値/見出しとの離隔を確認。値は基準rendererへ渡したmodelと同じ。
- AOTYは0〜10件・11件以上も既存acceptanceで確認。上段296/均等48px gap/上下端/順位/タイトル開始/score整列、下段サイズ維持、同点連番、summaryの線/ラベルが追加されないことを確認。少数作品の既存下段サイズは基準と比較した。
- W/Mは意図的に集計ブロックが変わるため、全画面一致とはしない。タイトル領域とy300以降（Top Albums・全ジャケット・作品情報・footer）は基準と全画素一致。Yearly OFFはy265以降の本文が全画素一致。全レポートのfooterも一致。
- 既存AOTY最終4組合せ、Yearly acceptance4グループ、W/M browser15グループ、renderer11→12 cache更新、保護19資産/画像プールbyte一致も合格。長い日本語/英語タイトル・artist、マリアード・ベイビーの禁則、score ON/OFF、欠け/重なり/画像失敗を含む。
- Yearly既存詳細連携はja393px/en1280pxで再確認。重複作品ID、閲覧/cancel/メモのみ、scoreによるtop10変更、作品名/artist/画像/発売年/鑑賞日/削除の反映、0件復帰、追加済み件数/scroll、古い共有防止を確認。1200件の合成記録で10往復してPNG再生成0・外部要求0・observer残留0。cold画像を一覧/詳細で共有する要求は1回。
- previewとFile byte一致、ユーザー操作中のshare、正常cancel無表示/File保持・再共有、失敗/非対応代替も関連テストで確認。実OSの写真保存完了を検証したとはしない。
- 構文、`git diff --check`合格。無関係な全テスト、CAA実通信、性能調査、データ移行は反復しない。

実行コード：`reports_yearly_header.py`、`reports_yearly.py --acceptance-only`、`reports_aoty_final.py`、`reports_browser.py`、`reports_detail_link.py`、`reports_cache.py`、`reports_detail_boundaries.py`。証拠出力先を`MLA_REPORT_EVIDENCE_DIR=docs/reports-summary-design`へ切り替え、以前の報告画像を上書きしていない。cache検証は専用結果出力変数を使用。

## 配信・未確認事項

既存buildの明示29ファイルだけを候補Commitから抽出しSHA256照合。featureはCF-Pages-Skip付き、同一treeを旧Previewの子commitとして既存deploy/previewへ通常pushする。旧Previewと復旧0cc377b3を履歴保持する。最終SHA/Deployment/固有URLはPR本文と作業領域の独立した配信記録へ記載する。

未確認：実iPhone/Androidの実font/可読性・余白の見え方・cache更新・写真保存共有、Access認証後の画面/HTTP配布物hash、Cloudflare/Access全設定とProduction/LABポインタの独立API照合。模擬合格を実機合格に置き換えない。今回の296pxはそのまま採用し、寸法変更の追加判断は不要。少数作品の既存中段例外は上記のとおり維持している。実画像の最終承認は運営者確認待ち。

merge・Production・LAB更新・Cloudflare/Access設定変更・Token発行は行わない。

## 比較画像

同一の合成model・合成画像・フォントを基準/新版rendererに渡したPNG。いずれも全作品同点4.3。

| レポート | 改修前 | 改修後 |
|---|---|---|
| Weekly | ![前](weekly-before.png) | ![後](weekly-after.png) |
| Monthly | ![前](monthly-before.png) | ![後](monthly-after.png) |
| Yearly | ![前](yearly-before.png) | ![後](yearly-after.png) |
| AOTY | ![前](aoty-before.png) | ![後](aoty-after.png) |

[Yearly score OFF](yearly-no-scores-after.png) / [AOTY score OFF](aoty-no-scores-after.png) / [少数1作品](aoty-count1.png) / [長文](aoty-final-on.png)。詳細は各JSONとログを参照。
