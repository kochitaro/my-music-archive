# MLA 次期UI：ローカル実装・限定検証

2026-12-16。判定：ローカル実装と対象範囲の確認を完了。運営者によるデザイン確認後、別途承認されるPreview実機確認工程へ進める状態。今回は配信していない。

## 環境と権限

- worktree：`/workspace/mla-next-interface`、ローカルブランチ：`ui/next-interface`。
- HEAD／分岐元：`4780348773885dc260e85db84c1d157ee5f13b8c`。変更はすべて未commit。
- 元checkout `/workspace/my-music-archive` は `fdbefae6f92bdb71d3008047d1949523940e47ec` のまま、作業ツリーもclean。
- 指定SHAだけをfetchし、既存checkoutのcheckout/resetや既存ブランチの移動はしていない。
- 試験ごとに別のloopback originとChromiumの新規ブラウザコンテキストを使用。前後比較は別origin。個人データ・既存ブラウザプロファイルは使用せず、合成6記録と生成PNGのみ。外部HTTPSは全遮断。試験HTTPサーバーは終了済み。
- PR #71、GitHubブランチ、Preview、LAB、Production、Cloudflare、Accessに対する書き込みなし。commit/push/PR操作/Token発行/外部依存の導入なし。リモート配信状態の再監査は行っていない。

## ファイル

実行資産：`index.html`、`mobile-navigation.js`のみ。

追加試験：`tests/next_interface.py`、`tests/next_interface_safety.py`。

新規証拠：このディレクトリの報告、ログ、JSON、画像。既存検証資料は変更していない。`dist/`は既存ビルド方式によるローカル生成物（Git管理対象外）。配布29ファイルを維持。

## 実装

### UI-01

カードをネイティブdetails/summaryに変更。初期閉・再読込後閉、見出し行全体で開閉。日英切替では状態維持。見出し以外の既存操作・注意書き・説明・復元前回収・結果表示を内側に収納した。既存ID、ファイル形式、入出力イベント、安全機構を維持。

閉状態の内部要素はネイティブの非表示動作でフォーカス対象外。JSON読み込みの既存labelにもEnter/Space操作を追加。矢印の160ms遷移と開く際の120msの小さなopacity変化を独自実装し、内容操作を待たせない。閉操作は即時で、連続操作時には既存の追加フェードを取消す。高さの重いアニメーションは追加していない。

通常の初期閉状態の例外として、保存領域読込失敗、復元失敗、中断復元の通知時にはカードを自動展開。回収可能なら内側の復元前回収も展開する。元の上部警告も維持。通知の同一状態を言語切替するだけでは再展開せず、利用者が閉じた状態を保持する。

### UI-02

ページ操作の折りたたみを廃止。更新と先頭ボタン再表示を小さなSVGとテキストの操作列にした。次に区切り線、中央の規約リンク、提供元リンク、既存注意書きの順に配置。提供元は英語「Data & Artwork:」、日本語「データ・画像：」。MusicBrainzとCAAの既存リンク先を維持。法的本文・日付は不変。

先頭ボタン再表示は従来どおり400px以上などの表示条件を満たすときだけ現れる。永続設定や常時表示へは変更していない。更新保護、先頭ボタンの3秒自動非表示・フォーカス例外・再表示・移動処理、Pull/Swipeはバイト一致。

### UI-03

中央ロゴと3タブ列の間に、右寄せのJP / ENラジオグループを配置。表示背景は既存の淡いブルー、44pxの各操作領域に対して視覚面を低く抑えた。ロゴ・3タブのHTMLと左右位置・幅・高さ、Archive/Insightsの中央位置は維持。上部にcompactな操作行を追加し、ロゴ下の既存余白を一部活用。

選択背景を160msで移動。実際の言語変更・翻訳・保存は即時。既存のhidden select `#ui-language` を基準に、変化した場合だけ既存changeを1回発火。既存各種リスナーと保存経路を維持。ネイティブラジオのTab/矢印キー、選択読み上げ、focus-visibleを利用。

`mobile-navigation.js`の変更はアイコンを消さずにテキスト子要素を更新する表示連携2箇所だけ。旧HTMLとのfallbackを設け、新HTMLでは版付きURL `20261216-next-ui-01` で読み込む。

## 設計参考

