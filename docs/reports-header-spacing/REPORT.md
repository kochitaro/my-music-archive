# PR #71：Yearly・AOTYヘッダー余白最終調整

2026-12-12。基準Commit `5eff32b310e19618e451fe821f8ce921c84802f3`。既存PRと既存Git連携Previewを使用。今回の実装は描画座標・余白配分・AOTYヘッダー横線に限定する。

## 採用した余白配分（コード確認・合成画像で確認）

Yearlyは指定された3箇所を各10px、合計30px広げた。約35pxを固定値にはせず、長文時の段間と、タイトル上端・最下段・フッターの離隔を確認して30pxを採用した。ジャケットや文字は縮小していない。

タイトルと対象年を20px上げ、上端の余白から20pxを再利用。10作品の3段構成では、上段を10px下げ、中段を5px下げ、下段は動かさず、段間から残り10pxを再配分する。これにより、長文でも順位番号と段間線を詰めすぎず、最下段からフッターまでの余白を維持する。

| Yearly：基準座標（px） | 改修前 | 改修後 |
|---|---:|---:|
| タイトルbaseline（48px） | 90 | 70 |
| 対象年baseline（27px） | 132 | 112 |
| ヘッダー横線 | 150 | 140 |
| 集計値baseline（54px） | 198 | 198 |
| Albums/Artistsラベルbaseline（26px） | 196 | 196 |
| Top Albums baseline（32px） | 232 | 242 |
| 10作品時：1位ジャケット上端 | 292 | 302 |
| 10作品時：4〜6位 | 基準位置 | ＋5 |
| 10作品時：7〜10位 | 基準位置 | 不変 |
| フッター横線 | 1420 | 1420 |
| ワードマークbaseline / B-4のy | 1468 / 1436 | 不変 |

以下は今回のCloud Chromium、合成10 Albums / 2 Artists画像での**文字の実描画境界**から測った値。fontのbaseline差だけで余白を判定していない。

| 指定箇所の実測余白 | 改修前 | 改修後 |
|---|---:|---:|
| 対象年の文字下端→横線 | 18px | 28px |
| 横線→集計値の文字上端 | 10px | 20px |
| 集計値の文字下端→Top Albums文字上端 | 10px | 20px |

タイトル文字の上端は55→35px。文字サイズ・タイトルと年の間隔は維持し、上端が欠けないことも確認した。

Yearlyの段間線は直前段のinfoBottom+8→+4へ4px上げて、段間を5px詰めても順位番号の余白を保つ。ヘッダー追加分を含むraw座標から、従来の余白量を計算して各段へ配分する。作品・artist・星/数値は同じ行内相対位置でまとめて移動し、各段のスコア高さ・色を維持する。少数（1〜2段）は従来の中央配置を維持し、今回の比較では本文のジャケット/文字位置は不変。段間線が存在する場合だけ線を4px上げる。

## AOTYの横線

タイトル76px・baseline100、ランキングの全座標を維持し、y128へヘッダー横線を1本追加した。色`#414d5d`、太さ1.5pxはWeekly/Monthly/Yearlyと同じ`rule()`を再利用。x48〜1032はAOTY内の既存横線に揃える。

合成10作品画像では、タイトルの文字下端101→横線128に27px、横線→最上段順位番号の文字上端142に14pxを確保。Top Albums等の見出しは復活させない。AOTYは横線を追加した領域以外の全画素が基準と一致した。

## 維持範囲

1080×1512、ジャケット寸法（OFF280/256/216/192px、ON312/288/240/212px）、3/3/4、左側の1位強調、連番、作品順、タイトル/artistの行と文字サイズ、禁則、星/数値の形・色・行内位置、背景・文字色、フッター・正式ロゴは維持。全比較画像でy1420以降のフッターは全画素一致し、10作品時は最下段のジャケット・情報・スコア位置も一致した。

実行資産は`reports-renderer.js`と、renderer URLだけを`reports-10`→`reports-11`にした`index.html`の2点。API8、controller/CSS09・model07は維持する。

