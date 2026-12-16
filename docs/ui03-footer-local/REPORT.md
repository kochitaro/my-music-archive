# UI-03 配置変更：ローカル完了報告

2026-12-16。JP / EN切り替えをヘッダーから撤去し、フッターの区切り線と規約リンクの間へ中央配置した。実行コードの今回の変更は `index.html` の既存言語DOMの移動と `.language-row` の中央寄せ・余白だけ。

ローカルブランチは `ui/next-interface`、worktreeは `/workspace/mla-next-interface`、HEADは指定の `4780348773885dc260e85db84c1d157ee5f13b8c` のまま。すべて未commit。元checkout・PR #71・既存Preview・Productionは変更していない。push/配信/Cloudflare設定変更なし。

## 実装と保全

フッターの順序は、バックアップと復元 → ページ更新・先頭ボタン再表示 → 区切り線 → JP / EN → 規約リンク → 提供元 → 注意書き。操作列と先頭ボタンの既存表示条件は維持。

切り替えのスライド式背景、色、160msのアニメーション、44px操作領域、ラジオの操作・読み上げ、既存 `#ui-language` のchangeと設定保存は変更していない。切り替え行のmarginを0とし、フッターの既存8px上余白を利用した。

前回承認済みローカル版の保存済みSHA256を使い、今回のDOM移動と行CSSだけを逆変換すると前回の `index.html` と完全一致することを確認。JS・UI-01・UI-02のその他実装は不変。`mobile-navigation.js`も前回のSHA256と一致する。旧報告・旧画像は前回の検証履歴として保持し、今回のUI-03画像はこのディレクトリに分けた。

## 限定検証

`python -u tests/ui03_footer.py`：5群PASS、ブラウザページエラー0。

- 320／393／1280px × 日英 × 100／200% root文字設定の12条件で、ロゴ・シンボル・3タブ・Archive/Insightsの座標、寸法、margin、paddingが改修前の指定コミットと完全一致。
- フッター中央配置、指定順序、狭い画面での横はみ出しなし、下部操作パネルとの非重複を確認。
- フッターでのJP / EN切替、8連続変更で既存changeが8回、同一選択で追加発火なし、日英それぞれ再読込後の設定保持を確認。
- 既存翻訳（タブ・規約リンク）、矢印キー・フォーカス表示、reduced-motionの継続を確認。
- 現在の記録と写真は言語切替・再読込前後で一致。設定保存によるsettings/meta更新やpreviousスロットの生成は既存仕様として扱った。
- ビルド成功、`git diff --check`成功。UI-01・UI-02の全面再検証は行っていない。

隔離Chromium、新規ブラウザコンテキスト、専用loopback originと合成記録だけを使用。外部HTTPSは全遮断。ローカル試験サーバーは終了済み。実機Safari・ホーム画面版・VoiceOverは未確認で、後のPreview工程に残る。

初回試験では、言語保存によって初めて作られるpreviousスロットも含めた全archiveスロット比較が失敗した。既存保存挙動のため、現在の記録・全写真の一致を確認する試験に訂正した。製品コードの追加修正はしていない。初回ログ・画像は削除せず保持し、最終証拠は下記verifiedを使用する。

## 画像と根拠

| 幅 | 日本語 | 英語 |
|---|---|---|
| 393px | [ヘッダー](verified/393-ja-header.png)・[フッター](verified/393-ja-footer.png) | [ヘッダー](verified/393-en-header.png)・[フッター](verified/393-en-footer.png) |
| 320px | [ヘッダー](verified/320-ja-header.png)・[フッター](verified/320-ja-footer.png) | [ヘッダー](verified/320-en-header.png)・[フッター](verified/320-en-footer.png) |
| 1280px | [ヘッダー](verified/1280-ja-header.png)・[フッター](verified/1280-ja-footer.png) | [ヘッダー](verified/1280-en-header.png)・[フッター](verified/1280-en-footer.png) |

[最終ログ](browser-verified.log)／[座標・判定JSON](verified/results.json)／[今回だけの差分](verified/placement-only.diff)／[ビルドログ](build.log)。

配置変更を完了し、デザイン再確認に進める状態。commit・push・Preview配布・Production反映は実施していない。
