# PR #71：Monthly/Weekly詳細連携・Yearly上段均等化

2026-12-12。基準Commit `e4675f917ac84d3dcd868f7a34ddfed815ae0901`。既存PRと既存Git連携Previewを使用し、merge・Production・LAB更新・Cloudflare/Access設定変更・Token発行は行わない。

**運営者からの確認済み報告**：基準版YearlyのiPhone実機で詳細起動・編集・保存・復帰に問題なし。これを継承するが、今回のW/M連携と新しいYearly PNGを実機合格に置き換えない。

## 詳細画面連携の共通利用

既存`MLAReports.open({getRecords, openRecord, ...})`とindexの`openReportRecord(entryId, {createArtwork})`を3種別で共有する。callback自体は以前から3つの入口へ渡されていたため、reports.jsで作品行のrole/クリック/キーボード登録と起動をYearlyに限定していた条件を外した。新しい詳細画面・編集フォーム・ボタン・routerは作らない。

対象は既存の鑑賞記録`entryId`で、indexの`operationRecord('listening',id)`による一意性/対象検証を通す。同じタイトル・artist・MusicBrainz ID・同scoreでも別記録を混同しない。未採点・0.0・score OFFの行も同じ経路。既存openView→openEdit、既存save/delete、排他保存・失敗時下書き保護をそのまま使用する。

作品行全体がタップ対象。元の縦リスト/文字組みは維持し、10px以上のpointer移動/cancelをタップと区別する。既存フォーカスstyleを再利用。modal内のTab循環にはtabindex0の作品行も含め、Tab→行、Enter/Space起動、Escape復帰ができるようにした。

## 状態保持と編集結果の反映

range/anchor/preferencesとDOM/File/URL、Yearly表示件数を同じmodal instance内で保持。詳細表示中だけreportを非表示・inertにし、mainのinertとbody固定を継続する。既存view/edit/delete確認が閉じ、保存が終了すると呼出し元へ戻す。observer/rAF/key handler/画像leaseは解放する。

旧scrollTopと可視行のentryId/見出しからの相対位置を記憶し、変更行が上位へ移動した場合は近傍の生存行を優先する。行が条件から外れれば残ったanchorかクランプした位置へ復元する。選択週/月/年・filter/scoreを初期化しない。Yearlyの追加済み件数も維持する。

indexの保存revisionが変わっていなければ、再集計・再描画・PNG再生成なしで復帰する。保存・即時アートワーク削除等でrevisionが変わった時だけ、現在のdb.listeningを同じ期間・設定で共通modelへ再集計する。

- PNG上位（W/M最大5・Yearly最大10）のID/順序/title/artist/画像source、表示中score、見出しが変われば再生成。
- PNGに掲載するAlbums/Artistsが変われば再生成。**集計値を省く例外はYearlyのfilter ON（AOTY）だけ**。W/Mはfilter ONでも集計値を載せるため、非top記録の除外/削除等による件数変更をPNGに反映するよう判定を種別対応した。Yearlyの既存判定は維持する。
- PNGに影響せず一覧だけが変われば一覧更新。メモ等、一覧にもPNGにも出ない変更はFile/URLを維持する。
- 再生成は既存invalidate→旧File/URL破棄→spinner/共有無効→新Fileとpreview確定を使用。詳細中の共有handlerも拒否する。古いPNGを保存/共有できない。

モードの適用条件、件数非表示例外、Tab対象、versionを正規化するとreports.jsは基準とbyte一致。indexはURL/API guardを正規化すると基準と全byte一致で、CRUD/詳細adapter自体の書き換えはない。

## Yearly保存PNG

1080×1512、上段を264×264pxへ均等化。264pxは幅984pxに3枚と96px gap2つで収まり、寸法の再調整は不要だった。

| 位置（10作品時） | 前の寸法 | 後の寸法 | 後のx / y |
|---|---:|---:|---|
| 1位 | 280 | 264 | 48 / 302 |
| 2位 | 256 | 264 | 408 / 302 |
| 3位 | 256 | 264 | 768 / 302 |
| 4〜6位 | 216 | 216 | 既存の横配置を維持 |
| 7〜10位 | 192 | 192 | 既存の横配置を維持 |

