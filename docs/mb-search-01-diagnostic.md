# MB-SEARCH-01 実機通信診断 Preview

基準: `b7c9dca5995d98e2fdc171114e63ab47c3cbd4d2`。診断版: `mb-search-diag-01`。

検索ロジック・UI・1250ms通信間隔・共有lock/state・Retry-After・User-Agent・時計停止はProductionのまま。高速化、キャッシュ変更、キャンセルボタン、新しい検索状態表示は導入しない。検証専用のコピー欄だけを検索欄の上へ追加する。計測による微小な実行負荷は生じる。

`search.js`とHTML内の観測コードは `/*MB-DIAG-BEGIN*/`〜`/*MB-DIAG-END*/` で識別する。HTMLの診断script読込は `<!--MB-DIAG-HTML-BEGIN-->`〜`<!--MB-DIAG-HTML-END-->`。これらとsearch.jsの追加version queryを取り除くとProduction原本へbyte単位で戻る。buildの公開リストに診断scriptを1件追加する。

## iPhoneでの最小操作

1. 案内された新しい固定Preview URLをSafariで開き、既存Access認証を行う。このURLを必要に応じてホーム画面へ追加する。既存Productionアイコン・保存記録・キャッシュには触れない。Previewは別originの空の保存領域であり、実データをインポートする必要はない。
2. そのPreviewをホーム画面から開き、普段のアーティスト検索を1回行う。結果またはエラーが出たら「診断結果をコピー」を1回押す。長時間待機中にもコピーできる。
3. 同じ文書内で、必要なら同一語の再検索を1回、アルバム名検索を1回だけ行い、最後にコピーする。直近5操作が1つのJSONに入る。候補選択・追加30件も各1操作として数える。

コピーしたJSONの共有は運営者の手動操作。診断機能から外部送信しない。コピー成功後の「コピーしました。」を確認する。SafariがClipboard APIを拒否した場合は旧方式のコピーへ自動fallbackし、それも失敗した場合だけテキスト欄から手動コピーする。

再読込・アプリの完全終了・OSによる文書破棄で診断情報は消えるので、その前にコピーする。バックグラウンド復帰を調べる場合は、復帰後の検索とコピーを各1回だけ行う。API負荷試験・連打・人為的な429再現はしない。別originのProduction/他Previewと同時に検索しない（origin間では通信stateを共有できない）。

## 記録と読み方

- 直近5操作、各240論理要求まで。超過/破棄数を表示データに記録する。メモリー内のみで保存APIは使用しない。
- 検索語、アーティスト名、作品名、MBID、URL、レスポンス本文、保存記録、認証情報は記録しない。ブラウザーUAとホーム画面起動かどうかはローカル診断へ含む。
- operationFinishedMs: 検索関数が終了するまで。firstResultsPaintOpportunityMs: 結果DOM作成後の2回のrequestAnimationFrameまで。実際に画面へ描かれた時刻の保証ではない。画像のload/errorは別のimages欄。
- phasesのartist-identificationはAPIや待機を含む。整列/重複排除とDOM時間は別欄。これらの包含関係に注意し、全phaseの単純合計を総時間としない。
- summaryのapiAttemptsは実fetch呼出し、retriesは2回目以降の実fetch。logicalRequestsはcache/shared要求を含む。fetchedPagesは新しく取得したページ数でcache hitとは区別する。
- queueMsは論理要求到着からqueue callbackまで。lock/interval/cooldown待ちは実際のpolling sleep時間で、予定時点の支配的な待機理由へ分類する。maxRemaining値は予定値であり、待機時間へ足さない。lockやstate確認の同期処理等はこれらの待機値へ入らない。
- 各attemptのfetchToHeadersOrFailureMsはfetch開始からheader受信または失敗まで。CORSプリフライト等を含む可能性がある。jsonBodyDecodeMsは本文受信・decode・JSON解析を含み、純粋なJSON.parse時間ではない。
- HTTP status、retry count、20秒timeout発火、許可されたエラー分類、取得offset/件数、読み取り可能なRetry-After/Dateを記録する。nullは未計測/非公開/不在の可能性があり、Retry-Afterなしと断定しない。
- 実際にwireへ送信されたUser-Agent、OPTIONSの本数/時間、TypeErrorがCORS拒否か通信障害か、TAOが公開しないDNS/TLS/サーバー処理内訳は未計測。推測で補完しない。ResourceTimingの0値を0msと解釈しない。
- CAAはMusicBrainz要求本数へ含めない。imagesは作成済み画像要素のload/error観測で、HTTP状態/再試行数/通信時間ではない。lazy画像は未完了のまま残る。
- wall/monotonic elapsedとvisibility/pagehide/pageshowを記録するが、時計stateや停止をリセットしない。旧PreviewやProductionの時計対策は移植しない。

## 検証範囲

実APIへ検索しないローカル模擬検証を行う。Productionとの結果・開始間隔・共有state比較、429/503/HTTP-date Retry-After/timeout、cache/重複/queue/複数文書/null停止、日英UI・初回30件/追加表示、コピー/拒否時fallback/再読込消去を対象とする。

Safari/iPhone実機の通信原因は、配信後に運営者がコピーする診断結果で判断する。ローカルChromium検証を実機計測と扱わない。診断機能はProductionへ組み込まない。
