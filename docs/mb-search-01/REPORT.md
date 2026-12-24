# MB-SEARCH-01 実装・ローカル検証

基準Production：b7c9dca5995d98e2fdc171114e63ab47c3cbd4d2。独立作業領域 /workspace/mla-mb-search-01、ブランチ codex/mb-search-01。2026-12-24 UTC。

## 1. 実装結果

**キャッシュ効率、安全条件付きの時計自動復帰、検索取消、日英状態表示を実装した。Album優先取得は品質の採用判定を通らず有効化していない。cold検索の高速化目標を達成したとは報告しない。**

|承認項目|結果|
|---|---|
|Album優先取得の条件付き採用|見送り。同一MBIDの分類が取得途中で変わる反例では現行と異なる。承認条件の「同等の検索品質」を保証できず、現行の無条件全件browseを維持|
|メモリーcache効率|実装。URL cacheをLRU化し、artist識別の派生結果を再利用。TTLを元応答より延ばさない。永続cacheなし|
|時計異常からの自動復帰|実装範囲を限定。以前観測した有限の共有状態と現在の保存内容が完全一致し、未満了時間を確認できる場合だけ、旧版と同じ排他内で保守的待機後に復帰|
|検索取消|実装。キュー・応答・retry待ちのUI購読を即時取消。送信済み応答とRetry-Afterは処理し、古い結果を表示しない|
|状態表示|実装。検索中、順番待ち、通信応答待ち、通信制限待ち、安全時刻確認、取消、HTTP/network/timeout、復帰不能停止を区別|

日付範囲検索・検索品質や表示順の変更・15秒等の一律終了・外部診断収集は導入していない。

## 2. 変更ファイルと分離

配信対象の変更は search.js と index.html の2ファイルのみ。

- search.js：cancel購読と共有jobの分離、cacheのLRU/概算容量制限、artistMemo、既知期限の時計復帰、応答受信直後の時計確認、エラー分類と状態callback。
- index.html：検索状態の下の既存操作行に「検索を中止 / Cancel search」を追加。狭い画面では折り返す。AbortControllerと世代IDで取消・別検索を連携。既存statusの日英文言を更新。search.jsのcache URLを20261224-mb-search-01へ更新。
- tests/search_transport.test.cjs：新しい復帰条件と無期限停止の表示分類に対応する期待値を更新。時計の先行送信禁止・旧期限保持のassertを追加。
- tests/mb_search.test.cjs、tests/mb_search_quality.test.cjs、tests/helpers/mb-search-harness.cjs、tests/fixtures/mb-search-production.js：再現可能なVM比較と通信・cache・取消・時計試験。baseline fixtureは指定Productionのexact blob。
- tests/mb_search_browser.py、tests/mb_search_benchmark.cjs：ローカル限定UI/実ブラウザー通信試験と合成計測。
- docs/mb-search-01/：結果、画面、差分、検証記録。

既存のcheckoutはHEADが古いため使わず、新しいcloneへ指定SHAを取得してbranchを作成した。通常sandboxからCloud proxyへ到達できなかったため、許可された同じGit読取をsandbox外で再試行した。Productionからの新しいcloneであり、元の /workspace/my-music-archive、運営repo、前回の全調査資料は変更していない。

正式成果物・復旧キットの保管先は無変更。取得確認に使った復旧キットのローカルコピーも書き換えていない。push、PR作成、Preview、本番、Cloudflare設定、実MusicBrainz/CAA通信は0件。ローカル作業内容は未commitで、review用patchと変更一式を保存する。

## 3. 検索品質とAlbum優先の判定

新製品コードはbrowseArtist、titlePage、かな/NFKC、名前・alias・sortname照合、prefix、補完上位15候補、exact優先、MBID先勝ち、Album→EP→Single、発売日文字列降順、title/MBIDのtie-breakを維持。

24/350/1600件、英語・全角英語・日本語aliasの9条件で、指定Productionの全件結果と、新実装の全返却オブジェクトおよび各30件prefixを比較して一致した。日付不明・空日付・年/年月/日・将来日付・同title・secondary Live・ページ境界重複を含む。

Album優先の採用判定では、先にOtherとして現れたMBIDが後ページでAlbumへ変わる応答を再利用した。現行のunique→分類は当該MBIDを除外するが、type=albumで先に絞る候補はそのMBIDを先頭へ含める。この反例のassertは候補の不採用を確認するためのもので、製品にその方式を隠して有効化したものではない。

取得中更新は現行にも存在するが、今回の承認条件の下で「差が残っていても同等」とは判断しなかった。検証のために二重取得して照合する案もAPI負荷を増やすため実装していない。

識別の通信削減は同一要求・同一fresh結果の再利用に限定。別名らしい語を無検証で過去MBIDへ短絡する最適化は採らない。

## 4. cache仕様と効果

