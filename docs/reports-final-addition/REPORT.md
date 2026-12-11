# PR #71 最終追加改修（2026-12-11）

## 実装結果

Listening Archive の一覧直後、Backup & Restore の直前に独立したListening Reportカードを配置した。日本語見出しは「リスニングレポート」。Weekly / Monthlyの横並び・直接起動を維持し、Insights / Collection / Liveには入口を表示しない。既存InsightsのDOM・集計ロジックは変更していない。

モーダルは期間・スコア設定の直下に保存PNGを常時表示し、その後に期間全体のAlbums / ArtistsとTop Albums全件を表示する。開閉式プレビューと閲覧末尾の独立ブランド表示を撤去。PNG内のブランド・全描画デザインは不変。固定ヘッダー、共有／閉じるSVG、生成スピナー、生成中の共有無効化、長押し保存案内を維持した。

スクリーンショットは合成データのChromiumで撮影：

- [Archive末尾・レポートカード](archive-report-card.png)
- [Weekly 日本語](weekly-reading.png) / [全体](weekly-reading-full.png) / [英語](weekly-reading-en.png)
- [Monthly 日本語](monthly-reading.png) / [全体](monthly-reading-full.png) / [英語](monthly-reading-en.png)
- [生成中](generating.png) / [多数作品の末尾](many-bottom.png)
- [Weekly PNG](weekly.png) / [Monthly PNG](monthly.png) / [0件](count0.png) / [1件](count1.png) / [長い名称](long.png)

生成画像の「集計途中」はfixture clockが2026-12-06のため正常。終了後の12月7日・11日には日英UI/PNGとも表示されないことを限定検証で確認済み。

## 画像取得・描画

変更前4946106の一覧は、画面外を含む直列キューの先頭を待ってからキャッシュ画像も描画していた。今回は`reports-renderer.js:createResources()`をPNGと一覧の共通リソースプールにし、`reports.js:observeCovers()`から利用する。

1. キャッシュ命中時は`peek()`で同期取得し、取得枠を使わず次の描画フレームで描画する。
2. URL単位に取得をまとめ、利用者ごとのleaseを発行する。PNGは優先度3、画面内は2、近傍先読みは0。最大同時取得は**2**、先読みのみの実行は**最大1**。全件取得はしない。
3. IntersectionObserverの範囲は従来と同じ160px。実画面内かはstickyヘッダー下端とdialog下端で判定し、スクロールごとに優先度を更新する。Observer非対応時も同じ範囲・上限で処理する。
4. 高優先の要求が待つ場合は低優先の取得を中断して後回しにできる。近傍外に出た一覧だけのleaseを解放し、最後の利用者が離れたら中断する。PNGまたは別の画面内利用者が残る共有取得は維持する。中断は取得失敗として負のキャッシュに記録しない。
5. 期間／スコア変更・close時は旧leaseとobserver/listenerを解除。generation epochとattempt番号で古い結果の描画・共有を防ぐ。closeで一時キャッシュを解放する。

同一URLの同時利用は1要求にまとめる。ただし画面外で取り消した画像を再び要求した場合やキャッシュ追い出し後には再取得があり得る。PNG上位5枚の取得・一覧サムネイルを共用する。モーダル間・Archiveとの永続キャッシュ追加は行わない。HTTPキャッシュは従来のブラウザ管理のまま。

### 並列数の判断

2を採用。1では直列待ちが残り、2なら可視画像を進めながら先読み枠を最大1に制限できる。模擬計測で内部・ブラウザ保留要求とも最大2を確認した。3以上へ広げる実機根拠はなく採用しない。PNGの初回上位5枚は従来どおり順次読み込むため、PNG準備開始そのものを高速化したと扱わない。

### FIFO / LRUとメモリ

FIFOは挿入順が古い画像を捨てるため、直前に見返した画像でも追い出す。LRUは読み出し時に更新し、往復スクロールでの再利用を優先する。どちらもMapで管理でき、今回の小さな件数では更新負荷が小さい。最近見た画像を保持するテストに基づき**LRU**を採用した。

- デコード原画像：最大10件、幅×高さ×4の推定合計16MiB以下。巨大な1枚が上限超過なら原画像を保持せず小さなサムネイルのみ残す。
- 一覧サムネイル：168×168、最大24件、推定最大2,709,504 bytes（約2.58MiB）。表示用canvasは近傍外で解放。
- evictionでImageのsrcを消さず参照だけを外す。他のPNG/一覧利用者が保持する画像を壊さない。

これはキャッシュ内の推定RGBA容量であり、プロセス全体のメモリ上限ではない。PNG canvas、encode、表示canvas、取得中画像、ブラウザ内部キャッシュ・GPU領域は別。iPhoneのピークメモリは未計測。巨大な保存写真が多い場合は再デコードが増える可能性が残る。

## 改善前後の定量比較（模擬）

`measure_compare.py before|after`を順に1回ずつ実行。beforeは`git show 4946106:<file>`、afterは今回の作業ファイル。393×852のCloud Chromium、合成80件、250×250 PNG、同じ画像取得ルートとスクロール対象。実CAA通信・個人データなし。Playwright routeでHTTPキャッシュ無効。PNGの主表示化でスクロール座標が変わるため同じentry IDへ移動して比較した。

| 条件 | 可視画像の挿入待ち：前 | 後 | 画像要求数：前→後 |
|---|---:|---:|---:|
| 各画像250ms、移動後6枚 | 824.6〜2135.4ms | 352.2〜949.4ms | 14→13 |
| 画面外1.6秒、他50ms、高速移動後6枚 | 1676.4〜1968.2ms | 99.8〜248.5ms | 15→16 |
| 画面外1.6秒中、既存キャッシュ3枚へ戻る | 1608.8〜1610.3ms | 22.3〜24.4ms | 8→8 |
| 画面外8秒（6秒timeout）、他50ms | 6074.5〜6373.9ms | 115.8〜271.6ms | 15→17 |

