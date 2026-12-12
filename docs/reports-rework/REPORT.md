# PR #71 Listening Report 再改修

基準Commit：8d508111533e099841d52ef84120cb18a7e4ffb5。2026-12-11。Insightsを分析、Listening Reportを期間の音楽体験の振り返り、PNGを象徴的な上位作品の保存として分離した。

## 最終仕様と既存仕様からの判断

|項目|実装|
|---|---|
|入口|Listening Insightsの既存統計セクションの後ろに、独立したpanelカード。日「リスニングレポート」／英「Listening Report」。週月の横並びボタンから直接開く|
|既存Insights|JS/CSS・統計順・フィルターを変更しない。改修前のindexを使った比較用ブラウザと、listening-insightsのDOMが日英とも完全一致|
|期間・件数|完全な鑑賞日・週月の従来期間仕様を維持。Albumsは期間内の鑑賞記録件数、Artistsは既存Insights.countsと同じ重複除外。画像の5作品に絞って件数を計算しない|
|閲覧|期間内の全鑑賞記録を上限なしで縦表示。同じ作品を複数回記録した場合も従来どおり別記録。スコアOFFで選出順を変えない|
|同点|InsightsのscoreRanking（insights.js 49行以降）を直接使用。表示スコア降順、安定ソートで元の記録順を維持、競技順位（1,1,3等）。日付や名称による独自の同点キーを追加しない|
|未採点|Insightsはランキングから除外、Archiveのitems（index.html）は末尾。全件閲覧では採点済みの後に元の順で掲載し、順位を付けずスコアON時は「—」（aria-label：未評価／Unrated）。PNGはランキングに準拠して除外。0.0は採点済み|
|保存PNG|週月共通の最大5採点済み記録。上位同点が5件を超えても安定した先頭5件（上限を超えて広げない）。先頭を大きな左ジャケットと右メタデータ、残り最大4枚を均等に横配置|
|削除|レポート内のGenres・Top Labels・Labels設定・常時の著作権注意と規約リンクを削除。Insightsのジャンル・レーベルは維持|
|維持|生成スピナー・文言・生成前共有禁止・固定ヘッダーの共有／×・週月切替・期間操作・スコア設定・画像の開閉確認・同じPNG Fileの共有／長押し代替|

未採点末尾とPNG候補外は既存のArchive／Insightsを組み合わせた扱いであり、新しい未採点ランキングを導入していない。追加の運営者判断待ちにする重大な仕様不整合は見つからなかった。件数と同一作品の複数鑑賞の扱いも変更していない。

## PNGと閲覧の実装

1080×1350、背景#11151b、文字#f0f1f3、公式Josefin Sans＋右側B-4を維持。ジャンル・レーベル・ドメイン・注意書きはPNGに含めない。2件以上は先頭390px正方形、下段217px正方形で、下段の実枚数に合わせて中央へ揃える。1件は先頭を470pxへ拡大し下段を作らない。0採点件は空状態の文言だけとし、架空のジャケットを描かない。名称は測定幅・grapheme境界で折返し／省略し、先頭と下段で文字サイズを分ける。星パス・部分星・4.3以上の色分けは維持。

modelは1回の抽出からrows（全件）とtop（採点済み先頭5件）を返す。PNGと閲覧のmetricsは同じtotal/artistsを使う。PNGで読み込んだImageを先頭5件の閲覧にも再利用する。その他の閲覧ジャケットはIntersectionObserverで表示付近だけを逐次読み込み、画面外のサムネイルCanvasを解放する。従来の保存photo優先・CAA release-group/front-250 URL・CORS取得・音符代替を使い、画像proxyや新APIは追加しない。非対応時は標準imgのlazy表示にフォールバックする。

元のキャッシュ上限10と閉じる時のdisposeを維持し、キャッシュから破棄された画像へ戻った場合も再描画できる。全件表示に伴う必要な閲覧画像取得は増え得るが、新しい通信先・検索API・個人統計送信・解析イベントは追加しない。PNGは5枚だけを先に生成するので、全閲覧ジャケットの取得を待たない。

## 設定・キャッシュ・データ保護

専用localStorageキーmla-report-display-v1とversion:1を維持し、scoreだけを読む。過去のtopLabelsを無視して保存済みscoreを保ち、次の設定変更時にscoreだけを保存する。既存の記録やIndexedDBの移行・書換えはしない。JSON/CSVには新規フィールドを加えない。

今回変更する4資産は全て?v=20261211-reports-04。model/controller/rendererのAPIはv3で、indexもv3を要求する。旧資産が混在した場合はレポート機能内の再読込案内で停止し、保存データを変更しない。

