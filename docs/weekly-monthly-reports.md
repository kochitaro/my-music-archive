# Weekly / Monthly Report 正式実装・PRレビュー用記録

基準：`76a542ad14b84bf1d3bc52c61abda9021434ce9f`（PR #70）。2026-12-11の実装開始時にGitHub mainと一致することを確認。既存の古いcheckoutをresetせず、新しいcheckoutの `feat/listening-weekly-monthly-reports` で作業した。

本書の区分：**コード確認**／**Chromium模擬検証**／**運営者の実機報告**／**未確認**。本体への実装・ローカル検証・PRまでの成果物であり、mergeや配信、正式環境での受入完了ではない。

以下1〜9節は各段階の記録。最新の再改修は第11節を参照。

## 1. 実装結果と仕様照合

|範囲|実装|
|---|---|
|入口|ListeningのInsights上部、タブと統計カードの間に2ボタン。Collection/Liveは非表示|
|生成画面|独立モーダル。Insightsを再描画せず、背景inert・focus trap・Escape・閉じる時のfocusとscroll復帰|
|期間|初期は今週／今月。月曜〜日曜／月初〜月末、前後矢印・日付／年月直接指定、未来期間は拒否。進行中を画面・PNG内で明示|
|Albums/Artists|完全かつ有効な鑑賞日で抽出した記録件数／既存Insightsの名前正規化によるアーティスト件数|
|Top Albums|週3・月5。既存scoreRanking、表示スコア降順、安定同点順・競技順位。同一作品の別記録も別行。0.0は評価済み、未評価は候補外|
|Genres/Labels|既存aggregate/countsを使用。複数値は各1票、同一記録内の大小違い重複は除外。空項目は分母外。ジャンルは上位5＋残票Others、小数1桁。Labelsは最大5|
|未登録・不足|不完全／不正／未登録日付を除外。0件・全未評価・カテゴリ未設定を空状態として正常生成|
|表示設定|週月共通、初期ON/ON。専用localStorage `mla-report-display-v1`。保存／読戻し失敗はセッションのみ適用し通知。既存JSONには含めない|
|PNG|端末内Canvas 2D、1080×1350、背景#11151b・基本文字#f0f1f3。週3枚／月5枚の正方形ジャケットを横一列|
|レイアウト|週月でTop Albumsと下段の基本領域を共通化。名称間隔を短縮、星を行内で整列。スコアOFFは共通領域を48px縮め下段へ割り当て、月間の名称行数も増やす。Labels OFFはGenres全幅|
|文字・図表|長い名称は測定幅による折返し・省略（対応環境ではgrapheme境界、英語は可能な範囲で単語境界）。原文は詳細欄。ジャンル凡例の色、水色1色のLabels棒、現行星パス・4.3以上の色分け|
|ブランド|既存Josefin SansとB-4をバイト不変で使用。ワードマーク→右にB-4を一体中央揃え、下にdomainを中央揃え。新規ロゴ・gradient・textureなし|
|画像|保存済みphotoを優先、なければ現行CAA release-group/front-250。同じURLをCORSモードの別Imageで読み込む。上位3/5枚だけ、モーダル内キャッシュ上限10、逐次decode、失敗は既存に合わせた♫。DBへ保存しない|
|保存|生成済みの同じPNGをpreview/Object URLとFileに使う。canShareを実Fileで確認し、保存ボタンの操作からshareを直ちに呼ぶ。非対応は長押し保存、downloadは補助。保存完了を断定しない|
|日英|モーダル・期間・状態・失敗案内・画像内の途中／空表示／Othersに対応。レポート名称は確定した英語表記|

既存Insightsの集計実装は変更していない。明確な仕様矛盾・データ消失リスクは今回の確認で検出しなかった。鑑賞日が未来の日でも**選択可能な進行中期間の範囲内なら含める**（未来の週／月の選択禁止とは別）。部分日付や日時文字列を日付へ推測補完せず、レコードを書き換えない。

## 2. 変更ファイルとデータ境界