要求数はPNG用5枚・初期近傍・移動後・終了時closeまでを含む。終了時の取り消しを含め、completed/canceledは順に前13/1→後11/2、14/1→14/2、8/0→8/0、13/2→14/3。4ケースとも同じURLの重複要求はなかった。並列化で初期近傍の着手が進むため、一部で要求総数が1〜2件増えた。通信量全体の削減を実証したとはしない。

改善後の内部同時実行数・ブラウザ保留画像要求は全ケース最大2。変更前の通常は1だがtimeout時はブラウザ終了通知との重なりで2。模擬サーバーのsleep処理はクライアント中断後も残るため最大3〜4となるケースがある。この値はクライアントの同時要求数と区別する。中断済み通信のリモート側処理継続はアプリで制御できない。

数値は単回の模擬計測で、iPhone、実ネットワーク、CAA redirectの改善率を保証しない。DOMへのcanvas挿入時刻と次フレームを記録しているが、iPhoneの画面発光時刻は測っていない。未挿入を待つ対象と、既に残っているcanvasを区別し、warmケースの既存表示2枚（JSONの0ms）は上記3枚の比較から除外した。

生データ：[before](before/summary.json)、[after](after/summary.json)、[比較JSON](comparison.json)。各ディレクトリのcase JSONにイベント・要求記録を保存。

## 限定検証

- `python tests/reports_browser.py`：15グループ合格。日英入口、既存Insights DOM一致、全件／PNG上位5件、設定・週月・長い名称・0〜6件・未採点・0.0・ジャケット失敗、240件スクロール、共有6経路、長押し、analytics正対照。対応する全fixtureのPNGが変更前の承認済みPNGとピクセル一致。
- `python tests/reports_resources.py`：8ケース合格。上限2、同一URL重複防止、PNG/UI両方向の片方キャンセル、可視優先、中断非キャッシュ、LRU再利用、大きな画像のbyte制限・サムネイル24件・close解放。
- `python tests/reports_lifecycle.py`：3グループ合格。取得中の期間／スコア変更、古いPNG共有防止、top5取得各1回の再利用、共有Fileとpreviewの全byte一致、user activation、close、Observer非対応時の上限。
- `python tests/reports_cover_scroll.py`：120件すべて別の合成保存画像。スクロール時の表示canvas数1/8/6/8/1、キャッシュ追い出し後の再表示、close解放。
- `python tests/reports_review.py`：日英期間境界6件、mobile/desktop固定ヘッダー2条件、元画面状態復帰、他modalのstyle維持。
- `python tests/reports_cache.py`：旧HTML/04資産をprime後に05 JS/CSSを取得。controller/renderer API4・model3の整合と、不整合時の機能内停止を確認。model URLは04のまま。
- `node --test tests/reports.test.cjs`、`python tests/static_build.py`：合格。後者は公開境界6テスト。無関係な全回帰テストは反復しない。

ログ・結果JSON・画像をこのディレクトリに同梱。これらはChromiumの模擬検証であり、Safari/WebKit実機またはAndroid受入合格ではない。

## 変更・非変更範囲

公開ファイルの変更は`index.html`、`reports.js`、`reports-renderer.js`、`reports.css`のみ。テストと本報告を追加／更新。HTMLの変更箇所はレポート入口、入口状態同期、版付きasset参照・controller guardに限定。

`reports-model.js`、利用規約、privacy、解析/MON-01、Insights JS/CSS、保存/写真/復旧モジュール、ブランド資産は4946106とbyte一致。IndexedDB・JSON backup/restore・CSV仕様、MusicBrainz通信制御を変更しない。レポート画像のURL経路、CORS anonymous/no-referrer、6秒timeout、音符fallbackを維持。新しい外部通信先・解析イベント・画像proxy・永続保存を追加していない。fixtureは全て合成。

## 配信と残確認

既存PR #71と`deploy/preview`のGit連携だけを更新対象とする。feature commitには`[CF-Pages-Skip]`を付け、Previewは同一treeを既存Preview先端の子として通常pushする。復旧基準`0cc377b3ff4d99b407fd3c1efe46d16129ecfb17`の履歴を保持する。ビルドは既存明示リストによる29ファイルのみで、tests/docsを配信しない。candidate/distとソースのSHA256・Preview commitのtree一致は別の配信記録で確認する。

Cloudflare Secretは使用せず、新規Token・設定操作なし。Access保護とProduction自動配信停止は運営者の当日確認を前提に変更しない。GitHub checkの配信成功と、Accessの実通信確認・認証後の配信byte確認を区別する。後者を通信制限で実行できない場合は未確認とする。Production/LABの現在のAPI状態も独立再照合したとはしない。

運営者のiPhone既存ホーム画面版／SafariとAndroidで、スクロール速度・往復・大量月次・長押し／OS共有から写真保存・キャンセル・復帰・ピークメモリ・旧キャッシュ更新を確認する必要がある。全件の文字DOM生成は従来どおりで、極端な件数での仮想化は今回追加しない。保存写真は当該端末での実メモリ負荷を別途評価する。PNGの初回準備時間は今回の主改善対象ではない。

main merge・Production反映・Access/Cloudflare設定変更・旧GitHub Pages変更・LAB更新削除は行わない。本Previewの実機確認を待つ。
