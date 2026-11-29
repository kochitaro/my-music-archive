# 一般公開前最終ブラッシュアップ05

指示日・検証日：2026-11-29。運営者の実機確認待ち。mainへマージしない。

## 対象と実装

起点main: `4f0b3427a2526332ef63fe12a0890b68f46e9da0`、tree: `64bf7ca4f77667f779fe76c14afc74fe5db2b41d`。
ブランチ: `feat/final-polish-05`。最終HEAD・tree、Draft PR、デプロイSHA・treeと固定Preview URLは、配布ZIP内の `delivery.json` に記載する（コミット自身を報告書に埋め込む循環を避ける）。

アプリ変更は `archive-toolbar.css`、`archive-toolbar.js`、`index.html`、`insights.js` の4ファイル。試験は `tests/final_polish_05.py`、`tests/final_polish_05_preservation.py`、`tests/final_polish_05_native.py`、検証資料は本ディレクトリ。

## パネル

共通の一列設定リストへ変更。外側パネルの追加枠を除去し、個別のselect枠を視覚的に撤去。項目名を左、値を右に配置し、細い罫線と控えめな矢印を使用。重複見出しを追加せず、22pxの×に44×44pxのボタン領域を確保した。行の最低高52px、左右余白16px、文字16px、背景は既存バーを継承。フィルター解除は下部の44px以上のボタン。

既存selectノード・ハンドラーを保持し、透明なネイティブselectが行全体を覆う。表示用文字はaria-hidden、操作時の読み上げはselect本体のラベルと選択肢を使用。独自の選択操作は追加しない。長い値は右端で省略し、ネイティブUIには全文・件数を残す。具体候補の件数と未設定件数・計算を変更せず、未選択だけ「すべて / All」へ変更。一覧件数は維持。

項目は現行DOM順を保持：Listeningはアーティスト、ジャンル、レーベル、タグ、鑑賞年、発売年。Collectionは同順の購入年と末尾の購入店舗。Liveはアーティスト、タグ、公演年、会場（定義配列順への並べ替えは行わない）。並べ替え・グループ化の順序も維持する。

言語・選択肢・領域変更に表示用値を追従。新しいパネル監視がモーダル表示中にclose操作を反復しないよう、開いている場合だけcloseを行う。

## 並べ替え条件の前後

3領域は同じselectを共有する。各領域の既存9項目から `label-asc` と `artist-desc` を除去し、7項目にする。リリース日新→旧、リリース日旧→新、領域の日付新→旧、日付旧→新、スコア高→低、スコア低→高、アーティストA–Zの既存順序を維持。

|領域|日付項目|変更前|変更後|
|---|---|---|---|
|Listening|鑑賞日|上記7項目＋レーベルA–Z（artist-asc前）・アーティストZ–A（末尾）|上記7項目|
|Collection|購入日|同上|同上|
|Live|公演日|同上（既存のリリース日項目も存在）|同上、他項目は維持|

## 旧条件の互換性

`tabFilters`は領域ごとのセッション内メモリ。IndexedDB/localStorageへのsort/group保存・読込は存在しない。JSONにもUI条件を出力しない。このため永続データの移行は不要。

`restoreTabFilters()`で `artist-desc` または `label-asc` を検出した場合、その領域の既存デフォルト `date-desc` へ補正する。Listening＝鑑賞日新しい順、Collection＝購入日新しい順、Live＝公演日新しい順。変更するのは該当領域のsort値のみ。group、各filter、他領域、記録・写真は変更しない。3領域×2旧条件の6ケースで、group=monthが維持されることを確認。

## 年代別件数ラベル

原因：`columns()`で `dense`（軸上限が3桁以上、またはslot<35）となると、件数のSVG textへ `rotate(-90 …)` とstartアンカーを指定していた。

年代別件数だけ回転指定を撤去し、`text-anchor=middle`、既存の棒中心xと棒上端-7のyを使用。文字幅見積りがslot-4を超える場合だけSVG `textLength/lengthAdjust` で列内に収める。桁数が極端な場合は文字が圧縮される制約がある。通常の2〜3桁を実測検証済み。