- URL cache：従来5分・180件を上限として維持し、アクセスした項目を残すLRUへ変更。JSON文字列長×2による概算4MiB上限を追加。
- artistMemo：同じnorm(q)の識別結果を最大64件・概算1MiBまで保持。元応答の最古取得時刻と、処理開始からの5分のうち早い方で失効する。
- 大きな応答は利用者へ返すがcacheへ保持しない。概算はserialized内容の管理上限であり、実際のJS heapを5MiB以内へ制限した証明ではない。
- 壁時計と単調時計の両方で年齢を確認。時計巻戻しでcache寿命を延ばさず、大きい進行差があれば再利用しない。
- pending共有は維持。1人の取消で別の利用者が必要とする同一要求をabortしない。
- 永続保存、履歴UI、検索語の外部送信、新規の分析イベントはなし。

同一検索のwarm時の追加要求は改修前も0件であり、新実装だけの通信削減効果とは扱わない。今回の追加効果は識別結果の再構築回避、使用中項目の優先保持、概算容量管理である。181個の小さい別URLを取得する途中でhot項目を再利用した模擬例では、最後のhot再要求が従来FIFOの追加1本からLRUの0本へ減った。限定したworking-set例であり通常検索全体の改善率ではない。CPUの統計的な改善率は測定していない。

## 5. 時計復帰の安全条件

通信stateは従来のv1、同じキー、同じ3項目、同じWeb Lockを維持。v2移行・旧stateの削除・nullの短時間置換は行わない。

1. 正常時の共有stateのraw値と、有限期限の残りを単調時計上へ記録する。ページload時は読取のみ行い、最初の検索前にsleepするケースにも基準を用意。
2. 250ms超の時計差を検出しても、既知の状態がそのまま残っており、活動中の自分の通信がなく、既存の30秒調整範囲内で待機可能なら自動復帰を試みる。
3. 旧版と同じ排他を取得し、raw値の一致を再確認。単調時計の未満了時間と既存壁時計の期限の遅い方を採用する。legacyのcooldownUntilも短縮せず保守的に延長して保存・再読取検証する。
4. その排他を保持して待機する。**通常の待機はロック外だが、復帰中は旧版も含め送信させないため、最大30秒の範囲で意図的にロックを保持する。** 競合文書が待機を打ち切る可能性はあるが、早期送信は許可しない。
5. 待機中に再び時計差が生じればnull停止を残す。取消・背景移行では保守的期限を残す。安全条件を満たして期限経過を確認して初めて基準と文書フラグを復帰させる。

変わったstate、未知の期限、既存null、容量/読取障害、大きな巻戻しで30秒以内の確認ができない場合は停止を維持する。保存内容を削除する案内はしない。

HTTP-dateは従来の3形式対応を維持。異常前に既知になっていた期限は単調時計上でも保持する。異常中に新しく受信したHTTP-dateを誤った壁時計で短縮しないよう、100ms watcherだけに頼らずヘッダー受信直後・期限保存前にも時計を確認する。確認不能ならnull停止へ進む。未受信またはCORS非公開のRetry-Afterを推測で保証することはできないという既存制約は残る。

閾値250ms・開始間隔1250ms・retry待機・timeoutの緩和はしていない。全ての時計問題が自動復旧する実装ではない。

## 6. 取消と状態表示

取消はAbortSignalでその利用者の待機を即時rejectし、世代IDを進める。結果確定、再試行通知、次のページ、metadata補完が古い画面へ戻らないよう既存の世代判定を維持する。

- 未送信のキュー・retry待機：有効な利用者が残らなければ新たに送信しない。
- 送信済み：利用者の取消だけでは直ちにfetchをabortせず、ヘッダー/Retry-Afterを従来20秒上限内で処理する。他利用者が残っていれば結果を渡す。
- 全利用者が取消済み：応答と必要なcooldown保存後に終了し、自動retryや次ページへ進まない。別検索は同じqueue/共有期限の後に進む。
- 既存の背景移行・timeout等によるabortは維持。
- 追加表示を取消した場合は、確定済みの結果を保持。新しい検索開始時の結果クリアは現行仕様どおり。

通常のUIは既存の単一statusと、小さい「検索を中止」操作のみを追加。null停止は有限cooldownとは別文言で案内する。状態のために検索語・端末・個人情報を外部収集しない。

## 7. 性能計測

### 合成計測：空キュー、応答250ms

|条件|改修前|改修後|要求数|
|---|---:|---:|---:|
|title cold|250ms|250ms|1→1|
|小規模artist cold|1501ms|1501ms|2→2|
|1600 raw作品のartist cold|20266ms|20266ms|17→17|
|alias補完が必要なartist cold|7756ms|7756ms|7→7|
|同条件warm|待機0ms|待機0ms|0→0|

model-timing.json参照。仮想待機時間であり、CPU/DOM/画像は含まない。全件先行取得を残しているため、coldの初回表示と全件取得は同じ経路。大量作品の速度目標は未達。

### ローカル実ブラウザー