- `reports-model.js`：厳密日付、UTCでの暦計算、期間、既存Insights関数への集計委譲、設定の型検証。
- `reports-renderer.js`：第2段階Canvas試作を正式仕様へ適用。モーダル内画像資源・中断・PNG化。
- `reports.js`：期間／設定／生成世代を所有するモーダル、設定保持、共有、復帰。
- `reports.css`：入口とモーダルだけに作用するスタイル。
- `index.html`：版付き資産参照、Listeningだけの入口、読み取りsnapshotを渡す小さな接続部分。
- `scripts/build-static.cjs`：新規4ファイルだけを既存の明示配布allowlistに追加。従来25点から29点へ。docs/tests等を配信しない。
- `tests/static_build.py`：配布allowlist期待値の更新。新規レポート単体／統合／cache試験と合成fixture、当該文書・証拠を追加。

**コード確認・模擬検証**：レポート操作では記録・写真・IndexedDB/settings/metaを書かない。JSON復元／CSVの既存コードは変更しない。表示設定の唯一の書込みは専用localStorageキー。名前・タイトルのDOM表示はtextContentで作る。個人記録・スコア・統計の外部送信、画像proxy、外部生成サービス、新規解析イベントはない。

`protected-files.json` は、Insights、解析、MON-01、法務、保存、写真、復元、検索、モバイルナビ、ブランド等16ファイルが基準と同じことのSHA-256照合記録。正式ソースの変更範囲は上記に限る。スコアランキングから作品詳細を開く別案件は実装していない。

## 3. 検証結果（合成データのみ）

|検証|結果・範囲|
|---|---|
|`node tests/reports.test.cjs`|7ケース合格。厳密日付・閏年・早い年・年越し週・月末・境界・過去/現在/未来・0/未評価・同点/重複・多値/空・Others/分母・設定|
|`tests/reports_browser.py`|19グループ合格、日英×週月×2設定の16 PNG。実アプリ統合、設定保持／失敗、Insights DOM/scroll保持、Collection/Live、CSV、共有6分岐、旧生成の破棄、長い名称、空／未評価、画像失敗、taint fallback、欠落JS/CSS|
|既存Insights単体|合格。既存集計ロジックの変更なし|
|既存解析単体|22ケース合格。加えて正式originを完全モックした正の対照で、レポート生成・操作による解析要求追加0|
|MON-01 `legal_owner_exclusion.py`|27ケース合格。standalone検出は明示stubであり実iPhoneではない。実collector通信0|
|`tests/unified_archive.py`|18ケース合格。保存・移行・復元・旧版競合・失敗保持・写真バイト・1200件/7MB超。初回は浅いGit checkoutに比較用旧Commitがなく停止したため、そのGitオブジェクトを取得後に完了。アプリ修正で回避していない|
|`tests/static_distribution.py`|source/dist通常URL/dist clean URL、ルート/サブパス、日英・390/1280の12組合せ合格。3領域CRUD・写真・JSON export/restore・法務・404・配布一致|
|`tests/static_build.py`|6ケース合格。新規4資産を含む公開境界・異常入力の停止|
|`tests/reports_cache.py`|旧unversioned JS/CSSを実ブラウザcacheへprime後、版付き4資産を読み込むことを確認|

全HTTPはローカルfixture応答／abort／collector mock。統合試験の想定外の外部要求0、page error 0、レポート操作のIDB書込み0。CAA経路の実通信とPNG書出しは前回試作の結果を再利用し、今回は失敗・再取得抑制・組込み部分を模擬検証した。無関係な全テストは反復していない。

結果は `reports-evidence/` のJSON/log、完成候補は `weekly-candidate.png` / `monthly-candidate.png`、UIは `*-modal-desktop.png` / `monthly-modal-iphone-sized*.png`。画像は自作合成ジャケットで、運営者の記録や実写真ではない。Clock固定の2026-12-06を用いた途中期間の候補画像であり、現在の運営者統計ではない。

|Weekly完成候補|Monthly完成候補|
|---|---|
|![Weekly](reports-evidence/weekly-candidate.png)|![Monthly](reports-evidence/monthly-candidate.png)|

|スマホ幅の生成画面|プレビュー部までスクロール|
|---|---|
|![生成画面](reports-evidence/monthly-modal-iphone-sized.png)|![プレビュー](reports-evidence/monthly-modal-iphone-sized-preview.png)|

