# アーカイブの段階的表示 — 実装・検証報告

指示日2026-11-29。採用済み仕様の初期50件・追加100件を実装した。Listening・Collection・Live、グリッド・リスト共通。全件の並び替え・絞り込みと従来Map順を確定してから描画範囲を制限し、追加時は同じ結果snapshotと既存DOMを使う。保存範囲・保存検証・写真読み込み方式は変更しない。

mainマージと本番反映は行わない。認証付きPreview反映後、運営者のiPhone Safari実機確認と①開発・検証ルームの品質判定を待つ。

## 1–5. PR・基準・デプロイ

- 開始main SHA: `c2e5ce1dac274b43548aefb35ff317e39007f4b9`
- 開始tree: `701bee5eeb87b52f0f933ae8c32136edc3d19ac1`
- 作業ブランチ: `feat/archive-incremental-display`
- author/committer: `Codex <343321005+kochitaro@users.noreply.github.com>`。個人メール設定を使用しない。
- 開始Preview SHA: `0b61c278f054ed18e255b33067f7eab3e75bf5c8`、treeは開始mainと同一。
- 認証付きPreview alias: https://deploy-preview.my-listening-archive.pages.dev/
- PR番号、PR HEAD/tree、Preview SHA/tree、固定デプロイURLと成功チェックは、PR本文と完了報告で確定値を報告する。コミット自身のSHA/treeを同じコミット内へ自己参照させない。提出ZIPのrelease receiptにも確定値を含める。

[start-state.json](start-state.json) / [開始HTTP確認](hosting-before.json)

## 6. 変更ファイルと配布

実行時の変更は`index.html`のみ。新しい表示専用JSへの切り出しは行わず、配布許可リスト・ファイル数20を維持した。`archive-toolbar.js`の`view/getMode`、`mobile-navigation.js`の`setSection/getSection`等のインターフェースは維持した。

`tests/archive_incremental*.py`に境界・順序・状態・CRUD・保存・実操作・性能・合成素材生成の試験を追加。既存`tests/retractable_toolbar.py`は領域変更後の位置復元が完了してから次のスクロールを行うよう、待機を一箇所追加した。

[変更ファイル一覧](changed-files.txt) / [最終検証集計](verification.json)。

このフォルダーに検証ログ、画像、合成JSON、手順を置く。過去のdocsに既存試験が出力した更新は取り除き、無関係な画像差分を含めない。絞り込みパネル、ソート項目の削除、年代グラフ、B-4、正式T-6ヘッダー、PR #61フッター、法的文書等の改修は混在させない。

## 7. 初期50件・追加100件

初回は50記録まで。追加ボタンは末尾に同一要素として保持し、押下時に最大100記録を追加する。残りが100件未満なら全て追加。50件以下・空結果・表示完了後は親操作領域をhiddenとする。見出しを記録数へ含めない。

文言は「さらに表示 / Show more」。既存Insightsと同じ`btn alt`、最小44pxのタップ領域、同系統の余白。新しいアイコン・枠・進捗・常設説明・折りたたみ・自動追加・仮想スクロールはない。全件数とフィルター候補件数は従来の値を維持する。

## 8. 状態・snapshot

- メモリ上に3領域の`limit / anchor / insightsY / visited`を持つ。表示モードは従来どおり領域共通、既存tabFiltersは領域別。
- 有効なsnapshotは現在領域の一つだけ。全件結果、グループ情報、描画済み件数・位置、既存カードのMapを持つ。
- query署名は領域・sort・全フィルターの値（未設定条件と文字列値を区別）。presentation署名はmode・group・言語・表示項目。
- 記録内容のrevisionはDB初期読み込み後のメモリ上の番号。保存成功・回復によるdb置換・外部更新検知で進めてsnapshotを破棄する。設定だけの公開で変わるIndexedDB世代とは別。
- 追加時は領域・revision・query・presentationを再照合。変更済みの結果は追加せず、現在条件で再構築。sort/filter変更なら初期50件へ戻す。
- 追加は同期処理で範囲を確定し、次フレームの完了までbusy/disabledで再入を抑止。古いsnapshotの通知・位置補正・busy解除が新しい表示を操作しないよう、snapshot identityと位置epochでガードする。
- 追加では`items()`・`filters()`を呼ばない。実ブラウザ内のtest-only call counterで未呼び出しを確認した。
- localStorage・IndexedDBへlimitやanchorを保存しない。新しい汎用キャッシュ基盤は設けない。