詳細はevidence/browser-results.jsonおよびTIMINGS.md。Headless Chromium、390×844、合成135作品、API応答250ms、合成PNG。タイマー・1250msを短縮していない。実iPhoneや実APIの性能ではない。

- Tfirst：最初の追加可能buttonがDOMへ入り、2フレーム進んだ時点。
- 全件データ：artistでは最後のAPI JSON読取時点。整列・DOM・paintより前。warmはAPI読取がないためcacheと記録する。
- 画像：初回ビューポート内に見えるimgのcomplete/naturalWidth確認。画面外のlazy画像全件の完了ではない。
- title→warm title→artistの順に同じ文書を使うため、artist coldには先行検索後の共有間隔待ちを含む。完全に隔離したcold検索の分布測定ではない。
- 日英・前後各1標本で、誤差やUI overheadから改善率を算出しない。

初回のCORS試験はRetry-Afterを公開しておらず、ブラウザーがヘッダーを読めず通常backoffになった。模擬サーバー側にAccess-Control-Expose-Headersを明示してから最終検証した。未知のヘッダーを読める前提で成功扱いにはしていない。

## 8. 検証結果と影響

- 検索・既存通信制御・新規取消/復帰・品質：86試験成功。429/502/503/504、network、20秒timeout、数値/HTTP-date/不正/長いRetry-After、最終cooldown、容量拒否、state破損、Web Locks不足、dedup、cache失効、取得順を含む。
- Report/Insightsの関連単体：37試験成功。サンドボックスで子プロセスがEPERMとなった既存日付試験は、許可されたローカル再試行で成功。
- 静的build境界：6試験成功。通常のローカルbuildも成功。公開ファイルへの配信操作なし。
- Headless UI：日英の初回30件・追加60/90/120/135件の作品順、取消、HTTPエラー、CORS公開Retry-After、native Web Locksによる2文書直列、旧版との同居時計復帰を確認。JS errorなし。
- 前回調査の既存checksum一式を照合し、元repo・運営repoの作業treeが変わっていないことを確認する。保存・写真・Report・Insights・legal・analyticsの製品ソースは無変更。

新しい時計・取消の試験を通すために、旧「すべての時計差で必ず永久停止」という期待値は更新した。代わりに先行送信禁止・旧期限保持・未知状態停止・待機中再ジャンプ時のnull保持をassertしている。

通常sandboxではsocket/子プロセス起動がEPERMだったため、承認範囲の127.0.0.1サーバー・headless browser・既存日付試験をsandbox外で実行した。サーバーはループバックのみ・終了済み。外部APIはrouteで全て遮断または合成応答。Previewリンクを作成していない。

## 9. 前後画面

- [日本語：改修前](evidence/before-ja-results.png) / [改修後](evidence/after-ja-results.png)
- [英語：改修前](evidence/before-en-results.png) / [改修後](evidence/after-en-results.png)
- [通信応答待ち](evidence/after-en-response.png) / [通信制限待ち](evidence/after-en-limited.png) / [取消後](evidence/after-en-cancelled.png)
- [日本語HTTP失敗](evidence/after-ja-error.png)

白い画像枠は合成PNGであり実ジャケットではない。既存の色・余白・カード・追加ボタン・整列を保持している。

## 10. 未確認・残存事項と最小Preview確認

Album優先取得と、coldでの通信本数削減は未実装。これが今回の主な未完了項目であり、次回主要アップデートの速度目標を達成したリリース候補とはまだ扱わない。条件を緩める追加採用や二重照合通信は実施していない。

実iPhone 15/Safari/ホーム画面でのOS freeze・強制終了・復帰、実送信UAとnative preflight、実API負荷時、iOSのメモリー使用量、保存quota競合の新たな実機試験は未実施。単調時計の基準取得前・全文書終了中の時計変更を完全検出する方式ではない。既存v1が表現できないunknown/nullは自動解除できない。

Preview配信は別承認。承認後の最小確認案：

1. 検証専用の新規保存区画で合成fetchを設定し、Safari/ホーム画面の各1検索。日英status、追加操作、結果順、cancelを確認。通常利用の保存領域を消さない。
2. 同じ模擬通信で検索前sleep/背景復帰を1条件、応答中取消→別検索を1条件、既存null停止を1条件。未満了deadlineが消えず、復帰不能時の案内が出ることを確認。
3. 旧版タブを同一区画で開いた場合に開始間隔と保守的待機を確認。実APIを使わず、記録するのは合成要求開始と通信専用stateのみ。
4. 通常の実検索は承認された少数に限定。Tfirst・全件・可視画像を分離して記録する。実UA/OPTIONSは既存Inspectorが使える場合だけ通常要求から確認し、診断要求を追加しない。

保存データ・写真・バックアップの差替え、ホーム画面アイコン再追加、HAR提出、通信保護の解除は不要。push・Preview・本番・設定変更には今回のローカル実装承認を転用しない。
