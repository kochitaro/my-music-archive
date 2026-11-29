# PR #63 実機確認後のデザイン微調整

指示日・検証日：2026-11-29。既存Draft PR #63内で継続する。アプリ変更は `archive-toolbar.css` のみ。

変更前の承認済みHEADは `934ead3cdc606629ea19579e1dc6819cfbd9d90d`。変更前Previewは `5d6c6df5919f72cdbc0a66254a0fb620612601c1`、両者のtreeは `81aa5ee725ec68515ed0f0f00f111dcb85f4029e`。

最終HEAD・tree、新Preview SHA・tree・固定URLは配布資料の `delivery.json` に記載する。

## 1. 上部余白

パネル上部marginを `-20px` とし、従来縦に積んでいた20pxのハンドル帯と44pxの閉じるボタン帯を、左右に離した同じヘッダー帯へ配置した。ハンドルにはz-index:1を指定し、パネルの透明な領域に操作が遮られないようにした。

ハンドル上端→最初の行上端の距離は、filter/sort共通で **64→44 CSS px、20px縮小**。ハンドル自身の高さ・形・44pxの拡張操作領域は維持。×の見た目と44×44px領域も維持。2つの領域は横方向に離れており、矩形の交差がないことを検証した。最初の行との操作領域の交差もない。

行高・行内padding・フォント・色・値の位置・矢印・区切り線を変更していない。通常文字の行は52px。文字200％では従来と同じ折返しによる高さを保つ。パネルの最大高さ・内部スクロールも維持する。閉じた状態のバーは変更しない。

## 2. フォーカス枠

原因は、PR #63の `.toolbar-setting:focus-within` が、角丸を持たない行へ `outline:2px solid #c6e7ef;outline-offset:-2px` を指定していたこと。項目名は行左端と同じ位置から始まるため、内側のoutlineが左端の文字と干渉していた。

起点main `4f0b3427a2526332ef63fe12a0890b68f46e9da0` の `.field` は角丸9px、左右padding12px、`:focus` は2px・#9fcfdcのoutlineだった。

行のoutlineを、フォーカス時だけ生成する `::before` の角丸枠へ変更した。

```css
.toolbar-setting:focus-within::before {
  content:'';
  position:absolute;
  inset:2px -8px;
  border:2px solid #9fcfdc;
  border-radius:9px;
  pointer-events:none;
}
```

行の左右へ8px広げて、項目名と枠内側の間に6px、選択条件と枠内側の間には26pxの余白を確保。上下は行paddingを維持し、通常文字でも枠内側と文字ボックスの間は6px以上。矢印も枠から離れる。フォーカス枠は左右のパネル余白内に収まり、画面外へ出ない。区切り線はそのまま。

通常時はpseudo要素自体を作らない。フォーカスの視認性は撤去せず、Tabでselectへ移動した際・ネイティブメニュー開閉後も表示。枠はpointer-events:noneのため、既存selectの行全体でのタップ操作を遮らない。選択UI・aria・JS・記録処理の変更はない。

## 3. 検証

合成61件/領域、新規Chromium context、外部HTTPS遮断。`tests/pr63_panel_tuning.py` にて変更前CSSと変更後CSSを同一条件で比較。

- 320/393/430px × 日英 × 文字倍率1/2 × 3領域 × filter/sort = **72前後比較条件**。
- 各条件で20px縮小、行数・各行高・文字サイズ・文字色・罫線が変更前と一致。
- 通常表示、フォーカス時の2px・色・角丸9px、文字と枠の余白、長い値、横はみ出しなし。
- selectクリック/Escapeで開閉、ArrowDown/Enterで選択、解除、×、Tabによるfocus移動と枠、Escape後のopenerへのfocus復帰。
- ×とハンドルの領域非重複、各行との非重複、画面上のハンドルへのhit test、展開/収納操作。
- Node197件、静的ビルド6件。
- 既存identity/閲覧位置/再入場/stale・保存回帰：1,800記録・360合成写真の全ストア一致、全件JSON/CSV一致、設定による記録revision不変。
- 既存navigation試験：320/393px×日英。固定バーとの干渉、native CDP横スワイプ、キーボード、文字200％、フォーカス、50/+100。

既知6失敗はPR #63の初回検証で起点mainと同じ失敗を照合済み。本追補ではCSSだけの変更に対する上記の関連試験を再実行し、既知6試験を再実行したとは扱わない。

## 4. 画像と資料

393×852pxの日英・3領域・両パネルを撮影。

- `before-{ja,en}-{area}-{filter,sort}-normal.png`：変更前、通常時
- `after-*`：変更後
- `*-focus.png`：選択欄にfocusがある状態（OSのpickerそのものの画面キャプチャではない）
- `*-{area}-long.png`：長い選択条件
- `acceptance.json`：72条件の距離・行高・領域比較
- `protected-source.json`：アプリの他ファイルが承認済みHEADと一致する照合

実機iPhone Safari・VoiceOver・OS pickerの描画・実端末の文字拡大は未検証。200％はブラウザ上の文字拡大シミュレーション。認証後Previewで運営者が再確認する。

## 5. 変更範囲とPreview

通常時枠なし、左右揃え、行高、文字サイズ・文字色、罫線、×、件数、削除したsort条件、年代別グラフ、全JS・保存/復元・JSON/CSVは維持した。テストと本報告資料以外の変更は `archive-toolbar.css` の3つの宣言のみ（説明コメントを除く）。

既存 `deploy/preview` へ実装と同じtreeで反映する。mainへマージせず、Production配信ブランチ・Access・DNS・正式URL公開設定は変更しない。固定デプロイURLでAccess認証へのリダイレクトを確認し、運営者の実機確認に渡す。