## 9. グループ境界と順序

全件sort/filter結果を、既存Mapと等価な言語非依存キーのMapへまとめる。年・月・週・日・日付不明・グループなしを区別し、ラベルは従来の`groupName()`で作る。

**完全なMap順をflattenしてからprefixを取る。** 日付不明・部分日付がsort結果上で非連続になっても、従来Mapが同じグループへ集めた表示順を優先する。単純な連続segmentや、先にitemsをsliceする方式にはしない。

追加先が同じグループなら既存containerへDocumentFragmentで追加。次グループへ入るときだけ一組の見出し/containerを作る。既存のcontainer、カード、entryId、onclickを保持する。全sort/groupと同値・部分日付・未知日付を含む全件のentryId順を、従来Mapによる期待値と照合した。

## 10. 閲覧位置・フォーカス

|操作|表示上限|位置・フォーカス|
|---|---|---|
|さらに表示|+100|自動移動なし。同じDOMを保持。実際のrect差がある場合だけ補正|
|詳細開閉|保持|一覧を再描画せず、閉じたら元の記録へpreventScrollでフォーカス|
|編集・削除|保持|保存後に全件結果を再計算。保持アンカーが消えれば旧順で次、なければ前へ|
|新規追加|保持|アンカーを維持し、フィルターを解除しない|
|JSON復元|保持|snapshotを破棄し現在結果へ再構築。別データでIDが失われればfallbackを使用|
|sort/filter/解除|50へreset|一覧先頭へ移動。既存パネルと操作バーを維持|
|group変更|保持|記録IDを基準に復元。順序変更で必要なら範囲を補う|
|grid/list|保持|画面内の記録IDとviewport offsetを復元|
|領域変更|領域別に保持|初訪問50件。タブ・横スワイプが同じsetSectionを使う|
|Archive/Insights|保持|Archive DOMを維持し、画面別の位置を復元|
|日英|保持|合成sort changeをユーザーのquery変更と区別し、アンカーを復元|
|reload|50、Listening/Grid|従来の初期モード。reload時だけhistory復元と競合しないよう先頭へ。既存設定は保存|

アンカーは画面内のフォーカス済みカードを優先し、なければ最初の画面内カード。ID・viewport top・旧順序・fallback scrollYを使用する。深い記録の復元は翻訳・layout後に一度、実測の差分だけを補正し、native scroll anchoringとの二重加算を避ける。明示的なwheel/touchmove/スクロールキーで遅延補正を取り消す。先頭付近に記録アンカーがない場合は同期で位置を整え、直後の操作を遅延補正で上書きしない。

既存アンカーが上限の直後へ移動したときは、そのIDを含む最小の100件単位まで上限を増やす。実フォーム/保存経路に対応する合成試験では、index 47の記録の前へ3件挿入しindex 50へ移動したとき、50→150件へ補って位置を保持した。

追加ボタンが移動/消失する場合、操作したボタンから最初の追加記録へpreventScrollでフォーカスを移す。不可視のaria-live statusで追加件数を日英通知し、常設文言は増やさない。100件と最終1件をキーボードで確認した。

結果：追加位置ずれ0px、詳細・mode・CRUDは2px以内。言語切替は同じアンカーが画面内に残り、Chromiumの最終試験では+5px/-5px。字幅・layout差を含む完全なpixel一致は主張しない。実機Safari/VoiceOverとアドレスバー伸縮は受入試験へ残す。

## 11. データ保全

- pinned mainから同一originの実装版へ更新し、453件と合成写真を含む**全IDBストア、JSON/CSVバイト列、3領域Insights DOM**が一致。
- 93枚の写真について、旧main/実装版の全件JSONからbase64を復号したバイト列のSHA-256も全件一致（[個別hash](photos-sha256.json)）。
- 1,800件・写真360枚の別試験で、追加・表示変更・領域/画面往復による全ストアとlocalStorageの完全一致、JSON/CSVの全件バイト一致を確認。
- 言語/表示設定は従来の設定保存を行う。settings/metaの更新を無変更とは扱わず、archive/photosの不変性と記録revision不変を別々に確認。
- `archive-store.js / photo-store.js / photo-lifecycle.js / recovery-export.js`など19の保護対象ファイルをmainとバイト照合。移行検証・CSV生成・commitロジックも表示用無効化フックを除いて一致。
- 表示用prefixをdbへ代入せず、保存candidateにも渡さない。全件sort/filter、候補件数、Insights、JSON/CSV、復元、写真参照は全記録を対象とする。

