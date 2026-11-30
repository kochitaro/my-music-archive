# 一般公開前最終ブラッシュアップ06

指示・実施日：2026-11-30。起点main：`c90afd09892cb8ba487233e7d1e7f158d873bb47`。
ブランチ：`feat/final-polish-06`。運営者のiPhone Safari実機確認待ち。mainへマージしない。

## 変更内容

本体は `index.html` の `searchNotices` / `searchContext` / `addAlbum` / `fetchSearch` のみ。

- 通常検索開始と通信制御待機：日「検索中…」、英「Searching…」。従来の待機時の「MusicBrainz検索の通信開始を待っています…」／「Waiting for MusicBrainz search access…」を置換。
- 追加時のアーティスト情報確認は開始・待機とも日「アーティスト情報を確認中…」、英「Checking artist metadata…」。既存の開始文言を通知辞書へ移して共用コンテキストに指定する。
- 両操作の文言は言語変更時にも切り替える。新たな長時間待機メッセージは追加しない。
- 既存エラー通知（30秒上限、クールダウン、時計・ストレージ・排他利用不可、背景移行、キャンセル、一般通信失敗）は変更なし。

`search.js` は起点とバイト同一。1,250ms、Web Locks、タブ間調整、リトライ、バックオフ、クールダウン、タイムアウト、通信順序・回数・検索結果・キャンセル処理に変更なし。保存・復元・写真の各JSもバイト同一（`unchanged-sha256.json`）。その他のUI・公開設定変更なし。

試験ファイル：`tests/final_polish_06.py` を追加。`tests/transport_browser.cjs` の旧待機文言の期待値3箇所を更新。

## 検証

- `node --test tests/*.test.cjs`：197試験成功（`node-tests.log`）。モック通信で最短間隔、排他、タブ間状態、リトライ、期限上限、タイムアウト、キャンセル等の既存試験を含む。
- `python tests/static_build.py`：6試験成功（`static-tests.log`）。`node scripts/build-static.cjs` 成功（`build.log`）。
- `python tests/final_polish_06.py`：起点と変更版をChromiumの隔離コンテキストで比較。Listening/Collection × 日英 × アーティスト/アルバムの8組。アーティスト候補選択、複数リクエスト、30→60→90→105件の追加読込。両版の要求URL・順序・回数と結果を照合（`ui-traffic-comparison.json`）。待機表示・言語変更、情報確認待機、各エラー表示、該当なし、クリア後の遅延通知無効化も確認。エラーのUI確認は通知コードを注入し、実際のエラー発生と待機上限は既存通信制御試験で別途検証。
- `node tests/transport_browser.cjs chromium docs/final-polish-06/chromium-timing.json`：実時間モックHTTPの既存通信制御・ブラウザ試験（`transport-browser.log`、`chromium-timing.json`）。
- `python tests/static_distribution.py`：既存のルート・サブパス、日英、390/1280px、3領域CRUD、写真、IDB、JSON、法的ページ、404試験（`static-distribution.log`）。

MusicBrainz実通信は発生させず、ブラウザの外部HTTPSは遮断。検索APIはモックのみ。新規UI比較では通信間隔の設定や時計を変更せず、既存の間隔調整により待機を発生させた。

初回のサンドボックス内試験はプロセス・localhost制約で失敗したため、許可された環境で同じ試験を再実行した。ログは最終実行結果。

## 配信と実機確認

既存 `deploy/preview` の履歴を保持し、PRと同一treeのコミットを作成する。コミット自身のSHAを埋め込む循環を避けるため、最終HEAD/tree、Preview SHA/tree、Draft PR、固定デプロイURLは完了報告に記載する。

固定PreviewをSafariで開き、既存Access認証後にListening/Collection、日英、アーティスト/アルバム、候補選択と追加読込、追加時情報確認を確認する。通常待機中も「検索中…／Searching…」が維持されることを確認する。実通信は必要な確認に限定する。

実iPhone Safari、実端末のタブ間待機・バックグラウンド挙動、認証後Preview描画は未検証。Chromiumの自動試験はiOS実機を代替しない。Firefox/WebKitは今回未実行。検索速度の改善は対象外。Production・Access・DNS・正式URL・GitHub Pages設定を変更せず、mainマージは承認まで行わない。
