# Yearly保存PNG：タイトル・ヘッダー最終調整

2026-12-12。基準Commit `a33b640c7df0d67edeb0e982a1fc9f246bfb9b8a`。既存PR #71を継続し、合成データの限定検証と既存Git連携Preview更新のみ。merge・Production・LAB・Cloudflare/Access設定変更・Token発行は行わない。

## 実装内容（コード確認済み）

リリース年絞り込みONは`AOTY 20XX`を76pxのまま表示し、Top Albums / Releases Only / Albums / ArtistsをPNGから削除した。対象期間とIn Progressも載せない。タイトルbaseline100を維持し、最上段の画像基準yを212→176へ36px繰り上げた。

削除した見出しの空白を残さず、10作品時は上段36px・中段18pxを繰り上げ、下段とフッター位置を保持する配分とした（既存の余白配分上限に18pxを加える）。少数作品は既存の中央寄せ計算を、新しいヘッダーの高さに合わせて使う。新しい作品枠や装飾は追加しない。

OFFは`Yearly Listening Report`を48px・baseline90、その直下に選択年だけを27px・baseline132で表示。タイトル文字サイズは既存Weekly/Monthlyと同じ48px。集計値54pxを維持しbaseline198、ラベルbaseline196へ配置し、横線は150、Top Albumsは従来どおりbaseline232。AOTY・対象期間・In Progressは表示しない。本文の開始位置は維持した。

画像サイズは1080×1512（5:7）。ジャケット寸法は一切変更なし。10作品時の1位／2〜3位／4〜6位／7〜10位はOFF 280/256/216/192px、ON 312/288/240/212px。1〜10連番、作品掲載順、3/3/4構成、正方形、星の色・数値、作品名/artistの改行と禁則、段ごとの横線、正式ワードマークと右B-4を維持。

フッターの線1420・ワードマークbaseline1468・B-4 y1436も変更なし。今回の各比較画像で1420px以降の全画素一致を確認。OFFは240px以降の本文全体も基準と全画素一致。ONは最下段の位置と、各作品内部の文字/スコアの相対配置を基準と一致確認した。

## 変更ファイルと維持範囲

実行資産は以下の2ファイルだけ。

- `reports-renderer.js`：Yearlyのタイトル・ヘッダー分岐と、見出し削除に対応する縦余白の配分。
- `index.html`：rendererの読み込みURLだけを`20261212-reports-09`→`20261212-reports-10`へ更新。

UI/renderer API8は変更なし（呼出し仕様の変更なし）。`reports.js`、`reports.css`、`reports-model.js`は基準とbyte一致。Yearlyの閲覧見出し・数値・チェックボックス、30+30、既存詳細画面への遷移・復帰・編集反映、PNG再生成条件、保存共有・キャンセル処理を変更していない。画像プールも以前の基準とbyte一致し、上限2・可視優先・先読み1・LRU/容量制限を維持する。

IndexedDB、記録、backup/restore/CSV、Insights、解析/MON-01、通信先、規約/privacy、ブランド資産は変更しない。開発検証で個人記録や実CAA画像は利用していない。

関連テスト5ファイル（新規`reports_yearly_header.py`、既存`reports_aoty_final.py` / `reports_yearly.py` / `reports_cache.py` / `reports_detail_boundaries.py`）の期待値・旧rendererキャッシュ・証拠出力先を今回の仕様へ合わせた。旧報告・画像を上書きせず、今回の証拠をこのディレクトリへ分離した。

## 限定検証結果（模擬確認）

すべてCloud Chromium、HTTPモック、合成レコード・合成ジャケット。iPhone Safari/WebKit・独立Webアプリ・Androidの実機確認ではない。