[apple-design](https://github.com/emilkowalski/skills/blob/main/skills/apple-design/SKILL.md)の即時反応、連続性、入力をロックしない遷移、アクセシビリティ、軽量性を改修部分だけに反映。原文・コードを転載せず独自実装。外部springやblurは追加していない。`prefers-reduced-motion`では今回追加した移動・フェードを省略する。既存デザイン・アクセント色・カード・フォントを優先した。

## 前後画像

通常の合成データ状態。元画像を機械的に並べた比較画像（左から変更前→変更後、フッターは閉→展開）。通常の操作列の2番目が非表示の画像は、既存のスクロール条件を満たしていないため。

| 対象 | 日本語 | English |
|---|---|---|
| ヘッダー前後 | [比較](screenshots-final/compare-ja-header.png) | [比較](screenshots-final/compare-en-header.png) |
| フッター前後・開閉 | [比較](screenshots-final/compare-ja-footer.png) | [比較](screenshots-final/compare-en-footer.png) |
| 変更後ヘッダー393px | [通常](screenshots-final/after-393-ja-header.png) | [通常](screenshots-final/after-393-en-header.png) |
| 変更後フッター393px | [閉](screenshots-final/after-393-ja-footer-closed.png)・[展開](screenshots-final/after-393-ja-footer-open.png) | [閉](screenshots-final/after-393-en-footer-closed.png)・[展開](screenshots-final/after-393-en-footer-open.png) |
| PCフッター1280px | [閉](screenshots-final/after-1280-ja-footer-closed.png)・[展開](screenshots-final/after-1280-ja-footer-open.png) | [閉](screenshots-final/after-1280-en-footer-closed.png)・[展開](screenshots-final/after-1280-en-footer-open.png) |

320px画像も同フォルダに保存。[復元失敗の通知](screenshots-final/restore-failure-notice.png)・[回収操作の展開](screenshots-final/restore-failure-recovery.png)。画像はLinux Chromiumであり、実機Safariの証拠ではない。

## 最終検証

- `python -u tests/next_interface.py`：10群PASS。開閉・再読込、言語切替の状態保持、12連続切替=12change、同一選択は追加イベント0、矢印キー、保存言語・翻訳、合成写真付きJSON往復、CSV6記録、取消・不正JSONの全ストア保全、復元後回収、中断復元・失敗通知、更新・編集時保護、先頭ボタン、reduced-motion、focus-visible、旧ロゴ／タブ比較。
- 表示24条件（320/393/1280px × 日英 × 100/200%のroot文字設定 × 閉/展開）。横はみ出しなし、中央位置維持、フッターが下部操作パネルより上に収まることを確認。
- `python -u tests/next_interface_safety.py`：4群PASS。実際の設定保存のロック取得を試験内で保留し、処理中更新保護を確認。容量不足での復元失敗は全ストア不変で通知・回収を表示。新navigationと旧HTMLの互換性を確認。
- 既存`python tests/static_build.py`：6/6 PASS。
- 既存`node --test tests/recovery_export.test.cjs`：1/1 PASS。
- 追加したブラウザ試験はすべてページエラー0。inline JSとnavigation JSの構文、`git diff --check`は成功。
- 29配布ファイルのうち今回の2ファイル以外の26資産を基準SHAとバイト照合（`.nojekyll`を除外）。保存・写真・検索・MON-01・Report・Insights・規約本文・下部操作パネルは不変。

最終根拠：[browser-final.log](browser-final.log)、[results.json](results.json)、[safety-verified.log](safety-verified.log)、[safety-results.json](safety-results.json)、[static-build-final.log](static-build-final.log)、[recovery-export.log](recovery-export.log)、[preservation.json](preservation.json)。

途中試行も保持。sandbox内のHTTP起動不可は権限付きローカル試験で解消。初期試行では復元失敗時の内側回収展開を修正した。障害注入がpreviousスロットまで対象にした試験条件、navigation完了待機、キーボードmodality、凍結された保存APIの置換とPlaywrightの関数評価に関する補助試験の待機は試験側で訂正した。途中ログは最終合格の根拠にはしていない。

## 未確認・次工程

iPhone Safari／ホーム画面版、VoiceOver実音声、実セーフエリアとタップの感触は未確認で、承認後のPreview工程に分離する。Linux WebKitや全316項目の再検証は行っていない。実機でネイティブdetails・ラジオの読み上げ、44px操作領域、背景移動、フッターと下部操作パネルを確認する。実データは不要。

現在はローカルのみの未commit変更であり、Previewに出すには別途commit/push/配信先の承認と作業が必要。PR #71の既存Previewやaliasを共用しない。
