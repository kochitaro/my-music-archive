# PR #71 Yearly Report追加・完成候補

2026-12-11。基準Commit：`de6af97b83fcb8223adda868b0a38e012d62ecbb`。既存PR #71を継続し、Yearlyのデザイン・実機受入は運営者確認待ち。main merge・Production・LAB・設定変更・Token発行は行わない。

## 実装

Listening Archive末尾の独立カードの位置・見出しを維持し、入口とモーダル内の種別をWeekly / Monthly / Yearlyの3ボタンへ変更した。均等幅・横並び・1行・日英同一表記。320/393/1280pxで幅と折り返しなしを確認。既存色・角丸・縦paddingを維持し、小画面では従来入口と同じ14pxを使用する。

Yearlyの期間は1月1日〜12月31日、内部の排他的終了は翌年1月1日。既存`period/move`へyearly分岐を追加し、UTC calendar演算と端末ローカル`today()`を継承した。初期は端末の現在年、過去年は数値入力または左右矢印で選択、未来年は拒否して既存選択へ戻す。現在年はIn Progress。うるう年、年初/末、最初の西暦1年と未来拒否も単体確認済み。

Albums/Artists・同点安定順/競技順位・未採点末尾・0.0・完全な鑑賞日・リリース年絞り込みは共通modelを使用。YearlyのPNG候補だけ採点済み上位10件とし、Weekly/Monthlyは5件を維持する。複数回の鑑賞は既存どおり別記録で、同一作品の重複記録を新たに除外する仕様は追加していない。スコア非表示で選出・順序は変えない。

操作は固定ヘッダー、年選択、期間、共通設定、PNG、期間全体の数値、一覧、さらに表示の順。閲覧末尾のブランドは追加しない。既存の事前生成File、長押し代替、正常キャンセルの無表示と再共有、生成中共有無効化・旧PNG破棄を維持する。

## 段階表示

既存Archiveの`appendArchiveRange/updateArchiveMore/archiveMore.onclick`を確認した。Archiveのsnapshot/revision/group/保存状態と結び付く処理は共有せず、30件ずつのlimit、DocumentFragmentでの追加、全件後の非表示という安全な方法をレポート内で再利用した。Archive本体の段階表示は変更していない。

`reports.js:renderReading()`はYearlyだけ初期30件をDOM化し、さらに表示で30件をappendする。modelの全件ランキングや統計は先に完成しており、表示limitで集計を切らない。`observeCovers()`へ追加分だけを登録し、新しい行も既存の可視優先プールを使う。未表示の全記録の画像を登録・一斉取得しない。

表示状態はモーダル内のみ。mode/start/releaseOnlyのkeyが変われば30件へ戻す。scoreはkeyに含めず、PNG再生成後も追加済み件数を維持。閉じて開けば30件。さらに表示はFile/URL/modelとPNG生成回数を変えず、一覧だけ更新する。Weekly/Monthlyの全件表示は維持。

0/29/30/31/60/61件、30→60→残り、フィルター/年/種別変更・再起動のreset、score変更の保持を日英で確認。ランキング末尾側にあった高得点記録も全体で選出されることを単体確認した。

## AOTY画像

解像度は**1080×1350px（4:5）**。タイトルは半角1スペースの`AOTY 2026`。登録データは原文、固定文言は英語。期間、全体Albums/Artists、Top Albums（絞り込み時の英語見出し）、最大10件、既存Josefin Sansワードマークと右側B-4を掲載する。最下部のブランドを一体で中央揃えし、domain/Genres/Labels/権利注意書きは載せない。

10作品時の実寸：

| 順位の位置 | ジャケット | 文字 |
|---|---:|---|
| 上段左・1位 | 244×244px | 作品24px、artist22px、score22px |
| 上段・2〜3位 | 220×220px | 同上 |
| 中段・4〜6位 | 178×178px | 作品22px、artist20px、score21px |
| 下段・7〜10位 | 150×150px | 作品22px、artist20px、score20px |

全ジャケットを正方形cropで描画。先頭は上段左、次の2枚と下端を合わせて約11%大きくし、以後は段ごとに小さくする。順位番号のoverlayは追加していない。星の形・色閾値・端数塗りを維持。score OFFは星と数値を描かない。

