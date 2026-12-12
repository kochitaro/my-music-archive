# PR #71：Insights詳細連携・さらに表示のスクロール保持

2026-12-12。基準Commit `881c053957c9e5c05b17c2a79ab3a8b5c3fed848`。既存PR #71とGit連携Previewを継続する。merge・Production/LAB操作・Cloudflare/Access設定変更・Token発行なし。

## 実装範囲と総合判定

ListeningのInsightsスコアランキングから、行全体（ジャケット・作品名・アーティスト・スコア・順位）で既存詳細画面を開く。矢印/追加ボタン/新しい詳細画面は作らない。通常の外観を維持し、キーボード用のfocus-visible枠のみ既存色で追加。その他の統計行は操作対象にしない。

指示にある「鑑賞年／リリース年」「鑑賞記録」を根拠として、詳細連携はListeningに限定する前提を明示し、任意確認を出したが、対象を広げる回答は未受領。Collection/Liveの詳細連携は実装しない。「さらに表示」の改善は全3領域の全該当統計に適用する。Collection/Liveにも詳細連携を求める場合は対象範囲の判断が必要。

自動/模擬検証は合格。今回の改修は実iPhone Safari・既存ホーム画面版・Androidでは未確認。運営者から受領した旧版レポートの実機合格およびPNG時間20秒→17秒の許容判断は継承情報であり、今回の実機合格へ置き換えない。PNG高速化案は保留し、一切実装しない。

## ランキングデータと対象記録

`insights.js:scoreRanking`は各recordsを`{record,score}`へ変換し、採点済みだけを抽出して既存の安定降順・同点競技順位を付ける。作品名/アーティスト/MBIDによる作品集約はない。1行が1つの鑑賞記録に対応し、同一作品・同一scoreでもentryIdが違えば別行である。0.0は採点済み、未採点は既存仕様どおりInsightsランキングには載せない。

行にentryIdを保持し、名称照合を行わずcallbackへ渡す。indexの既存`operationRecord('listening',id)`で対象が一意であることを検証する。欠落/重複IDや対象不一致は既存の停止処理を通し、任意の記録を選ばない。通常データに、複数記録を集約して対象IDが曖昧になる行は見つからなかった。集計/ランキング関数は基準とbyte一致。

## 既存詳細の再利用と共通/個別責務

indexの`openInsightsRecord`が、レポートで確立済みの`openReportRecord`をそのまま呼ぶ。既存adapterの本体、openView→openEdit/save/delete、ID検証、保存排他/失敗時下書き、Escape/Tab、MutationObserverによる終了/保存完了検知は変更しない。

- 共通：対象IDの検証、既存詳細起動、保存revision検知、既存確認/編集modalの終了待ち、focus trap・observer/rAF/key handler/artwork解放。
- Insights固有：scoreのmode/year/limit・各統計の展開状態、windowスクロール、mainのinert/body固定、統計に影響するフィールドの比較と必要な統計描画。
- Listening Report固有：period/設定/追加表示/PNG Fileと再生成条件。今回こちらのコードには一切変更しない。

タップ/スクロールは既存レポートと同じ10pxのpointer移動とpointercancelで区別する。Enter/Spaceでも起動可能。同一hostの二重起動をWeakSetで防止する。

## 復帰・状態保持

各統計のmode/limit、scoreのmode/yearは既存のarea別states Mapを継続する。詳細起動で初期化しない。「さらに表示」で追加した行も同じ委譲イベントで動作する。

windowのx/yと可視ランキング行のentryId・画面内相対位置を保存する。詳細表示中はmainをinert、bodyを既存レポート同様に固定し、既存view/edit/delete-confirmを利用する。終了時に元のbody/inertを戻し、元の位置＋近傍の生存行をanchorとして復元する。編集した行が上位へ移る場合は近隣行を優先して大きなジャンプを避ける。削除/条件除外/最終1件時は生存行か自然にクランプされた位置に戻す。フォーカスはpreventScrollで戻す。

選択年の最後の記録が条件外になっても、詳細復帰では選択した年を残し、ランキング0件を表示する。欠落した年のoptionを保持する。利用者が年/modeを変更した場合は保持用印を解除し、従来の選択処理を使う。年選択は元々スコアランキング内の条件であり、Albums等の他統計を年で絞り込む仕様には変更しない。