[ソース照合](preservation-source.json) / [更新・CRUD](upgrade-crud.json) / [閲覧のみの保存不変性](acceptance-state.json)

## 12. 性能再測定

[中央値CSV](performance-medians.csv) / [全試行・条件](performance-raw.json) / [進捗ログ](performance-progress.log)

100/200/500/1,000/3,000件、写真あり/なし、3領域、grid/listでmainと実装版を同条件で比較。各3回。測定対象領域にN件、他2領域は各1件とする。調査時の「各領域N件、合計3N件」とは異なるため、調査値との倍率比較はしない。

ローカルの正式Josefin Sansを読み込み、写真条件は各領域の20%へ参照ごとに異なる900×600 JPEGを保存する。24種類の手続き的な合成パターンを基に、各参照のバイト列と写真IDを別にしている。CAAは両実装とも同じローカル250px JPEGへテスト文書内でのみ置換し、実通信・個別画像cache増加を制御。MusicBrainz/CAAを含む外部HTTPS通信は遮断する。

版・件数・領域・mode・写真ごとに新しいcontextを作り、反復ごとにreload。大きなDOM/写真を長時間同じcontextへ蓄積し続けない。JS同期時間、強制layoutまで、2rAFまで、DOM、JS heap、指定領域/モードまでの起動を記録する。編集再描画はメモリ上の変更後の描画であり、保存検証の時間を含まない。`actualMode`は各操作時の実際のlayoutを表す。

操作名initialは初期表示上限の一覧再描画（warm DOM）のJS/layout時間。別のstartup値は、保存データの起動読み込みから指定領域・modeの一覧までを含む。seed後にcontext内で3回reloadするため、IDB・フォント・画像decode/cacheはwarm寄りであり、cold startの保証ではない。2rAFは全画像のdecode/paint完了やINPではない。起動は領域/モードの切替を含む。JS heapは画像・GPU・DOM内部を含むプロセス全体ではなく、GCの影響を受ける参考値。実写の容量分布・iPhoneのメモリ上限を再現する測定でもない。

全2,880操作試行・起動360試行、960条件が各3回、ページエラー0。追加処理の条件別JS中央値は約5.1〜55.4ms。位置・フォーカス・状態照合・900px合成写真等を含む正式ハンドラーの測定で、調査時のカード追加単体の値と同条件ではない。全試行で対象の表示件数も一致。以下は最大3,000件の比較。全5件数と全操作は[性能比較表](performance.md)とCSVを参照。

|測定領域N|写真|領域|開始mode|main JS ms|実装 JS ms|main DOM|実装 DOM|追加≤100 JS ms|
|---:|---|---|---|---:|---:|---:|---:|---:|
|3000|なし|listening|grid|573.4|144.7|106725|2871|35.3|
|3000|なし|listening|list|555.3|156.5|118296|3071|43.6|
|3000|なし|collection|grid|616.9|155.1|106736|2882|40.2|
|3000|なし|collection|list|600.8|162.8|121307|3132|46.9|
|3000|なし|live|grid|238.7|143.0|12844|1033|7.8|
|3000|なし|live|list|601.7|143.5|109258|2883|34.8|
|3000|あり|listening|grid|558.8|153.8|106725|2871|44.7|
|3000|あり|listening|list|701.5|159.4|118296|3071|48.0|
|3000|あり|collection|grid|641.2|169.1|106736|2882|49.1|
|3000|あり|collection|list|671.1|161.8|121307|3132|51.1|
|3000|あり|live|grid|253.2|140.6|12844|1033|10.9|
|3000|あり|live|list|538.2|141.3|109258|2883|42.6|

## 13. 画像

左がmain、右が実装版。同じ合成記録・同じviewportアンカーで比較した。ローカルフォントと合成保存写真を使用。

- [日本語比較](comparison-ja.png) / [英語比較](comparison-en.png)
- [改修前・日本語](before-more-ja.png) / [改修後・日本語](after-more-ja.png)
- [改修前・英語](before-more-en.png) / [改修後・英語](after-more-en.png)
- [先頭・日本語](after-top-ja.png) / [先頭・英語](after-top-en.png)

