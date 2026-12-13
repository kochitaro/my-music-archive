# Weekly / Monthly Report 最終UIブラッシュアップ

2026-12-11。基準はPR #71の46bc27a92ddb9b0f1a0d1506c4c8d8059b49b160。閲覧UIと保存PNGを分離した今回の変更範囲だけを検証した。合成記録・自作ジャケットのみを使用し、運営者データ・個人バックアップ・実写真は使っていない。

## 変更

- 閲覧：固定ヘッダー→週月切替→期間→表示設定→Albums/Artists→縦並びTop Albums→全幅Genres→全幅Top Labels（ON時のみ）→正式ブランド。名称は全文を折り返す。色・罫線・星は既存MLAに合わせた。
- ヘッダー：共有はSVGの上向き矢印と枠、閉じるはSVGの×。ともに44×44px、日英のaria-label付き。絵文字を使わない。スクロール中も操作可能。
- 生成：開いた直後と変更時にスピナー＋「レポートを生成しています…」。生成中は読み取り表示を隠し、旧File/Object URLを解放して共有を無効化する。世代番号とAbortSignalで古い生成の採用を防ぐ。
- 共有：ヘッダーから準備済みFileをcanShare判定し、ユーザー操作内でshareを直ちに呼ぶ。キャンセル／失敗でも再操作可能。写真保存完了と断定しない。
- 保存PNG確認：末尾の小さな「保存用画像を確認」開閉欄で同じBlobを表示。非対応時は案内し、共有アイコン操作で開閉欄を開く。標準imgを長押しできる構造を維持。大きな共有ボタン、download、内容再掲、通常時の準備完了・集計説明は削除。
- 権利：閲覧末尾に第三者著作権とSNS公開の判断・責任の短い案内、既存規約へのリンクを置く。既存規約・privacyそのものは不変。

## PNGの変更を限定

1080×1350、背景・配色・文字サイズ・各領域・ジャケット列・全グラフ・正式ワードマークと右側B-4の座標は維持。唯一の描画変更は最下部mylisteningarchive.comの削除。ワードマークとB-4の一体中央揃えはそのまま。

閲覧とPNGには、1回の `MLAReportsModel.summarize` から得た同じmodelと同じ表示設定snapshotを渡す。PNG rendererが読み込んだImageを返し、閲覧の小さなCanvasサムネイルへ描画する。閲覧用にCAAを追加取得せず、重複作品でも同じImageのDOM移動による表示欠落が起きない。資源キャッシュ上限10と終了時disposeは維持する。

## 限定検証

`python tests/reports_reading.py`：13グループ合格（results.json / run.log）。

- 日英×週月×スコアON/OFF×Labels ON/OFFの16通りで、件数・作品IDと順位・名称・スコア・ジャンル比率・Labelsと表示設定を、PNGへ渡したmodelと照合。
- 同じPNG FileとプレビューBlobの全バイト一致。保存PNGを承認済みの旧16画像と画素比較し、差分はdomain表記だけのY=1300〜1340内。下部は背景色のみになり、それ以外の全画素が一致。
- 初期／変更時のスピナー、生成完了前の共有防止、保留した古いWeekly生成が新Monthlyを置換しないこと、生成中の終了を確認。
- 共有6分岐：完了・キャンセル・権限拒否・データ失敗・処理競合・非対応。模擬navigator.shareの呼出時に実Chromiumのユーザーアクティベーションが有効で、Fileが準備済みFileそのものと一致。OSの写真保存成功の証明とは分ける。
- 固定ヘッダーの座標とヒットテスト、44px領域、長い名称、320〜1280px、0件、画像失敗、設定保持、生成失敗後の再試行、IDB書込み0・元記録不変を確認。
- 画像失敗はCAAを404モックし、閲覧側も音符代替で追加要求なし。外部通信・実CAAの再調査はしていない。未知外部要求0、page error 0。

検証コードの保留関数を待つ式が関数を実行してしまう問題を修正し、最終の上記限定試験を通して再確認した。Chromiumで未対応のiOS専用CSSを実機保存合格とせず、標準imgと長押しを妨げないCSS設定の確認に留めた。

`tests/reports_cache.py`：旧unversionedおよび前版の版付きJS/CSSをcacheへprime後、新版03を読み込む検証が合格。controller/rendererはAPI v2、modelは変更しないv1。indexの接続部もv2を要求し、不整合は機能内で再読込案内を出す。変更しないmodelのURL01は維持。

既存の関連テストは削除したUI・新アイコンのselectorと許容差分へ追従したが、無関係な集計・DB・バックアップ・MON-01等の全試験は再実行していない。

## 不変範囲

results.jsonに15ファイルのバイト一致／hashを保存した：reports-model、terms、privacy、analytics、legal JS/CSS、Insights JS/CSS、archive-store、photo-store、photo-lifecycle、recovery-export、ブランドCSS・B-4・Josefin Sans。indexの変更は版付きURLとcontroller APIチェックだけ。新規解析イベント、画像proxy、外部生成サービス、DB保存、バックアップ／CSV仕様の変更なし。

## 成果物

|種類|Weekly|Monthly|
|---|---|---|
|日本語閲覧・通常viewport|[Weekly](weekly-ja-reading.png)|[Monthly](monthly-ja-reading.png)|
|日本語閲覧・全体構成|[Weekly](weekly-ja-reading-full.png)|[Monthly](monthly-ja-reading-full.png)|
|英語閲覧・通常viewport|[Weekly](weekly-en-reading.png)|[Monthly](monthly-en-reading.png)|
|保存PNG|[Weekly](weekly-ja.png)|[Monthly](monthly-ja.png)|

生成中：[日本語](generating-ja.png)／[英語](generating-en.png)。長い名称・0件・スクロール末尾も同ディレクトリ。全体構成画像のみ、撮影時にモーダルのスクロール高さ上限を解除した。実際のviewportと固定ヘッダーの検証は通常サイズで別途実施している。

画像の基準日は2026-12-06に固定しており、「集計途中」は正常な合成例。現在の利用者統計ではない。前段階の証拠画像は履歴として保持する。

## 配信・未確認

既存PRとdeploy/previewのGit連携を用いる。feature CommitはCF-Pages-Skip、配信Commitは候補と同一Treeを既存Preview先端の子として通常pushする。0cc377b3を祖先に保持し、force pushしない。Production/main/旧Pages/LAB/Access/Cloudflare設定/Tokenを変更しない。

今回UIのiPhone・Android実機保存、共有シート、長押し、動作復帰、実機cache更新は未確認。既存試作や前Previewの成功を今回UIの受入へ置き換えない。Access・配信バイトを通信制限で確認できない場合も明記する。配信Commit、固定URL、Deployment、ローカル29ファイルhashの記録は今回の配信結果で別記する。