## 利用規約（運営者確認対象）

既存条項との重複を避け、2か所だけを整理した。第2条の法令遵守、第4条の第三者権利尊重、第6条の侵害禁止、第8条の法令上免除できない責任、第13条の窓口は維持。過剰な免責や共有時の追加確認は設けていない。

**第4条6項：**

> 利用者は、本サービスで生成したレポート画像をSNS等で公開する際には、第三者の著作権その他の権利を尊重し、適用される法令を遵守するものとします。

> When publishing report images generated using the Service on social media or elsewhere, users must respect third parties’ copyrights and other rights and comply with applicable laws.

**第5条4項（既存の権利帰属の対象を明確化）：**

> 外部サービスから提供されるデータや画像（レポートに含まれるアルバムジャケット等）に関する権利は、それぞれの権利者に帰属します。

> Rights in data and images provided by external services, including album artwork contained in reports, belong to their respective rights holders.

privacy、規約の他条文、施行日履歴は変更しない。改定・施行日は引き続き未確定／Pendingで、正式公開時に実際の日付を日英で確定する工程を残す。以上は法的妥当性の確認完了や画像の利用許諾を意味せず、運営者による文言確認の対象。

## 検証結果

|実行|結果|
|---|---|
|node tests/reports.test.cjs|7ケース合格。期間・年越し・境界・同点・0と未採点・全件と5件・120件・旧設定保持|
|node tests/insights.test.cjs|既存24ケース合格|
|python tests/reports_browser.py|15グループ合格。日英、320/393/1280、既存統計DOM一致・入口2つ・全件/5件・切替/設定保持・0〜6・全未採点・長い名称・画像失敗・240件・共有6分岐・解析イベント追加0|
|python tests/reports_review.py|既存の日英期間境界6ケース・固定ヘッダー/閉じる/Insights DOM/scroll保持2条件合格。最下部へ移ったボタンのスクロール位置を基準に更新|
|python tests/reports_terms.py|日英×390/1280の4条件合格。4.6/5.4以外を逆変換すると前規約にバイト一致、storageアクセス0|
|python tests/reports_cache.py|旧版cache→04版とAPI不整合時の機能内停止が合格|
|python tests/reports_cover_scroll.py|120種類の合成ジャケット。スクロール位置でCanvas数5/6/8/8/5、キャッシュ入替後の先頭復帰・終了時解放が合格|
|python tests/static_build.py|既存6ケース合格。配布境界は29ファイルのまま|

共有試験はChromiumで実際のユーザーアクティベーションを観測し、navigator.shareの宛先はモック。プレビューとFileは同一PNGバイト。PNGの実描画文字の幅と座標、カードのサイズ・間隔・文字の上下関係も検査した。CAAとcollectorもモックで、未知外部要求0・page error0。保存・解析・DBの無関係な全テストは反復していない。

results.jsonにprivacy、analytics、legal JS/CSS、Insights JS/CSS、保存/写真/回収用JS、ブランド13ファイルの不変hashを保存した。既存Archive/Collection/Liveの変更はない（入口がListeningのみであることも確認）。

## 画像

- Insights：[上部](insights-top.png)／[最下部](insights-bottom.png)
- 閲覧：[Weekly](weekly-reading-full.png)／[Monthly](monthly-reading-full.png)。全体図だけ撮影時にscroll高さ上限を解除。通常viewport画像も併記。
- PNG：[Weekly](weekly.png)／[Monthly](monthly.png)／[1作品](count1.png)／[2作品](count2.png)／[0作品](count0.png)
- 生成中・長い名称・未採点・英語・スコアOFFも同ディレクトリに保存。

画像・記録は合成データ。clock固定2026-12-06なので、その日を含む週・月の「集計途中」は正常な例。

## 配信と未確認

既存PR #71と既存deploy/previewのGit連携を継続する。feature CommitはCF-Pages-Skipを使い、Preview用は候補と同一Treeの前進Commitを作る。force pushせず、元の0cc377b3と前Previewを履歴に保持する。main merge・Production・旧GitHub Pages・LAB・Access/Cloudflare設定・新規Tokenには触れない。配布29ファイルのhash、実配信Commit・Deployment・URLは別の配信記録に残す。

未確認：今回のiPhone Safari/WebKit・ホーム画面版とAndroidの実機動作、実際の共有メニュー・写真保存・長押し・端末メモリ・cache更新。Chromiumのモバイル画面サイズはSafariエンジンや実機を代替しない。既存試作の合格を今回の合格としない。Access認証と配信済みHTTPバイトは通信制限があるため、独立確認できない場合は未確認と明記する。法務文言は運営者確認、本番反映とmergeは別承認。
