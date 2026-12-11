# PR #71：共有キャンセル・リリース年絞り込み・PNG英語統一

改修基準：`663df02ef195e02c4bb5da37d46f16948233204e`。2026-12-11。今回は既存PRを継続し、既存Git連携のPreviewだけを更新する。main merge・Production・LAB・Access/Cloudflare設定・Tokenは対象外。

## 改修結果

- 共有の`AbortError`はメッセージを表示せず終了する。生成済みFile・URL・選択期間・設定を保持し、再共有できる。前の共有結果やエラー表示も残さない。他のエラー・非対応時の長押し保存案内は維持する。
- スコア設定の隣に「2026年リリースのみ」／「2026 Releases Only」を追加。年は選択期間から動的に決定。初期OFF、週月共通、スコア設定とは独立し、既存専用localStorageキーへ保存する。
- 閲覧とPNGに共通の絞り込み済みmodelを使用。Albums/Artists、全件一覧、採点済み上位最大5件、見出しが同時に更新される。生成開始時に旧Fileを無効化し、古い設定のPNGを共有できない。
- PNGの固定文言をアプリ言語から独立させ英語に統一。`In Progress`、`No rated albums`、`Untitled`、`Unknown Artist`も対象。登録済み作品名・アーティスト名は翻訳しない。見出しは両方で`Top Albums`／`Top Albums (2026 Releases Only)`。

Archive末尾の入口、PNG上部常時表示、固定ヘッダー、保存方式、1080×1350の構図・配色・ブランド・スコア色は維持した。長い見出しと2つのチェックボックスは幅に応じて折り返す。

## 集計と年の決定

`reports-model.js:targetYear()`は既存`period()`が作る`range.start`の年を使用する。文字列から年を取り出すためUTC/localの変換は挟まない。週は月曜、月は月初が基準。端末の現在年は絞り込み条件に使わない。

`summarize(records, range, {releaseOnly})`で完全な鑑賞日による期間抽出に、既存`MLAInsights.dateParts(record.release)?.year`との比較を追加した。登録済み`release`の年のみ・年月・年月日を既存解析と同じように扱い、不明または不正な日付はON時に除外する。鑑賞日・発売日の推測、補完、書き換え、外部照会はない。

既存の`scoreRanking()`・`recordScore()`・`counts()`をそのまま使用。重複記録は別件、同点は既存の安定順・競技順位、0.0は採点済み、未採点は閲覧末尾・PNG候補外。スコア非表示でも対象・順序は変わらない。

### 年またぎの検証

| 選択期間 | 絞り込み年 |
|---|---:|
| 2025-12-29〜2026-01-04 | 2025 |
| 2026-12-28〜2027-01-03 | 2026 |
| 2027-01-04〜2027-01-10 | 2027 |
| 2025年11月 | 2025 |
| 2026年11月 | 2026 |

上記5例をChromiumのAsia/Tokyo、America/Los_Angeles、Pacific/Kiritimatiの3タイムゾーン（15例）で確認。週月切替に伴う年の再計算も確認。2027年の例はfixtureの基準時刻を2030年にして検証しており、現時点で未来の期間を選べるようにしたものではない。既存の未来選択禁止は維持する。

Node単体でもUTC、東京、Los Angeles、Kiritimati、Honoluluの5ゾーンを別プロセスで確認。`today()`は従来どおり端末ローカル日付、期間計算は日付文字列とUTC calendar演算を維持する。

### 合成データの前後比較

| UI言語 | 絞り込み | Albums | Artists | 閲覧件数 | PNG件数 |
|---|---|---:|---:|---:|---:|
| 日本語／英語 | OFF | 12 | 10 | 12 | 5 |
| 日本語／英語 | ON・2026年 | 8 | 6 | 8 | 5 |

前年・翌年・年不明を除外し、年のみ・年月・年月日の2026年作品を含めた。ONの8件には未採点1件と0.0の1件を含む。4.3の同点2件は既存順・同順位。鑑賞日不完全／期間外は両方で除外。PNGのAlbums/Artistsは5作品の件数ではなく、この絞り込み後の期間全体の値。

## 設定とキャッシュ

`mla-report-display-v1`・version 1を維持し、booleanの`releaseOnly`を任意項目として追加。項目のない既存設定はOFF、既存score=falseも維持する。未知の値をtrueへ推測変換しない。JSONバックアップやIndexedDBのschemaは変更しない。実際のページ再読み込み後、週月共通の2設定の保持と記録JSON不変を確認した。

4つのレポート資産を`?v=20261211-reports-06`へ更新。controller/renderer API5、model API4を照合し、新旧混在時は当該機能を停止して再読み込みを案内する。旧05（model04）とunversioned資産をcacheにprimeした検証で、06取得とモデル不整合時の局所停止を確認。既存アイコンの再追加や全体cache設計の変更はない。実iPhoneのcache更新は未確認。

## 限定検証結果

すべて合成データ、ローカルまたはinterceptしたHTTP、Cloud Chromium/Nodeによる検証。実iPhone／Androidの合格とは区別する。