| 検証 | 結果 |
|---|---|
| 新規ヘッダーテスト | 30ケース合格：W/Mのfilter×score 8通りを基準rendererと全画素比較、Yearly20通りを基準比較、日英UI/共有2条件 |
| Yearly20比較 | 当年0/1/4/10作品・過去年10作品 × filter ON/OFF × score ON/OFF。正しいタイトル/年/件数条件、日付とIn Progressなし、正方形・サイズ・連番・元順・文字組み/禁則・スコア相対位置・footerを検証 |
| 日英UI/共有 | ja393px/en1280px。閲覧の数値とTop Albums見出しは従来どおり、年/絞り込み切替、score OFF、生成中の共有拒否、最新Fileとpreview byte一致、user activation、AbortError無表示・File保持、実失敗の案内を確認 |
| 既存AOTY最終テスト | 4組合せ合格。同点連番、旧版の長音符単独行の再現と改善維持、文字の実描画境界、寸法・footer余白 |
| 既存Yearly acceptance | 4グループ合格。各作品数・30+30・年選択・設定・長文・画像失敗・共有/キャンセルを、今回のヘッダー期待値で確認 |
| 旧版cache | renderer09を古いJSとしてキャッシュした後でもrenderer10を取得。UI/CSS09・model07を維持し、読み込み・API不整合時の局所停止を確認 |
| 保護境界 | 19資産と画像プールがbyte一致。既存indexの詳細・編集・保存等は追加adapter/version URLを正規化した比較でbyte一致 |
| 差分 | `git diff --check`、renderer構文、関連Pythonのcompile合格 |

新規ヘッダーテストは対象rendererを同じモデル・フォント・合成画像で並べて実行し、PNGのRGB全画素差分を比較する。alpha差分だけでの判定は使っていない。タイトルの実測幅、文字/順位の境界、掲載IDと連番、タイトル/artistの行と相対位置も確認している。

実行したテストは以下。合格済みの集計単体・全機能回帰・CAA/写真実通信・大量記録性能は今回再実施していない。詳細画面連携を含むcontrollerとデータ経路はbyte一致の保護確認を使用した。

```
python tests/reports_yearly_header.py
MLA_REPORT_EVIDENCE_DIR=docs/reports-yearly-header python tests/reports_aoty_final.py
MLA_REPORT_EVIDENCE_DIR=docs/reports-yearly-header python tests/reports_yearly.py --acceptance-only
MLA_REPORT_CACHE_RESULT=docs/reports-yearly-header/cache-results.json python tests/reports_cache.py
MLA_REPORT_EVIDENCE_DIR=docs/reports-yearly-header python tests/reports_detail_boundaries.py
```

## 配信と未確認事項

既存手順どおり、featureは`[CF-Pages-Skip]`でcommit/pushし、同じtreeの別commitを既存deploy/previewへ通常pushする。配布29ファイルを最新CommitとSHA256照合し、main/Production branch不変、旧Previewと復旧0cc377b3の履歴保持を確認する。新しい環境・設定・Tokenは作らない。最終Commit/Deployment/固有URLは配信後のPR本文および独立した作業領域の配信記録に記載する。

未確認：実iPhone Safari/既存ホーム画面版・Androidでの画像可読性、実フォントでの改行、キャッシュ更新と写真保存/共有。Access認証後の画面・HTTP配布物hash・Cloudflareの全設定/Production/LABの現行ポインタを独立API照合したとは扱わない。通信制限で確認不能な場合も制限を維持して報告する。

新たな仕様判断事項はない。生成画像の確認・実機受入は運営者が行う。merge・本番反映は行わない。

## 生成画像

10作品全件が同点4.3の合成データ。登録文字列はそのまま描画。

- [絞り込みON：AOTY 2026](aoty-2026.png)
- [絞り込みOFF：Yearly Listening Report](yearly-listening-report-2026.png)
- [スコア非表示・ON](aoty-2026-no-scores.png)／[スコア非表示・OFF](yearly-listening-report-2026-no-scores.png)

詳細JSONと各実行ログを同梱。従来の詳細画面連携等の実装・性能証拠は[前回報告](../reports-detail-final/REPORT.md)を参照する。