配色、rect属性、棒幅、年代順、最大8年代の段組み、スケール・集計は変更しない。月別Liveグラフの既存回転処理には変更を加えない。起点版APIとの比較で年別を含む他ブロックのDOM一致、年代別rectの全属性一致を確認。1・3・17年代×4幅×日英で横書き、上部中央、隣接非重複、SVG内収容を検証した。

## 自動検証とデータ保全

最終ログ・JSONを同梱。Node197件、静的ビルド6件を起点版／改修版で実行。画面試験はChromium、個人記録を使わない新規context、外部HTTPSを遮断して実施。

- パネル：320/375/393/430px × 日英 × 文字倍率1/2 × 3領域。選択、解除、閉じる、7sort項目、group、50→150→sort後50へのリセット、長い値、44pxの×領域、横はみ出しなし。
- ネイティブselect：クリック/Escape、ArrowDown/Enter、selectと行の操作面一致、長い選択値の画像。日英3領域。
- 既存sort/group/filter：各領域46条件、計138条件。従来の全件Map順と一致。
- 表示状態：identity・フォーカス・閲覧位置・領域再入場・stale処理。追加位置ずれ0px、言語切替は既存字幅変化±5px。
- 1,800記録・360写真の既存保存試験：表示操作後の全ストア一致、JSON/CSV一致、設定操作による記録revision不変。
- 同一originで起点版→改修版へ更新：753記録・合成写真付き全ストア/localStorage一致、JSON/CSVバイト一致。hashは `preservation.json`。
- 静的配布、3領域CRUD/写真/IDB/JSON、法的ページ、フッター、表示設定、固定バー・native swipeの結果は各ログ参照。
- 保護対象の他ソース、inline CSS、フッターマークアップは `protected-source.json` の通り一致。保存・復元・写真管理・検索・Insights集計・50/+100・モバイルナビのソースを変更していない。

既知6試験は起点と改修で同じ失敗：indexeddb_photos（旧比較AssertionError）、save_failure_safety（旧safety注入点）、remove_photo_maintenance、archive_insights、insights_browser（旧UI参照）、mobile_navigation_cards（非表示旧UI）。詳細は `legacy-comparison.json` と12本のログ。

試験初回のsandbox内socket/子プロセス禁止、試験コードの引数/長い値の末尾空白、古い年代別fixtureのmode復帰漏れ、dist未生成は実行条件を修正して再試験。モーダル監視の循環はアプリを修正して再試験した。歴史的な `archive_header_audit.py` は旧コミットのHTML全文一致を前提とし現行main用ではないため、成功扱いにしない。保護ソース照合で補完。

## 画像・実機手順

`before-{ja,en}-{listening,collection,live}-{filter,sort}.png` と対応する `after-*` は393×852px。同じ合成データ・言語・操作で比較。`long-*` は長い値の表示。年代別のbefore/afterは起点APIと実装APIを同じ幅で描画した検証コンポーネント（撮影時のみ固定バーの写り込みを除去）。

`iphone-synthetic.json` は3領域各251件、長い候補、分類・購入店舗・会場・スコア・複数年代、合成JPEG写真、保存保持用custom属性を含む。個人記録なし。固定Preview URLをSafariの新しい検証用originとして開き、Access認証後、設定のJSON読込から取り込む。既存の個人記録を置換しない検証環境で行う。

3領域のfilter/sort、日英、解除・×、native picker、group、50/+100・変更時リセット、Insights年代別の件数、JSON/CSV出力を確認する。Preview上の運営者実機確認後に最終の余白・文字サイズ・行高を確定する。

## 制約と公開状態

実iPhone Safari、iOSネイティブpickerの画面、VoiceOver、実端末の文字拡大、safe-area/回転/アドレスバー/慣性scroll、認証後Previewの実描画は未検証。200％はブラウザ上の文字拡大シミュレーション。WebKit成功を主張しない。

mainへのマージ、Cloudflare Production・Access・DNS・正式URLの設定変更は行わない。既存の `deploy/preview` 経路にのみ反映し、デプロイ固有URLの認証リダイレクトとGitHubの成功チェックを確認する。認証後の運営者実機受入は残る。