`reports.js`・`reports.css`・`reports-model.js`は基準とbyte一致。閲覧画面、Yearly詳細連携、編集/復帰/再集計、PNG再生成条件、画像取得/キャッシュ、保存/共有、IndexedDB、backup/restore/CSV、Insights、解析/MON-01、規約/privacy、ブランド資産は変更していない。

## 限定検証

すべて合成レコード・合成ジャケット、Cloud ChromiumとHTTPモック。実iPhone Safari/WebKit/ホーム画面版・Androidの確認ではない。実CAA通信や個人記録は使用しない。

- `reports_yearly_header.py`：30ケース合格。Weekly/Monthlyのfilter×score 8通りが基準と全画素一致。Yearly20比較（当年0/1/4/10作品・過去年10作品 × filter × score）で正しいヘッダー、各10pxの実測余白増、横線の実座標/色/太さ、全ジャケット寸法・文字サイズ・行内相対位置・連番/元順・禁則・footerを確認。日英393/1280pxで閲覧UI維持、年/設定切替、古いPNG共有防止、preview/File一致、user activation、cancel/File保持・失敗案内も確認。
- `reports_aoty_final.py`：4組合せ合格。長い日本語/英語タイトル・artist、マリアード・ベイビーの禁則、各段のスコア整列、順位/横線非重複、寸法とフッターを確認。
- `reports_yearly.py --acceptance-only`：既存4グループ合格。0〜11作品・30+30・年/設定・長文/画像失敗・共有/キャンセルを確認。
- `reports_cache.py`：旧renderer10のcacheを残して11が読み込まれることと、UI/CSS09・model07の維持、API不整合時の局所停止を確認。
- `reports_detail_boundaries.py`：保護19資産と画像プールのbyte一致、既存indexの保存等のbyte一致（既存adapter/version URLを正規化した比較）を確認。
- renderer/関連Pythonの構文、`git diff --check`合格。今回と無関係な全テスト、CAA実通信、性能調査、データ移行は反復しない。

新規テストではCanvasのfillTextだけでなくbeginPath/moveTo/lineTo/strokeも観測し、横線を描いた事実・位置・styleを確認する。順位番号と段間線は実際のglyph上端で最低7px、線と直前段のスコア下端は最低8pxを確保する条件を検証した。長文ケースでは文字の保守的なfont boxによる既存の非重複判定も合格した。

生データは`header-results.json`（改修前後の文字/カード/線座標を含む）、`aoty-final-results.json`、`yearly-results.json`、cache/protected結果と各ログ。RGB全画素比較を使用し、RGBAのalphaだけの比較には依存しない。

## 配信・残確認

候補Commitから既存buildの明示リスト29ファイルだけを抽出しSHA256照合。featureはCF-Pages-Skip付き、同一treeの別commitを既存deploy/previewへ通常pushする。旧Previewと復旧0cc377b3を履歴保持する。最終Commit/Deployment/固有URLは配信後のPR本文と独立した作業領域の配信記録に記載する。

新しい仕様判断事項はない。30px配分と比較画像は運営者の最終確認対象。実iPhone/Androidのfont metrics・余白の見え方・キャッシュ更新・保存共有、Access認証後画面/HTTP配布物hashは未確認。ここで模擬合格を実機合格へ置き換えない。通信制限・Access・Cloudflare設定を変えず、merge・Production・LAB更新・Token発行は行わない。

## 比較画像

10作品・全件同点4.3の合成データ。同一モデル/画像/フォントで基準rendererと新版を実行した。

| Yearly改修前 | Yearly改修後 |
|---|---|
| ![前](yearly-before.png) | ![後](yearly-after.png) |

| AOTY改修前 | AOTY改修後 |
|---|---|
| ![前](aoty-before.png) | ![後](aoty-after.png) |

[Yearly score OFF前](yearly-no-scores-before.png) / [後](yearly-no-scores-after.png)。[AOTY score OFF前](aoty-no-scores-before.png) / [後](aoty-no-scores-after.png)。[長文確認](aoty-final-off.png)。
