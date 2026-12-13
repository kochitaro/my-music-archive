# PR #71：AOTY保存PNGのブラッシュアップ

基準Commit：`03e0e264cde6e2012241f0d8e68142467541b9f6`。合成データによる完成候補。既存PRとGit連携Previewのみを更新し、merge・Production・LAB・設定変更・Token発行は行わない。

## 変更内容

Yearlyだけ1080×1512px（5:7）へ変更し、引き伸ばしではなく配置を再計算した。AOTY 2026の半角1スペースを維持し、52→76pxへ拡大。期間とIn ProgressはPNGから削除した。アプリ内の期間・集計途中表示や年間集計は不変。

絞り込みOFFではAlbums / Artistsを表示。ONでは両方をPNGから除き、画像の開始位置を80px繰り上げ、ジャケットもさらに大きくする。Top Albums / Top Albums (2026 Releases Only)は維持。閲覧画面の数値は常に共通modelどおり表示する。

10作品時の採用寸法（すべて正方形）：

| 掲載位置 | 従来 | 絞り込みOFF | 絞り込みON |
|---|---:|---:|---:|
| 上段左・1作品目 | 244 | 280 | 312 |
| 上段2〜3作品目 | 220 | 256 | 288 |
| 中段4〜6作品目 | 178 | 216 | 240 |
| 下段7〜10作品目 | 150 | 192 | 212 |

左右余白は70→48px。1作品目は左側で約9%大きくし、3/3/4と段階的な強弱を維持する。少数作品は1〜2段の別寸法へ調整（2〜3件は332/304px、ON340/312px等）。部分的な末尾段は中央へ寄せ、存在しない枠は描かない。1件は470px、ON520pxを左に配置。0件はNo rated albumsのみとする。

## 順位・文字組み・区切り

- 順位はジャケット左上の外側、12px上をbaselineに配置。水色`#97C4CE`、上段32px・中下段24px。バッジや枠、画像上のoverlayはない。
- **番号は既存modelの順位をそのまま使う。** 同点の競技順位は1,1,3など同じ番号となる。掲載順と順位決定を変える連番への置き換えはしていない。運営者確認用の5画像は、構図が分かるよう合成スコアを分けて1〜10を表示している。
- 作品名は上/中/下段26/24/23px、artistは23/22/21px。従来の24/22/22px、22/20/20pxより改善。作品名は最大2行、1行ならartistを最大2行まで使える。どちらも長い場合はgrapheme単位で省略する。
- artistのbaselineは**実際の最終タイトル行＋artist文字サイズ＋4px**。1行タイトルの下に2行目用の空白を取らない。星/数値だけを段内で同じ高さにする。星の形・評価色・端数塗りは既存関数を維持。数値22px、星22px（上段）/20px（中下段）。
- 存在する段の間だけ`#34414f`・1pxの横線を描く。最長の作品情報を計測してから行位置・横線を決め、少数やスコアOFF時の余白を調整する。縦線・作品カード枠・グラデーションは追加しない。
- 背景、書体、ブランドカラー、正式Josefin Sans＋右B-4は維持。ブランドはフッター中央、baseline1482px。ドメインや追加説明はない。

## 変更範囲の確認

公開差分は`reports-renderer.js`、`reports.js`、`index.html`の3点のみ。

rendererはYearlyの描画のみを再構成。controllerはAPI版と、生成PNGのtraceからプレビューのwidth/height/aspect-ratioを設定する部分だけが差分。逆変換で基準controllerにbyte一致することを確認した。基本DOM、30件ずつの段階表示、年/期間/設定、共有・キャンセル・File準備処理は変更していない。

変更JS/rendererのURLを08へ更新し、controller/renderer API7で整合を確認。変更のないmodel API5、model/CSS URL07を維持する。旧07 JS/rendererとunversionedをcacheにprimeした試験でも08を読み込む。サイトデータ消去やアイコン再追加は要求しない。

`protected-results.json`に20ファイルと画像プールのbyte一致/SHA256、controller差分の限定を記録した。model・CSS・Insights・IndexedDB/写真/復旧・バックアップ/CSV・解析/MON-01・規約/privacy・ブランド・ビルドを変更しない。画像取得/通信先・並列2・先読み1・160px・LRU10件/推定16MiB・thumb24件・6秒timeoutは不変。

## 限定検証