作品名は最大2行、artistは1行の省略、grapheme単位のellipsisで隣の領域へ侵入させない。全文は閲覧一覧に残る。10件で作品情報を収めるため暫定寸法320/280/210/175から調整した。画像の座標・重なり・長い日本語/英語を検証したが、実機での可読性とこの寸法は運営者のデザイン最終承認対象。

少数作品：0件はNo rated albums。1件は既存の左大ジャケット470px＋右情報の配置を再利用。2〜3件は1段（320/280px）、4〜6件は2段（280/252px、196px）、7〜10件は3段。末尾の部分的な中/下段は中央に寄せ、存在しない作品枠・ダミーは作らない。スコアON/OFFと採点済み0〜11件を生成確認した。

代表PNGの容量はOFF 181,735 bytes、絞り込みON 201,454 bytes、score OFF 169,384 bytes、長文205,156 bytes。合成の抽象ジャケットでの値であり、実写真の容量予測とはしない。現行のCAA front-250や保存済み写真の取得経路は変更していない。

## 性能（模擬計測）

他のブラウザ試験と分離したCloud Chromium・393×852、合成300/1200件。Archiveを空にしてレポートの要求だけを計測し、CAA相当の250×250 PNGをrouteで25/250ms遅延させた。実CAA・実iPhone・運営者データは使用していない。単回観測で統計的なベンチマークではない。

| 記録数 | 1画像の応答 | PNG生成 | 開く〜準備完了 | 追加30件のJS | 初期画像要求 | 画面移動後の要求合計 |
|---:|---:|---:|---:|---:|---:|---:|
| 300 | 25ms | 514ms | 645.4ms | 14ms | 10 | 29 |
| 1200 | 25ms | 470ms | 617.4ms | 3ms | 10 | 29 |
| 1200 | 250ms | 2707ms | 2805.3ms | 7ms | 10 | 17 |

開く〜準備完了はPNG生成・decode・30行描画・テストtransport待ちを含む。追加30件のJSは実onclickの同期処理を計測し、画像通信/decodeは含まない。Playwright clickを含む往復は各229.5/166.2/120.8msで別記録。追加に伴うPNG再生成は0回、File/URLは同一。初期要求10件は上位10画像で、未表示の1200件を取得していない。

全ケースでジャケットのブラウザ同時保留要求・プールは最大2。PNG自体は既存どおり順次取得し、大きな写真10枚を同時保持する新処理を導入しない。参考のMonthly・5作品は同じ1200件のscore/順位と画像bytesで1350ms、要求5件。Monthly対照では鑑賞日を12月へ揃え、新しい合成URL名前空間でブラウザのデコード画像再利用を防いだ。フォント/シンボルは同じdocumentで既にロード済みのため厳密な同条件比率とせず、5→10作品の待ち時間の参考とする。

PNG完了時の250px原画像cacheは10件・2,500,000 bytes（参考5件1,250,000）、thumbは10件・1,128,960 bytes（参考5件564,480）。スクロール後も10件/推定16MiB、24thumb/2,709,504 bytesの上限を維持した。JS heapの前後snapshotは約2.7〜3.0MiB→4.6〜6.4MiB。GCタイミングに左右されるsnapshotで、peak・canvas/GPU・画像デコード・ブラウザ内部cacheを含む総メモリではない。

キャッシュ済み描画、同一URL共有、片側キャンセル、LRU/byte上限は既存resources8ケースに合格。追加のYearly生成中closeでは10枚を取り続けず、残るjob/cacheが0になることを確認した。離脱取消後の再訪や追い出し後には再取得があり得る。実端末の速度・メモリやArchive背景通信との競合は未計測。

## 検証結果と影響