## 14. 自動検証

- Node全197件、静的ビルド6件を基準mainと実装版で確認。
- 境界：16件数×3領域×2言語×2mode＝192条件。初期、+100、端数、ボタン、総数、全件集合・順序を確認。
- 全sort/group/filter：3領域×日英で150条件。grid/listを含み、従来Map順と完全一致。
- 状態：既存DOM/ボタンidentity、追加時items/filters未呼び出し、連打、stale query/revision、深い詳細、mode/group/言語/領域/画面、reload、全件保存不変性。
- 実フォーム：深い位置の編集/削除、フィルター範囲外への編集、フィルター中の新規追加、アンカーを含む範囲補完。
- 実操作：320/393/1280×日英6条件。44px・固定バーとの余裕、キーボード、最終フォーカス、native CDP横スワイプ、200%文字、先頭へ戻る。
- 表示項目：38条件。全フィールド、日英、上限150維持、設定だけでは記録revisionを進めない。
- 静的配布：source/dist、ルート/サブパス、clean URL、日英12条件、3領域CRUD/写真/JSON/IDB、法的画面と404。
- 保存基盤：18グループ。停止、競合、中断、復元・写真保護、大容量保存を含む。復元失敗ナビゲーションとrestore-safetyも確認。
- browser smoke14グループ、T-6正式ヘッダー24pixel一致・旧query48・host20、PR #61フッター24、操作バー、更新・上へ戻るを確認。

既存5試験はmain/実装版を別々に再実行し、同じ失敗signatureを確認した。旧データ比較・旧注入点・旧Grid/非表示旧List等の既存前提に起因し、無関係な試験や機能を修正していない。追加で旧`mobile_navigation_cards.py`も非表示Grid参照でmainと同じ失敗。現在の操作バーとnative swipeは新しい実操作試験で検証した。

初回の一部runnerはWebKit未導入/引数・import経路等の環境・試験呼び出しで失敗した。導入済みChromiumの正しい引数・経路で再実行した結果と区別する。WebKit/Safari実機成功を主張しない。

[境界](acceptance-boundaries.json) / [sort/group/filter](acceptance-sort.json) / [状態・保存](acceptance-state.json) / [CRUD](upgrade-crud.json) / [実操作](navigation.json) / [表示項目](display-fields.json) / [旧5試験比較](legacy-comparison.json)

## 15. 配布物

[20ファイルのSHA-256](dist-sha256.json)。許可リストと配布ファイル数は不変。docs、JSON、試験コード、比較画像、test-only probeはdistへ混入しない。Previewへはこのtreeから通常の静的ビルドを行う。

## 16. 実機素材

[手順](device/README.md)。新しい固定Preview originと検証用プロファイルで実施し、日常の個人記録を置き換えない。

[0件](device/empty-0.json) / [50件](device/boundary-50.json) / [51件](device/boundary-51.json) / [95件](device/remaining-95.json) / [151件・グループ](device/groups-151.json) / [251件・保存写真](device/multi-251-photos.json)。各領域の件数。任意の境界は素材生成スクリプトでも作成できる。

## 17. 制約・残存リスク

実機iPhone Safari、VoiceOverの実音声、アドレスバー・慣性scroll・回転・バックグラウンド復帰、実写真の大容量/多様なEXIF/容量上限は未検証。認証後のリモートPreview実画面は運営者が確認する。

全記録と現行アーカイブの全参照写真の読み込み・整合性検証、保存・設定保存、全件sort/filter・候補集計、Insights集計、全件書出しは残る。既存の翻訳Observerは表示済みDOMを走査するため、追加を重ねて全件DOMへ近づくと負荷が増える。今回の50/+100は数千件以上の快適さやメモリ上限を保証しない。

## 18. 未変更の範囲

mainへマージしない。GitHub Pages、Cloudflare Production配信ブランチ`deploy/holding-page`（開始SHA `3cfb40b0a4a52f652b0873b326fcc7cde88d8222`）、Access、DNS、正式URLの公開設定、個人記録・写真に変更操作を行わない。検証は新規の使い捨てブラウザ保存領域と合成データのみ。管理画面の全設定値の外部監査を行ったという意味ではない。

開始・完了時のGit refsと公開HTTP状態、Previewデプロイ結果は完了報告で照合する。Previewだけを既存の保護された配信経路へ反映する。