- `node tests/reports.test.cjs`：11テスト合格。既存7件＋フィルター・年の指定例・設定互換性・5タイムゾーン。
- `python tests/reports_release_filter.py`：6グループ合格。日英・393/1280px、旧設定320px、絞り込み0〜7件×スコアON/OFF、未採点/0.0/同点、週月・再起動後の設定保持、長い名称、英語固定文言、日本語データ、年またぎ15例、連続変更と旧PNG破棄。
- 共有専用ケース：先にDataErrorを出した後もAbortErrorで無表示に戻る。同じFile/URL・model/settingsを維持し、再共有成功。resolve→AbortErrorも無表示。NotAllowedError/InvalidStateErrorと非対応時には案内を維持。共有操作のuser activationとFile一致を確認。成功resolveでも写真保存成功とは断定しない。
- `python tests/reports_browser.py`：既存15グループ合格。全件/上位5、UI状態、PNGの少数・長文・失敗、240件、共有6経路、analytics正対照。OFF画像の変更が固定英語文言の領域外にないことを旧承認画像と画素比較。新しい絞り込みfixtureでは、同一データの日本語／英語UIから生成したPNGが全byte一致。
- `python tests/reports_resources.py`：8ケース合格。取得最大2、重複防止、PNG/UI所有権と片側キャンセル、可視優先、LRU・容量上限。
- `python tests/reports_lifecycle.py`：3グループ合格。取得中の期間・スコア・リリース絞り込み変更、上位5枚の取得各1回、共有PNG一致、closeで全解放、Observer非対応も上限2。
- `python tests/reports_cover_scroll.py`：120種類の合成保存画像、表示canvas数1/8/8/9/1、追い出し後の再表示とclose解放に合格。
- `python tests/reports_review.py`：終了期間のUI/PNG表示・日英固定ヘッダーと元画面復帰に合格。PNGは`In Progress`、操作画面の日本語は「集計途中」。
- `python tests/reports_cache.py`：版付き資産更新とAPI不整合時の停止に合格。
- `python tests/static_build.py`：配布境界6テスト合格。

この改修による影響がない過去の全集計・CAA実通信・全体回帰は再実施しない。

## 非変更と画像取得への影響

公開変更は`index.html`（版付きURLとguard）、`reports-model.js`（任意絞り込み・設定）、`reports.js`（UI・共有）、`reports-renderer.js`（固定英語・見出し）、`reports.css`（折り返し）の5ファイルのみ。

`protected-results.json`に18ファイルの基準Commitとのbyte一致とSHA256を保存。Insights・保存/復旧・検索・ナビ・解析/MON-01・規約・privacy・ブランド・ビルド手順を変更していない。`loadSafe/createResources`および`observeCovers`の関数部分も基準Commitとbyte一致。取得2件、先読み1件・160px、URL共有、原画像10件/推定16MiB、サムネイル24件/約2.58MiB、CORS/no-referrer、6秒timeoutを維持する。新しい通信先や永続画像保存はない。

キャッシュ容量は推定RGBAで、プロセス全体のメモリ上限ではない。フィルター切替時も同じリソースプールを使う。PNGと一覧の参照解放・中断は従来どおり利用者別leaseで処理する。今回、速度の改善率を再計測・断定せず、上限・所有権・再利用と描画の回帰を確認した。

## 画像・記録

- 閲覧：[OFF](filter-off-reading.png)／[ON](filter-on-reading.png)
- 保存PNG：[OFF](filter-off.png)／[ON](filter-on.png)／[3作品](filtered-count3.png)
- 少数PNG：[0](filtered-count0.png)／[1](filtered-count1.png)／[2](filtered-count2.png)／[4](filtered-count4.png)
- 年またぎ：[Weekly PNG](year-boundary-weekly.png)／[閲覧](year-boundary-reading.png)
- その他：`filter-results.json`、`model.log`、`browser.log`、`resources-results.json`、`lifecycle-results.json`、`cache-results.json`、`cover-scroll.json`、`review-results.json`、`build.log`。

「In Progress」の例はfixture clockが2026-12-06のためで、終了済み期間に誤表示しているものではない。

## 残確認・判断事項

`AbortError`は共有キャンセルと共有先なしの双方に使われるため、API応答だけで完全には判別できない。取得可能な情報に基づき、この種別は静かに終了する。他のエラーと`canShare`非対応は案内する。このAPI上の限界以外に、今回新しく運営者の仕様決定を必要とした事項はない。

iPhone Safari／既存ホーム画面版・Androidの実OS共有キャンセル、写真保存、再共有、再起動後設定、タイムゾーン、旧cache更新とメモリは運営者確認待ち。今回の模擬成功を実機合格に置き換えない。Access認証後の配信画面と配信HTTP byte照合も、実行環境から到達できない場合は未確認とする。

Previewは既存`deploy/preview`へ同一候補treeを通常pushし、旧Previewと復旧基準0cc377b3の履歴を保持する。配布29ファイルとCommitの全点SHA256照合、GitHub check、未認証Access応答は別の配信記録へ保存。現在のProduction/LABポインタとAccess全設定はAPIで独立再照合していない。main merge・Production/LAB操作・設定変更・Token発行は行わず、運営者の実機確認を待つ。