- `tests/reports_browser.py`：既存15グループ合格。Weekly/Monthlyの対応する全PNG fixtureが基準03e0e26の画像と全画素一致。既存UI状態・共有6経路・長押し・解析正対照を維持。
- `tests/reports_yearly.py --acceptance-only`：4グループ合格。PNG1512px、5:7プレビュー、日英、閲覧の集計値保持、30件表示/追加、0〜11採点済み・未採点/0.0・同点、スコアON/OFF、長い日英名称、取得失敗、共有/キャンセル/再共有に合格。追加した確認は、日付/In Progressなし、件数表示条件、画像外の順位と既存rank一致、各段のスコア高さ、artist直下配置、横線の数と非重複、指定寸法、画像bounds。5種類の完成候補も生成した。
- `tests/reports_lifecycle.py`：Monthly/Yearly計7グループ合格。PNGと共有Fileの全byte一致・activation、取得中の切替、close、Observer非対応とYearly初回PNG中closeの停止。
- `tests/reports_cache.py`：旧版cacheから更新とAPI不整合時の局所停止に合格。
- `tests/static_build.py`：配布境界6テスト合格。
- モデル・CAA実通信・広範な無関係テストは再実施していない。すべてCloud Chromium・合成データ・モックHTTPであり、実iPhone/Androidの合格とは区別する。

## 生成時間とメモリ

他のブラウザ試験と分離し、基準rendererと現行rendererを直接比較した。フォント/シンボルを事前ロードし、250×250の合成PNG10枚を各25msで返す。engine/条件ごとにURLを分けてブラウザ内部decode再利用の影響を避け、2回目だけ同じプールでscore OFFを生成した。単回観測のため差を速度改善とは解釈しない。

| 条件 | 基準：初回/再利用 | 改修後：初回/再利用 |
|---|---:|---:|
| 絞り込みOFF・10画像 | 383.0 / 15.9ms | 337.4 / 16.3ms |
| 絞り込みON・10画像 | 337.6 / 19.0ms | 338.0 / 25.6ms |
| 保存画像1600px・同一画像10記録・ON | 38.6 / 17.0ms | 40.4 / 20.3ms |

ネット画像は初回10要求、再利用時の追加要求なし。原画像cacheは双方2,500,000 bytes（保存1600pxは1画像10,240,000 bytes）、容量上限は不変。dispose後はjob/cacheが0。大きな一括取得や永続保存を追加していない。

キャンバスのRGBA見積もりは5,832,000→6,531,840 bytes、**699,840 bytes（約0.67MiB・12%）増**。JS heap snapshotは約2.1〜2.7MiBの範囲で、GCの影響がありpeakではない。画像decode、canvas/GPU、ブラウザ内部cacheを含む総メモリは計測していない。模擬生成で重大な問題は観測されなかったが、iPhoneのpeakを保証しない。実データのジャケット、巨大な保存写真、CAA front-250を拡大した際の鮮明さも実機確認が必要。

生データは`performance-results.json`、比較コードは`tests/reports_aoty_performance.py`。テストログ・画像・保護結果を同梱し、SHA256SUMSを保存した。

## 運営者確認用画像

1. [当年リリース絞り込みON・10作品](aoty-design-on.png)
2. [絞り込みOFF・10作品](aoty-design-off.png)
3. [スコア非表示](aoty-design-score-off.png)
4. [4作品](aoty-design-small.png)／[0作品](aoty-count0.png)／[1作品](aoty-count1.png)／[8作品](aoty-count8.png)
5. [長い作品名・artist名](aoty-design-long.png)

同じ14件の合成データを使用し、OFFは14 Albums/10 Artists、ONは10 Albums/10 Artists。ONのPNGに件数は描かず、[アプリ内の閲覧画面](yearly-filtered-reading.png)では数値を維持している。画像の中身は実データではない。

## 残確認

完成候補の寸法・76pxタイトル・余白・文字省略・少数作品配置・既存同点番号を運営者が確認し、デザインを最終承認する。今回版をiPhone Safari/既存ホーム画面・Androidで写真保存/共有・キャンセル・5:7プレビュー・可読性・peakメモリ・旧cache更新まで確認する。前回の実機合格を新しいPNG寸法の合格に置き換えない。

Previewは候補tree/配布29ファイルをSHA256照合して、既存deploy/previewへ通常pushする。復旧0cc377b3と旧Previewを履歴保持し、main/Production/LAB・Access/Cloudflare設定・Tokenは変更しない。配信結果とHTTP/Access到達可否は別記録に保存する。認証後画面、実配信HTTP hash、Production/LABの現在ポインタ、Access全設定を独立照合できない場合は未確認とする。
