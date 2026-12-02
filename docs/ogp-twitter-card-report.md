# OGP・Twitterカード導入 検証報告

指示書作成日: 2026-12-03 / 実施時刻: 2026-12-02 22:05–22:10 UTC

## 基準と変更範囲

GitHub mainが基準Commit `2fcd789c25fa4a0fa550aab4335454f1c38e65e1` と一致することを確認し、そのCommitの素材とソースから作業した。
既存ローカルチェックアウトが古いため、別ディレクトリにGitHub連携で必要ファイルを取得した。

変更ファイル:

- `index.html`: headへOGP・Twitterメタタグ15個を追加。
- `og-image.png`: 正式素材から制作した共有画像。
- `scripts/build-static.cjs`: 明示許可リストに画像1点を追加。
- `scripts/generate-og-image.py`: ローカル正式素材だけを使う画像再制作手順。公開対象外。
- `tests/static_build.py`: 既存の公開境界テストの画像フィクスチャを追加。
- `docs/ogp-twitter-card-report.md`: 本報告。公開対象外。

## 制作画像

![制作画像](../og-image.png)

- 1200 × 630px、PNG、RGB、不透明、44,214バイト（約43.2 KiB）。
- 背景 `#11151b`、シンボル・文字 `#f0f1f3`（輪郭はアンチエイリアス）。
- mainの `B-4.svg` を画像として直接使用。パス変更・再描画なし。縦横比を維持し、高さ236pxで描画。
- mainの `josefin-sans.woff2` を直接使用。フォント内部のVersion 2.001とwght軸100–700を確認し、400（Regular）を指定。
- 文字サイズ64px、可視領域の間隔48px。上下の可視領域を一体として中央配置。
- 2倍の解像度でレンダリング後に1200 × 630pxへ縮小。600 × 315pxでも目視確認。
- 外部素材、キャッチコピー、URL、枠線、装飾なし。

再制作: `python scripts/generate-og-image.py`。Python Pillow・Playwright・`/usr/bin/chromium` が必要。画像制作時の外部通信は遮断。

## 検証結果

- `node scripts/build-static.cjs`: 成功、既存22ファイル + `og-image.png` = 23ファイル（`.nojekyll`を含む）。
- `python tests/static_build.py`: 6テスト成功。許可リスト、不要ファイルの排除、古い出力の除去、不完全な法務ファイル群、欠落依存、シンボリックリンク防止を確認。
- HTMLパーサーで15タグがhead内に各1個のみ存在することを確認。指示書の値、暫定紹介文、両方の画像代替テキストが一致。`og:image:type=image/png`も設定。
- 画像URLは両方とも `https://mylisteningarchive.com/og-image.png`。公開ビルド直下の `og-image.png` と一致。全公開ファイルの内容がソースとバイト単位で一致。
- 追加したメタタグを除くと `index.html` は基準と完全一致。ヘッダー、保存・復元・検索・Insightsおよび解析処理に変更なし。
- 取得した他の基準ファイルはGit blob SHA照合で一致。正式SVG、フォント、法務ページ、analytics.js等に変更なし。
- Twitterbot/1.0をUser-Agentとして本番トップとrobots.txtをcurlで読み取り、両方HTTP 200。トップ応答にX-Robots-Tagなし。robots.txtにTwitterbotまたはfacebookexternalhitの `/`・`/og-image.png` 取得を拒否する規則なし。追加HTMLにもクローラー拒否指定なし。
- curlはHTML取得のみ。JavaScript実行なし、Umamiへの追加通信なし。

## 未確認・作業境界

- 未公開のため、新画像の本番HTTP応答・Content-Type・Xでの実カード生成・キャッシュ更新は承認後の公開時に確認が必要。
- User-Agentを指定した取得確認は、X実クローラーのIPやCloudflareの全Bot判定を保証しない。
- 専用プレビューの構築、大規模な機能検証は実施していない。
- Cloudflare設定変更、mainへのマージ、本番反映、監視設定の操作なし。進行中の48時間監視の継続を妨げる変更なし。
- Draft PR作成後、承認待ちで停止する。