上段は上端302・下端566、順位baseline290・32px、作品名開始baseline596を揃える。artistは実タイトル最終行の直下、scoreは段内で整列。登録文字列、font、色、禁則、連番と掲載順を維持する。

上段最大高280→264で空く16pxを段間へ配分する。追加余白の上限を32→40へ最大8pxずつ増やした。比較例は上段の情報/段線が16px上、中段が8px上、最下段は同じ位置。実際の配分は文字の行数で変わる。共通集計・タイトル/年/Top Albums・footer/ブランドは基準と同じ。y0〜265のヘッダーとy1420以降のfooterは全画素一致。

**少数作品時の仕様解釈**：上位3均等化を優先して存在する上段を264pxとし、従来の段数・中央配置計算・空枠なし・4位以下寸法を維持する。4〜6作品時の中段256pxという既存例外も維持。少数時の拡大例外について任意確認を出したが回答未受領のため、この前提を明示して試作/実装した。少数の画像も運営者確認対象とする。

AOTYは既存296/240/212px（標準10件）と既存少数例外のまま。W/Mは1080×1350・既存全ジャケット寸法のまま。検証した同一入力で、AOTYおよびW/MのPNGは基準と全画素一致する。

## 変更資産・cache対策

実行資産は`reports.js`、`reports-renderer.js`、`index.html`。UI/rendererをAPI9・URL `20261212-reports-13`へ揃え、旧API8との混在を局所停止する。modelはAPI5/URL07、CSSは09のまま。IndexedDB・JSON設定/backup形式を変更せず、アイコン再追加も要求しない。

モデル/集計、Insights、画像プール、CSS、既存CRUD/backup/restore/CSV、MusicBrainz/CAA通信制御、外部通信先、解析/MON-01、規約/privacy、ブランド資産は変更しない。画像は同じpool/URL lease/cacheを再利用し、詳細の所有権を作ってから一覧を停止する。最大2、可視優先、先読み1/160px、LRU原画像10件/推定16MiB・thumb24件を維持。永続画像保存は追加しない。

関連テスト8ファイルを更新し、証拠は本ディレクトリへ分離。以前の証拠画像は上書きしていない。

## 限定検証（模擬確認）

Cloud Chromium、日英393/1280px、合成IDBレコード・合成ジャケットとHTTPモックのみ。実iPhone Safari/WebKit・ホーム画面版・Androidではない。

| 検証 | 結果 |
|---|---|
| W/M詳細：12グループ | Monthly/Weekly/年またぎWeekly×日英の6操作シナリオ、0件復帰/共有cold画像/300件リストを各W/Mで確認 |
| Yearly詳細：5グループ | 日英の既存全編集フロー、最後の1件除外、cold共有、1200件/追加60件の反復を確認 |
| keyboard/Archive：8条件 | 各種別と年またぎ×日英。行のTab循環・Enter/Escape、終了後のArchive既存詳細/編集/保存、1条件でYearly→Monthly→Weekly切替後の詳細起動も確認 |
| 描画：54ケース | W/M8全画素比較、Yearly/AOTY20（0/1/4/10件・過去年×filter×score）、集計桁数24、日英UI/共有2。AOTYは全画素一致、Yearly264/下段維持・整列/等間隔・禁則/件数・footerを確認 |
| Yearly acceptance：4グループ | 0〜11作品、30+30、年/設定、長文/画像失敗、共有/キャンセル |
| AOTY最終：4組合せ | 長い日英名とartist、禁則、連番・寸法・段内score・非重複/フッター |
| W/M browser：15グループ | 全PNG画素一致、Archive/Insights DOM、0〜6作品・長文・240件・共有6経路・解析正対照 |
| resources：8グループ | client観測peak2、URL共有、cancel所有権、可視優先、LRU/bytes/thumb上限とdispose |
| cache/protected | 旧JS09/renderer12→新13、controller/renderer8混在とmodel不整合で局所停止。保護19資産・画像プールbyte一致、既存indexコードの保護 |