## 編集結果と統計更新

詳細中のindex renderInsightsを抑止して、保存途中に背後のInsightsを作り直さない。既存保存/Archive処理はそのまま。共通adapterの変更通知後に、保存前後の配列順と以下のフィールドを比較する。

`entryId, id, title, artist, rating, date, release, photo, genre, label, tags`

文字列をそのまま比較し、配列は要素単位で比較する。写真や全記録をJSON化して複製/外部送信しない。閲覧・編集キャンセル・メモだけの保存ではInsights再集計/再描画なし。統計に影響する変更があれば、現在の記録配列を用いて既存全統計を再描画し、states Mapの表示設定/件数を継続する。WeakMap snapshotは新しい配列で更新され、他統計との整合性を維持する。外部変更/読み込み失敗では既存保護を維持し、古い対象へ編集を続行しない。

InsightsからPNG生成へ接続する処理はない。模擬試験では`MLAReportsRenderer.render`の呼出しは0だった。

## ジャケットと資源管理

一覧で使っている同じ`.art`要素を既存詳細へ一時的に移し、終了後に戻す。新しいURL取得や新規画像プールを追加せず、Insightsの従来のnative img方式を維持する。画像がpendingでも同じ要素を使う。詳細中に取得失敗した場合は、既存音符代替を一覧へ戻す。error監視はそのlease中だけ登録し、解放を冪等化してfinallyでも確実に除去する。

遅延1.6秒/404の合成HTTP試験では各1要求、5回追加往復で追加要求0、observer残留0、PNG生成0。Reportの最大同時2・可視優先・先読み1・URL共有・LRU/容量制限には変更なし。InsightsへReportの画像プールを新設/拡張することもしていない。

## 「さらに表示」の原因と改修

既存redrawはsectionだけを描画し直していたが、section上端が画面外のとき`Math.max(16,top)`へ見出しを移すscroll補正を行っていた。このため追加表示でも上方へ戻った。基準881c053と同条件の合成試験でscrollY726→357（-369px）を再現した。

追加表示だけ、同じ位置を維持して末尾の新規行と操作欄を更新する経路へ変更。旧ol/既存行/見出し/年select/他sectionを保持する。既存のsnapshot集計を再利用し、全体renderや再集計は発生しない。初期/追加件数・順序・ボタン文言/外観はそのまま。

横棒の尺度は従来どおり。古いrelease年を追加して可視最大値が増える場合は、既存行を残したまま既存fillの幅も新しい尺度へ更新する。1件×10年の後に20件の古い年を追加した試験で、旧棒100%→5%、新棒100%となり、行identity/scrollは保持された。月/年履歴の既存global scaleも維持する。

| 領域 | 対象となる統計 |
|---|---|
| Listening | Artists、Score Ranking、Genres/Tags/LabelsのRanking、Listening datesの月/年、Release yearsの年 |
| Collection | 上記と対応する購入統計、Stores/FormatsのRanking |
| Live | Artists、Score Ranking、VenuesのRanking |

円グラフ、年代別、公演月/年の既存グラフ等に存在しない「さらに表示」は追加しない。折りたたむ/種別/年変更の既存操作は部分描画を継続する。

## 限定検証（合成・Linux Chromium）