## 4. キャッシュ・混在対策

今回追加する4資産は版付きURLで参照し（model/rendererは `?v=20261211-reports-01`、レビュー修正後のUI JS/CSSは `?v=20261211-reports-02`）、変更していないInsightsの既存版付きURLは維持。controller/model/rendererはAPI VERSIONを照合し、欠落・不整合は当該機能だけで再読み込み案内を出す。CSS欠落時も既存modalの基本styleと画像最大幅の小さなfallbackを使い、アーカイブは利用可能。旧HTMLは新機能を読み込まない。サイトデータ消去やアイコンの再追加を更新手段にしない。

service worker／manifest／Cloudflareキャッシュ設定の変更や全体再設計はしていない。Cloud Chromiumでのcache/missing-asset試験は、既存iPhoneアイコンに実際に残るキャッシュの受入証拠ではない。

## 5. 画像の権利・公開前の運営者判断

前回事前調査（2026-12-11）の整理を継承する。[MusicBrainz API利用条件](https://musicbrainz.org/doc/MusicBrainz_API)（非商用／商用条件、識別・rate制限）と[データlicense](https://musicbrainz.org/doc/About/Data_License)（core CC0／supplementary CC BY-NC-SA）と、[CAA画像のpolicy・著作権](https://musicbrainz.org/doc/Cover_Art_Archive)は別。

CAA取得成功・CORS成功は、ジャケットの複製やSNSへの公衆送信の無条件な許諾ではない。出典表記だけで許諾を代替できず、API契約も画像自体の権利と別。公開前に、適用される利用条件、利用者向け説明・画像権利に関する運用、権利者対応を運営者が判断する必要がある。今回、許諾済みと認定したり、法務ページを独断変更したりしていない。レポート生成でMusicBrainzへの新規検索は行わない。

## 6. 実機結果と受入の区別

**運営者の実機報告（2026-12-11）**：iPhone 15のLAB独立WebアプリでsecureContext/standalone/canSharePreparedPNGがtrue、PNG生成・共有メニュー・「画像を保存」・写真アプリ・X画像選択に成功。Safari上のCodexプレビューでも長押し保存・写真アプリ・X画像選択に成功。これらは試作の実機結果であり、今回の正式統合版を実機で試した結果ではない。

**未確認／受入未合格**：正式MLAの既存ホーム画面アイコン、正式統合版Safari、Android通常版／ホーム画面版。各実機で生成→OS保存または長押し→写真ライブラリ→SNS写真選択まで確認する。Filesへの移動が必要な手順は合格にしない。share Promiseのresolveだけで保存成功にしない。

実機では、既存アイコンを維持した更新、日英・週月・長い名称・設定・期間・キャンセル／失敗・背景復帰・連続生成、端末のピークメモリ／可読性も確認する。Cloudの実行時間・画面サイズ模擬・standalone stubを実機合格に置き換えない。

## 7. 本番反映前の残作業と今回の境界

レビュー、必要な修正、画像権利の運用判断、別途認められた手順での実機受入、merge／配信の個別承認が残る。今回main merge、Preview/Production配信、Cloudflare/Access設定変更、Token発行、旧GitHub Pages変更、既存LAB Deploymentの更新・削除は行わない。

開発環境には現在Cloudflare Secretがなく、削除済み認証を探索・復旧していない。Production/LAB等への変更操作はなく、現在のAPI状態を本実装セッションで独立再照合したとはしない。GitHub連携による意図しない配信を防ぐため、commitメッセージの先頭にCloudflare公式の `[CF-Pages-Skip]` を付けてpushする（[公式説明](https://developers.cloudflare.com/pages/configuration/git-integration/github-integration/#skipping-a-build-via-a-commit-message)）。これは設定変更ではない。既知のPreview対象 `deploy/preview` やProduction branchは更新しない。

実装PRはこの作業ブランチをmainへ提案するだけで、merge・配信承認を含まない。

## 8. merge前の限定レビュー対応（2026-12-11）

1. **集計途中：修正不要。** Weekly完成候補（2026-11-30〜12-06）はテストclockを12月6日（日）12:00 UTCに固定して生成していた。判定は利用端末の当日を基準とする `start <= today < end` で、週の排他的終了境界は12月7日。終了日当日にも記録を追加できるため、12月6日は正常に集計途中となる。12月7日・11日には同じ週の画面／Canvas描画文字の双方で集計途中が出ないことを日英で確認した。元の候補画像は修正・再生成していない。
2. **説明文：翻訳表現を修正。** 「日まで登録された鑑賞日が対象です。」は日付変数の欠落ではなく、完全な日付を意味した静的な日本語説明だった。「鑑賞日が年月日まで登録された記録が対象です。Albumsは鑑賞記録件数です。」へ明確化。英語・集計処理は変更していない。
3. **固定見出し：レポートだけに適用。** 既存 `.modal` / `.dialog` の外枠・背景・閉じるボタンを維持し、専用 `.report-heading` を不透明背景のsticky見出しにした。本文を `.report-body` にまとめ、初期の余白を保ち、モーダル内の先頭／途中／末尾でタイトルと閉じるを表示する。他モーダルの共通CSS・動作は変更していない。

限定検証 `python tests/reports_review.py` 合格：日英の期間境界6ケース、393px/1280px幅の2レイアウトで見出し座標・クリック可能性・末尾から閉じる・Insights DOM/scroll復帰・既存モーダルのstyle維持を確認。実Canvasの文字描画を観測し、画面だけの確認で代用していない。変更したJS/CSSのURL更新に合わせ、小さな既存cache検証も合格した。全テストの再実施はしていない。

`review-results.json` は集計model・PNG renderer・元のWeekly/Monthly完成候補PNGが元PRとバイト一致することも記録する。保存方式・画像の基本デザイン・集計仕様は不変。検証はすべて合成データ・HTTPモックのChromiumであり、iPhone実機のsticky表示確認を代替しない。

スクロール末尾での画像：[日本語393px](reports-evidence/review-sticky-ja.png) ／ [英語1280px](reports-evidence/review-sticky-en.png)。詳細結果は `review-results.json` / `review-run.log`。merge・配信・Token発行は行わない。

権利面の推奨：CAA/APIへのアクセス可否、メタデータlicense、画像自体の著作権を区別する。端末内の画像生成成功や共有APIの利用可否は、ジャケットの複製・SNSへの公衆送信の許諾を意味しない。出典表記だけでも代替できない。公開前に、利用条件と想定する公開用途を確認し、利用者向け注意事項・権利者からの申出への対応方針を運営者が定める。許諾・適法な利用根拠が確認できない画像について、SNS共有を無条件に許可済みと案内しない。本対応では法務画面の変更や新たな画像処理機能は追加していない。

## 9. 利用規約の承認済み追記・既存Preview配信（2026-12-11）

運営者承認により `terms.html` の第4条末尾へ、生成・保存した画像等をSNSその他の外部サービスに公開する場合の第三者権利尊重と、利用者自身の判断・責任に関する1項を日英で追加した。既存の第4条1〜5項、他の条文、問い合わせ窓口、第8条の責任制限の法令上の留保は不変。プライバシーポリシー、法務用JS/CSS、レポートの機能・画像・保存方式・解析は変更していない。前述のprotected-files記録は初回実装時点のものとし、今回のterms変更だけは承認された追加として区別する。

このPreviewは改定規約の正式施行ではない。改定日・施行日は日英とも未確定／Pendingとし、公開前の改定案であることを表示する。2026-12-01の初回施行履歴は別表示で維持する。正式公開の直前に、承認された実際の改定・施行予定日に日英4欄を確定し、再ビルド・hash照合する。Preview作業日を施行日として流用しない。正式公開を延期した場合も日付を再確認する。

限定検証 `python tests/reports_terms.py` 合格。承認済み日英1項とヘッダーの日付表示以外を逆変換すると、元termsにバイト一致する。390px/1280px × 日英の4条件で、全13条、第4条6項、言語切替／履歴復帰、問い合わせ、横溢れなし、storageアクセス0、外部要求0を確認した。privacy/legal/解析・レポート4資産は前Commitとバイト一致。既存の集計・画像生成・広範な回帰検証は反復していない。結果は `terms-review-results.json` / `terms-review-run.log`。

今回許可された配信範囲は既存 `deploy/preview` と既存Git連携だけ。規約修正Commitをfeatureブランチへ[CF-Pages-Skip]付きでpushし、その候補Treeと同一Treeで、復旧基準 `0cc377b3ff4d99b407fd3c1efe46d16129ecfb17` を親とする別のPreview用Commitを作る。Preview用Commitには配信抑止prefixを付けず、通常pushする。main merge、Production、旧GitHub Pages、Access/Cloudflare設定、新規Token、既存LABは対象外。復旧基準をリセットやforce pushで失わない。

事前のGitHub確認で既存Preview先端・Production branch・mainは記録と一致し、旧Preview先端のCloudflare Pages checkはsuccessで、Deployment IDも9b715275と一致した。現在Cloudflare Secretはないため、既存設定は運営者の当日確認（Production自動配信無効／Preview Access wildcard保護・許可メール1件・24h）を根拠とし、今回のAPI独立再照合とはしない。未認証HEADは403またはproxy tunnel 403となり、Accessログイン先行を実証できていない。配信後もGitHub check・固有URLの確認とAccess認証／hashの実通信確認を分け、後者が制限で未完なら合格としない。

実配信Commit・Deployment・照合manifest・到達できた範囲の結果は、独立した今回の配信記録へ保存する。条件の不一致・push拒否・配信失敗では停止し、自動再配信・設定変更・別経路への移行をしない。

## 10. 最終UIブラッシュアップ

閲覧画面と保存PNGを同じmodel/snapshotから生成し、閲覧はネイティブDOMの縦並びと全幅グラフへ変更。固定ヘッダーの共有／×SVG、生成スピナー、生成前の共有防止、保存画像の小さな開閉欄を導入。PNGは最下段domainだけを削除し、他の全画素・領域を維持した。集計・期間・専用設定キー・規約・privacy・保存基盤・解析／MON-01・ブランド資産は変更していない。

限定検証13グループ、16通りのモデル一致とPNG画素比較、旧版cache検証が合格。今回の報告・合成画像・実機未確認範囲は [最終UI報告](reports-ui-final/REPORT.md) を参照。以前の全体回帰検証の結果と、今回だけの追加検証を区別する。

## 11. 音楽体験の振り返りとしての再改修

入口をInsights最下部の独立カードへ移し、閲覧は期間内の全件、PNGは採点済み上位最大5件とした。既存Insights/Archiveに沿う同点・未採点の扱いを採用し、Genres/Labels/注意書きをレポートから削除。PNGを先頭大ジャケット＋下段最大4枚へ再設計し、規約4.6/5.4に権利尊重・法令遵守・権利帰属を集約した。以後はこちらを現行仕様とする。

[再改修の報告・日英規約・画像・検証・未確認範囲](reports-rework/REPORT.md)。以前の段階の証拠は履歴として残す。

## 12. 最終追加改修

入口はListening Archiveの一覧末尾・Backup直前へ移動し、PNGを期間設定直下の主表示とした。閲覧末尾のブランドだけを削除し、PNGの描画デザインは不変。画像取得を上限2・可視優先・URL共有のキューへ置き換え、LRUと小さなサムネイルキャッシュでキャッシュ描画を取得待ちから分離した。現行仕様・定量比較・限定検証・残確認は[最終追加改修報告](reports-final-addition/REPORT.md)を参照。上の各節は段階ごとの履歴であり、入口・プレビュー配置・キャッシュの現行仕様はこの報告を優先する。

## 13. リリース年絞り込み・共有キャンセル・PNG英語統一

対象週の月曜日／対象月の年に発売された作品のみを抽出する共通設定を追加（初期OFF、既存スコア設定を維持）。閲覧全件・PNG上位5件とAlbums/Artistsは同じ絞り込みmodelを使う。共有AbortErrorは無表示で画像を保持。PNGの固定文言は英語に統一し、登録データと操作画面の日英は維持した。画像プール・取得上限・cacheは不変。[今回の報告・画像・年またぎ・設定・共有の検証](reports-release-filter/REPORT.md)を現行仕様とし、過去の段階は履歴として残す。

## 14. Yearly / AOTY追加

3種別をWeekly / Monthly / Yearlyへ統一。Yearlyは暦年全体の共通集計、30件ずつの閲覧、最大10件のAOTY PNGを追加した。追加表示はPNGを作り直さず、score変更は表示数を保持。Weekly/MonthlyのPNG画素・全件表示・保存基盤を維持する。[年次の報告・構図・実寸・大量記録の模擬計測・残確認](reports-yearly/REPORT.md)を現行仕様とする。AOTY画像と実機の最終承認は運営者確認待ち。

## 15. AOTY保存PNGのブラッシュアップ

Yearlyだけ1080×1512（5:7）へ再構成し、日付/In Progressを削除。絞り込みONはPNGの数値欄を省き、ジャケットをさらに広げた。画像外の既存順位・段間の横線・実際のタイトル行数に沿うartist配置・段内のscore高さを追加/調整した。Weekly/Monthlyは全画素一致、集計/閲覧/段階表示/保存/通信/キャッシュは維持。[完成候補5画像・実寸・限定検証・負荷比較](reports-aoty-polish/REPORT.md)を現行のYearly画像仕様とし、運営者のデザイン最終承認を待つ。

## 16. AOTY最終調整・Yearly既存詳細画面連携

Yearly PNGだけ掲載連番1〜10とし、同点順・model競技順位は維持。ジャケット寸法を変えずヘッダー／フッターの余白と日本語禁則を調整した。Yearlyの作品行は鑑賞記録IDで既存詳細・編集を再利用し、閉じると年／設定／追加件数／近傍scrollを保持して復帰する。閲覧／cancelでPNG再生成なし、保存結果の描画差分がある時だけ再生成し古い共有を防止。Monthly/Weekly/Insightsには詳細連携を追加していない。[今回の実装・限定検証・画像・性能・未確認事項](reports-detail-final/REPORT.md)を現行とし、過去の報告は履歴とする。merge・本番反映はせず、運営者の実機確認を待つ。

## 17. Yearly PNGタイトル・ヘッダーの区別

当年リリース絞り込みONはAOTY 20XXだけのヘッダーとし、Top Albums/Releases OnlyをPNGから削除。OFFはYearly Listening Report＋対象年とし、Albums/Artists/Top Albumsを維持する。ジャケット寸法・本文文字組み・禁則・フッター・閲覧UI・詳細連携・共有/データ基盤は維持。[今回の画像・限定比較・未確認事項](reports-yearly-header/REPORT.md)を現行のYearly PNGヘッダー仕様とする。

## 18. Yearly・AOTYヘッダー余白

Yearlyの年→線→数値→見出しの3つの余白を各10px拡大。上端20pxと段間計10pxを再配分し、寸法・文字組み・最下段・footerを維持した。AOTYには同じrule仕様の横線だけをy128へ追加し、ランキング位置は維持。[改修前後の実測値・比較画像・限定検証](reports-header-spacing/REPORT.md)を現行の余白仕様とし、運営者の実機確認を待つ。

## 19. 共通集計ブロック・AOTY上位3作品の均等化

W/MとYearly OFFの数字＋ラベルを各半領域の中央に揃え、集計の下線・中央縦線を共通描画で追加。YearlyのTop Albumsは6px下げ、ジャケット位置は維持した。AOTY上段を296pxで均等化し、4位以下の既存寸法・少数例外は維持。[描画座標・余白配分・前後4比較・限定検証](reports-summary-design/REPORT.md)を現行仕様とし、merge/本番反映をせず実機確認を待つ。

## 20. Monthly/Weekly詳細連携・Yearly上段均等化

共通のentryId/既存詳細adapter/復帰・再集計・PNG比較をW/Mへ適用。AOTYだけ集計値を省く例外を維持し、W/Mはfilter ONでも件数変化をPNGへ反映する。Yearly上段を264pxで均等化し、下段・共通集計・footerを維持。少数は上段264、従来の段数・中央配置計算・4位以下寸法を維持する解釈。[共通化/再生成条件・少数解釈・実寸・画像・限定検証](reports-period-details/REPORT.md)を現行とし、merge/本番反映をせず実機確認を待つ。