全詳細シナリオは実際の既存UI/IDB保存経路を使用。同名/同MBID/同scoreの別IDを鑑賞日・memoで照合。未採点↔0.0、score OFF、score変更で上位5/10への新規入り、非top名称変更、artist数、鑑賞日・release除外、delete cancel/確定、画像変更を確認した。無保存/メモのみはPNG再生成0・同File/URL保持。非top release除外でtopが同じでも、W/MのPNGは件数更新のため1回再生成し、AOTYは再生成0という差も明示検証した。

年またぎ週は2025-12-29〜2026-01-04、pickerは2026-01-01のまま復帰し、release対象年2025を維持。月は過去2026-11、通常週は2026-11-30〜12-06（picker12-02）を使用し、年/期間を端末現在年へ戻さない。

score編集後のscrollはW/M/年またぎで113pxの差に収まり、変更行ではなく近傍をanchorに復帰。設定・種別・picker値を最終まで保持した。observer残留0、未取得の同URLを一覧/詳細で使うcold試験は要求1回。300件W/Mの6往復はPNG再生成0・外部要求0、Yearly1200件の10往復も同じ。単独観測のW/M往復は約234〜474ms（Playwright操作・40ms待機等を含む総時間）で、純粋なscript時間や実端末性能ではない。

resource試験は実行クライアントでも最大同時2を観測。300件のwarm試験は8px画像5種で原画像1280bytes・thumb564480bytes、cold試験は250px合成画像。実ジャケット300種の総メモリ/peakではなく、上限はsource/decoded推定値であってプロセス全体の保証ではない。

`git diff --check`、関連PythonとJS構文合格。無関係な全回帰・集計単体・CAA実通信・運営者の実データを使う検証は反復していない。

## Insightsへの将来の横展開

既存entryId/openRecord/変更revision通知を再利用できるが、Insights固有のfilter・ランキングDOM/scroll/focusを呼出し側で保持し、背景/モーダル制御と、保存後の必要な統計再描画を別途検証する必要がある。PNGのない呼出し元として、reportのsamePNG条件を流用して画面再描画を省略しないこと。今回Insightsへの結線・実装は行っていない。全体router/storeの作り替えは不要。

## 配信と残確認

既存buildの明示29ファイルだけを候補Commitから抽出しSHA256照合し、同一treeを既存deploy/previewへ通常pushする。featureはCF-Pages-Skip付き。旧Previewと復旧0cc377b3を履歴保持し、main/Production不変を確認する。最終Commit・Deployment・URLは配信後PR本文と独立した作業領域の配信記録へ記載する。

残確認：今回W/Mと新Yearly画像のiPhone Safari/既存ホーム画面版・Android実機、実font/余白/少数画像、保存共有、旧cache更新、keyboard/入力キーボード/背景復帰/scroll。上記少数時の解釈は画像確認対象。Access認証後画面・HTTP配布物hash・Cloudflare/Access設定/Production/LABポインタの独立API照合も未確認として扱う。模擬合格を実機合格へ置き換えず、merge・Production・LAB・設定変更・Token発行は行わない。

## 検証画像

合成データ。entry-40のscoreを5.0へ変更し、PNG上位へ入る操作を示す。

| 起点 | 一覧（編集前） | 既存詳細 | 編集 | 復帰 |
|---|---|---|---|---|
| Monthly | [一覧](monthly-list-before-score.png) | [詳細](monthly-detail.png) | [score編集](monthly-edit.png) | [復帰](monthly-returned.png) |
| Weekly | [一覧](weekly-list-before-score.png) | [詳細](weekly-detail.png) | [score編集](weekly-edit.png) | [復帰](weekly-returned.png) |
| 年またぎ週 | [一覧](cross-weekly-list-before-score.png) | [詳細](cross-weekly-detail.png) | [score編集](cross-weekly-edit.png) | [復帰](cross-weekly-returned.png) |

| PNG | score編集前 | 編集後 |
|---|---|---|
| Monthly | ![前](monthly-png-before-score.png) | ![後](monthly-png-after-score.png) |
| Weekly | ![前](weekly-png-before-score.png) | ![後](weekly-png-after-score.png) |

| Yearly均等化前 | Yearly均等化後 |
|---|---|
| ![前](yearly-before.png) | ![後](yearly-after.png) |

[少数1作品](aoty-count1.png) / [長文Yearly](aoty-final-off.png) / [score OFF](yearly-no-scores-after.png)。生JSON・各ログを同梱。