- `node tests/reports.test.cjs`：13テスト合格。年次境界/全体ランキング/10件/閏年/未来拒否を追加。週月と年次の期間を5タイムゾーンで確認。
- `python tests/reports_yearly.py --acceptance-only`：3グループ合格。日英320/393/1280pxの入口/3種別、年間選択/段階表示全条件、PNG0〜11・3/3/4・長文・画像失敗・未採点/0.0/同点・共有キャンセルと再共有。
- `python tests/reports_yearly.py --performance-only`：1グループ（年間3条件＋Monthly対照）合格。結果は`yearly-performance.json`。
- `python tests/reports_browser.py`：既存15グループ合格。Weekly/Monthlyの対応する全PNG fixtureが基準Commitの画像と**全画素一致**。全件表示、スコア、共有6経路、旧結果破棄、240件、analytics正対照も維持。
- `python tests/reports_release_filter.py`：6グループ合格。既存年またぎ指定例・日英/英語PNG・設定保持/移行・連続変更とキャンセルを維持。
- `python tests/reports_resources.py`：8ケース合格。上限2、可視優先、URL重複防止、PNG/UI所有権、中断、LRUとメモリ制限。
- `python tests/reports_lifecycle.py`：Monthly/Yearly計7グループ合格。取得中の期間/score/filter変更・close・Observer非対応・Yearly初回生成中closeでの停止。上位5枚の再利用を含む。
- `python tests/reports_cover_scroll.py`：既存120種類保存画像の往復、追い出し後再表示とclose解放に合格。
- `python tests/reports_cache.py`：旧06/unversionedから07資産を取得、API不一致時の当該機能停止に合格。controller/renderer API6・model5。
- `python tests/reports_review.py`：終了済み週の進行中表示、日英固定ヘッダー、元画面復帰に合格。`python tests/static_build.py`：配布境界6テスト合格。

公開変更は`index.html`、`reports-model.js`、`reports.js`、`reports-renderer.js`、`reports.css`の5点。テスト9ファイルと本報告・画像・ログを追加/更新した。18の保護ファイルと画像取得プールは基準Commitとbyte一致（`protected-results.json`）。IndexedDB・記録・backup/restore/CSV・Insights・MusicBrainz・通信先・解析/MON-01・規約/privacy・ブランド・配布ビルド手順を変更していない。Observerへの新行登録だけを共通処理に追加し、既存の取得2/先読み1/160px/キャッシュ上限は不変。

## 画像

1. [Archiveの3ボタン](archive-three-buttons.png)
2. [Yearly閲覧・日本語](yearly-reading.png)／[英語](yearly-reading-en.png)
3. [さらに表示ボタン](yearly-show-more.png)
4. [追加30件の先頭](yearly-added-thirty.png)
5. [AOTY 10作品・絞り込みOFF](aoty-off.png)／[10作品の構図確認](aoty-ten.png)
6. [AOTY 10作品・絞り込みON](aoty-filtered.png)（全体67 Albums/3 Artists→44 Albums/2 Artists）
7. [AOTYスコア非表示](aoty-score-off.png)
8. [少数4作品](aoty-count4.png)／[8作品](aoty-count8.png)／[0作品](aoty-count0.png)／[1作品](aoty-count1.png)
9. [長い作品名・artist名・取得失敗](aoty-long.png)

画像・計測は合成データ。In Progressはfixtureの現在年2026による正常表示。過去2025は表示されないことを確認している。

## 残確認・運営者判断

AOTYの構図、244/220/178/150px、最小20px文字、長文の省略と少数作品配置は実画像による運営者最終承認を待つ。1080×1350に重なりなく収まったため、大きな解像度/比率変更は提案していない。

今回版のiPhone Safari/既存ホーム画面版・Androidで、読みやすさ、30件追加/復帰、画像保存・共有/キャンセル・設定保持、旧cache更新、ピークメモリ、Archiveとの競合を確認する。Cloud ChromiumとCDP heapを実iPhoneの受入に置き換えない。10画像のコールド準備は5画像より長くなり、全件timeoutなら6秒×10に近い待ちもあり得る。巨大な保存写真のdecode負荷は実機で未計測。

Previewは既存Git連携だけで更新し、候補tree/29ファイルをSHA256照合する。旧Previewと復旧基準0cc377b3を履歴に残し、通常pushを1回行う。配信ID/URLとAccess応答は別配信記録に保存する。設定変更・Token発行・Production/LAB操作・main mergeは行わない。Access認証後画面と配信HTTP hashを到達制限で確認できない場合、未確認と記す。Production/LABの現在ポインタとAccess全設定をAPIで独立再照合したとは扱わない。