| 検証 | 結果 |
|---|---|
| 詳細・編集・復帰 | 日本語393px/英語1280pxで実既存UI→IDB保存経路。重複作品、score更新、同点、0.0/未採点、名称/artist、鑑賞日/release条件外、画像、削除/キャンセル、45件保持、memo最適化を確認 |
| 補完環境 | 日本語1280px/英語393pxでも詳細・閲覧/score保存・復帰・release年/30件保持を確認 |
| 最後の年一致記録 | date/releaseそれぞれ条件外へ編集。選択2026を保持して0行、全記録数1は維持 |
| 多数記録 | 1200件・45行展開・10往復。追加集計0/再描画0/PNG0/外部要求0/observer残留0。往復約194〜541ms（Playwright操作/60ms待機込み、純CPU/実機計測ではない） |
| 全「さらに表示」 | 主表76条件（19種類×日英×393/1280px）、252押下。scrollずれ最大0px、既存行/他section/選択保持、集計/全体render0。追加で年別履歴・release modeの最終ページも確認 |
| 棒尺度 | Listening/Collectionのrelease年の偏りを追加し、従来の比率と行/scroll保持を確認 |
| 遅い/失敗画像 | 実img要素の共有、各1要求、5往復の追加要求0、失敗音符の復帰を確認 |
| Report詳細回帰 | 既存testのW/M/年またぎ12グループ、Yearly5グループ合格。Yearly60件保持、PNG更新/保持、画像共有、旧共有防止を維持 |
| Report閲覧/共有 | browser15グループ合格。6共有結果・キャンセルFile保持・user activation・長押し代替・既存Archive/Insights・解析正対照を確認 |
| PNG画素比較 | Weekly/Monthly×filter×score、Yearly/AOTY×scoreの12条件。基準881c053とRGBA全byte・trace一致 |
| PNG時間 | 同条件12試行の中央値230.3→208.6ms。合成data URI/ローカル資産のCloud計測。今回のPNG処理はbyte不変で、実回線/実iPhone17秒の検証ではない。高速化したとは判定しない |
| 既存統計 | insights/reportsのNode37 tests合格。純粋な統計/ランキング処理byte一致 |
| Layout/Live既存回帰 | 設定順序/非表示/競合/Quota/復元/JSON schema/プロセス再起動、0.0/作成削除、Live 55年/2105件の月仮想描画と既存編集を確認 |
| Cache | 旧unversioned/04をprimeし、05のJS/CSS＋VIEW_VERSION1を確認。不整合を局所停止。Report資産は変更なし |
| 保護境界 | Report runtime/pool/model/CSS、storage、backup/CSV、解析/MON-01、通信・brand/legal等20ファイルbyte一致。indexの既存CRUD/report adapterは統合箇所以外byte一致 |
| 構文/差分 | JS・index inline2script・関連Python・git diff --check合格 |

テスト初期の失敗は、合成fixtureの表示順位/0.0表記/最後の未採点設定、比較用旧rendererに存在しない計測変数、旧テストが参照したローカルcommit欠落、Insightsを変更禁止としていた旧保護assert等を修正して解消した。既存layout比較は利用可能な承認基準881c053へ更新し、旧renderer比較時のみAPI guard用のテストshimを付けた。正式guardを弱めていない。RGBA比較はalphaだけを見る誤判定を避け、全byteで検証する。

## Cache・変更ファイル

実行資産は`index.html`・`insights.js`・`insights.css`の3ファイルのみ。JS/CSSを`20261212-insights-05`へ版更新。新indexは`MLAInsights.VIEW_VERSION===1`を確認する。旧indexが残る場合の新機能反映は通常reloadを要する可能性があり、実機cache更新は運営者確認待ち。アイコン再追加や全cache基盤再設計なし。

関連テスト：insights_detail_support/details/detail_cross/artwork/capture/paging/paging_comparison/paging_scale/reports_regressionの追加、insights_asset_cache/layout・reports_browser/detail_boundariesの更新。証拠/画像は本ディレクトリ。以前の証拠は上書きしない。buildは既存の明示29ファイル境界を利用し、試験/画像/報告書を公開しない。

## 未確認事項・仕様判断

- 今回のiPhone Safari/既存ホーム画面版・Androidのタップ/スクロール/フォーカス/背景固定/実保存/旧cache更新。模擬を実機合格に置き換えない。
- 詳細連携のListening限定という対象範囲。Collection/Live拡大は今回行っていない。
- 認証後Preview HTTP本文/資産SHA、Cloudflare/Access設定・Production/LABポインタの独立API照合。Git refsと配信checkの確認結果は配信後PR本文・別作業領域へ記載する。
- 実機のメモリ/通信・実フォント等の差、数千行をすべて展開した極端なケース。既存件数/通信制御を変更しない。

merge・Production/LAB・設定変更・Token発行は行わず、運営者の実機確認を待つ。

## 検証画像

| 内容 | 画像 |
|---|---|
| Insightsランキング | [画面](insights-ranking.png) |
| 既存詳細 | [画面](insights-detail.png) |
| score編集 | [画面](insights-edit.png) |
| 元の位置への復帰 | [画面](insights-returned.png) |
| score変更前/後 | [前](insights-score-before-full.png) / [後](insights-score-after-full.png) |
| 鑑賞年/release年の保持 | [鑑賞年](insights-listening-year-preserved.png) / [release年](insights-release-year-preserved.png) |
