# MON-01 最終差分レビュー・Preview検証準備

2026-12-09 UTC。①開発・検証ルームによるローカル実装A判定を運営者から受領した。今回の作業は差分再確認、既存条件内のWebKit実行可否確認、Previewおよび新版成果物の作成計画まで。

**追加の実装修正は不要と判断し、製品コード・ポリシー・既存テストは変更していない。commit/push、PR作成/merge、Preview/本番反映、Cloudflare設定変更、トークン発行、実Umami送信、個人データ取得変更、既存正式成果物変更は行っていない。**

## 1. 差分レビュー結果

基準mainは本体 `a24f2c4f8242d604f87f939af323b37d903efc47`、運営 `e6002f77cb0fe42712fe3fda87543f02b48abb79`。リモートAPIでも変更なしを確認。ローカルの承認済み未commit差分をそのまま保持し、reset/cleanしていない。

| 確認事項 | 結果・根拠 |
|---|---|
| analytics.jsの変更範囲 | 承認されたif文1行とコメントのみ。これらを戻すと基準ソースとバイト一致 |
| 判定位置 | 正式origin/path/ENABLEDガードと既存重複送信ガードの後、情報組立とfetchより前 |
| 7項目・通信条件・許可リスト | 既存の該当コードはバイト不変。単体22件の再実行でも保持を確認 |
| ストレージ読取 | 計測コードはgetItem('umami.disabled')だけ。非空ならreturn、未設定/空なら従来どおり |
| 外部送信・書込 | フラグを本文/URL/ヘッダーへ追加せず、計測コードに保存APIの書込・列挙なし |
| 読取例外 | 既存try/catchの内側。getter/getItem例外とも送信せず終了することをモック試験で確認 |
| 日英ポリシー | 第4条・第5条の説明が実装と一致。全文の他条文との矛盾は検出せず |
| 解析開始日 | 日本語・英語とも2026-12-02を保持 |
| 改定・施行日 | 未確定・未施行のローカルドラフト表記を保持。公開用の確定日とは扱わない |
| 他23公開ファイル | 既存正式ON ZIPとバイト一致。候補distとソースの一致も確認（.nojekyllはビルド生成の空ファイル） |
| 既存正式成果物 | 固定9点・サイズ3,213,255 bytes・10チェックサム対象の再照合成功。原本は不変 |

7項目はwebsite/hostname/url/title/referrer/language/screen。固定送信先、UTMと参照元の許可リスト、credentials=omit、no-referrer、keepalive、2500ms、再送/キューなし、同一documentの重複防止を維持している。

日英各14条を確認した。第2条の端末保存・クラウド同期なし、第3条の検索/画像通信、第6条の運営改善目的、第8条の外部処理、第9条のバックアップ/削除、第10条の保存消失、第12/13条の変更告知と、目的限定のフラグ参照は整合する。第4/5条以外の日英計24条はバイト不変。法務専門家の審査を代替する判断ではない。

フラグ以外の「保存領域を参照しない」は計測コードの制約であり、従来のアプリ自身の記録保存・表示処理を停止する変更ではない。読取例外時の解析欠測と、フラグ消失時の通常計測復帰は承認仕様どおり。

[照合結果JSON](final-diff-review.json) / [単体22件の再実行](unit-tests.txt) / [前回の全コード・ポリシー差分](../changes.patch)

## 2. WebKit追加検証

既存の全要求intercept/fetchモック試験をWebKit指定で起動したが、ページを開く前に実行ファイル不在で終了した。

- 必要ファイル：`/home/agent/.cache/ms-playwright/webkit-2336/pw_run.sh`
- Playwright dry-run表示：WebKit 26.5 / build 2336。
- 標準取得先：cdn.playwright.dev、代替playwright.download.prss.microsoft.com。
- 現環境のrestricted許可先にこれらのホストはない。インストール、別ミラー取得、ネットワーク許可追加、権限拡大は行っていない。
- **判定：WebKitは未検証。製品コードの試験失敗ではなく、実行基盤不足。** collectorへの通信は発生していない。

利用可能なWebKit実行環境が別途承認された場合は同じmock試験を再実行する。成功してもiPhone Safari実機検証の代替にはしない。前回のChromium12ケース合格は保持し、今回のWebKit結果として読み替えない。

[状態JSON](webkit-status.json) / [起動エラー記録](webkit-launch.txt)

## 3. Preview反映経路の確認

### 今回確認できたこと

GitHub APIで次を確認した。

- `deploy/preview` は存在し、先端は `5c34feea649c93f98dba50052badd4268d663adc`。
- そのCommitのCloudflare Pagesチェックはsuccess、完了日時は2026-12-01T10:46:04Z、連携Appはcloudflare-workers-and-pages。
- 成功したPreview Deploymentは `c7716665-acf1-49d7-9172-3b4287685419`。これは過去の成功記録で、MON-01の配信ではない。
- チェック結果にブランチURL `https://deploy-preview.my-listening-archive.pages.dev/` が記録されている。

運営リポジトリに保存された2026-12-03T23:43:51ZのCloudflare GET記録では、projectはmy-listening-archive、Production branchはdeploy/holding-page、production_deployments_enabled=false、Previewはcustomでincludes=[deploy/preview]、excludes=[]。Preview履歴のtriggerはgithub:pushだった。

本体の静的配信手順および既存Preview報告では、framework None、rootはリポジトリルート、build commandは`node scripts/build-static.cjs`、outputは`dist`。現在のbuild scriptも25ファイルの許可リスト方式で、docs/テスト/保存データを公開しない。

### 未確認のこと

現在のCloudflare API/管理画面での連携有効性、build設定、Preview対象、Access保護は再照会していない。Cloudflare Secretは現在の環境に存在せず、削除済みトークンの探索・復元・認証試行は行っていない。GitHub上の過去successだけで、今pushして必ず配信されるとは断定しない。

### 採用する反映経路

**既存GitHub連携が保存記録どおり有効なら、deploy/previewへの通常pushでPreview反映でき、新規Cloudflare APIトークンは不要。** mainへのmerge、PR作成、Production branch変更、GitHub Actions追加はこの経路の前提ではない。

反映が別途承認された後の具体的操作：

1. 運営者がCloudflare管理画面で、対象project、GitHub接続先、Preview対象deploy/preview、上記build/output/root、Production自動配信停止、Access保護を読み取り確認する。保存記録と異なる場合は反映を止め、勝手に設定修正しない。
2. GitHubのmainとdeploy/preview先端を再取得し、作業ツリーと既存差分を保護する。現在のPreview先端を別作業の古い値で上書きしない。
3. MON-01候補のコード・テスト・資料を承認範囲内でcommitし、そのCommit/Treeと公開25ファイルhashを固定する。このcommit操作は今回は未実施。
4. 新しい隔離作業場所で、最新deploy/preview先端を親に、承認候補と同一treeのPreview用commitを作る。branchの過去履歴を維持し、tree一致と公開ファイルの許可リストを確認する。旧Previewは古い別候補なので、単にファイル2点だけを上書きした候補と混同しない。
5. deploy/previewへ通常pushする。force pushは使わない。先端更新で拒否されたら停止して再確認する。これはpush自体がPreview配信を起動する操作であり、別承認が必要。
6. 新しいCommitのCloudflareチェックとPreview Deploymentのsuccess、environment=preview、branchとCommit、固有URLを確認する。古いsuccessや可変ブランチURLだけで新候補の反映成功としない。
7. build log、25ファイルのhash、認証を含む配信結果を確認し、固有Deployment URLで検証する。未認証時のAccessリダイレクトは認証保護の検査であり、アプリ表示合格とは分ける。認証済み確認に新APIトークンは不要で、既存の許可されたAccessログインを使う。

### トークンが必要になる条件

GitHub連携が有効な通常経路では発行不要。無効だった場合も、今回の範囲で連携を復旧・設定変更したり、直接アップロードへ自動切替したりしない。

将来、直接アップロード方式が別途選択・承認された場合に限り、対象Cloudflare accountに限定したAccount / Cloudflare Pages / Edit相当の、必要最小限・短期限トークンが候補となる。製品のトークン設定画面/API仕様で権限名・資源範囲をその時点で確認する。DNS、Zone編集、トークン管理権限は追加しない。Pages EditはPreviewだけに能力を限定できるとは限らず、本番配信能力も持ち得るため「Preview専用トークン」と説明しない。

設定をAPIで読むだけならPages Read相当で足りる場合があるが、運営者の画面確認で済むならそのためだけの新規発行も不要。発行時は正式認証方針どおり対象案件にだけ設定し、終了後失効・Secret削除を記録する。今回は何も発行していない。

[経路の出典区分・GitHubチェックJSON](preview-route.json)

## 4. 3段階の検証を混同しない計画

| 段階 | 対象・目的 | 証明できないこと |
|---|---|---|
| Preview | 実配信25点、UI、日英法務、リンク、認証、キャッシュ、合成データの機能非回帰 | 正式originでの除外判定の成立 |
| 正式originの隔離模擬 | 未設定/空/非空/例外/解除/再読込、7項目、通信条件。全要求mock/遮断 | 実iPhone固有の挙動・実配信キャッシュ |
| 本番反映後の運営者iPhone | 正式originでの設定保持、対応版表示、通常利用、可能な範囲の送信不在確認 | 観測していないネットワーク停止や無期限保持 |

### Preview

本番配信用analytics.jsをそのまま使用し、ENABLED/origin/path条件を緩和しない。Previewでは正式originガードで通常送信から停止するため、未設定でも0件になる。これを除外機能合格の根拠にしない。Previewと本番、またPreviewのブランチURLと固有URLはoriginが異なり、localStorage・IndexedDBも共有されない。

新しいPreview専用の合成データだけでListening/Collection/Live、Insights、検索・画像の既存表示、写真/JSON/CSV、法務往復を確認する。個人記録や実バックアップを移さない。外部API連携の試験方法と通信許可は別に決め、Umamiは引き続き遮断・mockする。公開出力は25点のまま、MON-01以外の未対応要望を混ぜない。

プライバシーポリシーはPreviewでは未施行ドラフトとして表示し、本番日付確定後は変更したHTML/hashも再確認する。配信キャッシュは、候補hash、初回/再読込、Cache-Control/ETag等を確認する。サイトデータ削除は行わない。古いHTMLやanalytics.jsが残る端末を、配信ファイル1回取得だけで否定しない。

### 正式originの模擬

今回の試験と同様、ナビゲーション前に全要求interceptを設定し、正式originの資源をローカル応答、fetchをstub、未知要求をabort、Service Workerをblockする。collectorへ流すcontinue処理や、本番endpointの疎通対照を入れない。ON、OFFの双方を試験し、OFFでは保存領域の読取も0件を確認する。

未設定と解除後の「送信がある」はモックでだけ確認する。WebKitが実行可能になった場合も同じ隔離条件で行う。試験用にproduction originをPreviewへ書き換える方式は採用しない。

### 本番反映後のiPhone最終確認

1. 実際に反映された候補Commit/Tree、Deployment、公開hash、法務日付の確認を先に完了する。
2. 運営者はrootを開く前に正式/privacyを直接表示し、対応版の文面とCSP・非計測状態を確認する。
3. 実証済みbookmarkletでSET OK→EXCLUDED、再読込/再起動後の保持を確認する。旧rootタブの復元・再読込に注意する。Previewで設定した値は引き継がない。
4. 改修後の実iPhoneで送信停止を試験する場合は、collectorへ届かない独立した遮断・観測条件を先に用意する。単にダッシュボードが増えない、またはフラグ表示がONだけでは停止実測としない。
5. その条件で対応版のroot表示・再読込・通常操作を確認する。条件を用意できない場合は、フラグ保持と画面確認までを記録し、実ネットワーク停止は未確認として残す。本番rootでUNSET/解除後の送信対照を行わない。
6. 検証終了時のフラグ状態は運営者の定常除外運用方針に合わせて別途記録する。今回報告済みの最終UNSETは変更していない。初期状態未確認を後から確認済みにしない。

この実機計画は将来の別承認後のもので、今回は実機操作を行っていない。実機フラグ操作の既存結果と、改修後の解析停止実測は分けて記録する。

## 5. 新版成果物・復旧資料の作成計画

今回は新しい正式パッケージ・OFF・kitを生成していない。以下を別release-idの新規成果物として作成する。アプリCommit・固定成果物Commit・本番Deploymentはそれぞれ別の識別子であり、未作成の値を埋めない。

| 成果物 | 内容・検証条件 |
|---|---|
| MON-01 ON ZIP | 承認ソースから25点、ENABLED=true、単一フラグ対応、公開hash一覧 |
| MON-01 OFFテンプレートZIP | 同じ基準ソースでENABLED=false。全送信0、ストレージ読取0。OFF法務文面と停止日未確定 |
| 新版delivery/recovery kit ZIP | 対象版の凍結ソース/bundle、ビルド・検査・配信・停止日確定処理、設定、ON/OFF manifest、試験、復旧/切戻し手順 |
| release-manifest.json | 正式source Commit/Tree、対象環境、25点bytes/hash、ON/OFF差分、実際の本番Deployment参照、日付・検証記録の出典 |
| SHA256SUMS | 原本対象のhash一覧。自己参照を避けた既存の照合階層を維持 |
| post-deployment-verification.json | 実反映後に実測したhash、Deployment、設定、観測範囲。未実施欄を0や成功で捏造しない |

これらを原本6点として、管理用artifact-manifest-v1.json、SHA256SUMS-storage-v1、security-review-v1.jsonの3点とともに、既存手順・schemaの9点構造に合わせる。新版の名称は各manifestへ一意に登録する。追加のPreview/mocking/iPhone結果は版ディレクトリ外側の検証資料またはkit内で管理し、9点専用toolingへ無断で別件数を渡さない。

候補段階の検証記録は候補資料領域でhash固定し、まだ存在しない反映後記録を正式9点の成功記録として作らない。反映後に実際のDeployment等を確定した正式一式を新規登録し、候補と最終を区別する。

### OFFと復旧の境界

- OFFテンプレートはstop_date=null、deployable=false、日英改定/施行4欄は未確定のまま。停止実施日は今回決めない。
- OFF文面は「停止中」「停止前取得データ」「計測を行う場合」の時制と、新しい除外設定説明を整合させる。OFFではorigin/ENABLEDガードが先なのでフラグを読まない。
- 実停止の別承認後だけ、新版専用の日付確定処理で当日JSTを検証し、4欄を確定した別出力を作る。解析開始日2026-12-02を保持し、原本を上書きしない。
- 旧kitは旧hash・旧政策・OGP-only範囲・旧Deploymentに固定されている。旧kitやmanifestを書換えてMON-01を通さない。新版kitの配信対象と検証条件を独立レビューする。
- **旧ON版へ復旧するとMON-01対応も失われ、保存済みumami.disabledを無視して計測する。** 送信停止が必要な場面で旧ONへの復旧を同等の代替としない。旧OFFは全体停止ゲートを持つが、新版の整合済みOFF一式とは区別する。

### ONの改定・施行日確定

1. 日程が未確定の間は現在のPending/未施行ドラフトを維持する。
2. 別承認された本番反映日に、当日のJST日付で日英の改定・施行4欄を一致させる。過去のPreview日や今回の日を本番日とみなさない。
3. 解析開始日は変更せず、本文差分と日付だけが想定範囲か確認して再ビルド・hash固定する。日付確定後のポリシーを最終承認・配信照合の対象にする。
4. 配信を延期してJST日が変わったら、その日のまま公開せず再確定・再検証する。
5. 実反映後の日時・Deploymentを記録し、計画日だけで本番反映済みとはしない。

### 正式登録手順

運営リポジトリのpublication.mdに従う。

1. 新しいrelease-idと出力先を用い、既存版を保持する。対象9点とv2管理資料を用意する。
2. 許可リスト、容量、危険path/symlink/展開上限、Secret/個人データ、入れ子ZIP、bundle全履歴を検査し、値を出さない。旧v2歴史資料22項目の再照合不能制約は引き継ぐ。
3. 原本6点と管理3点のbytes/hash、v1/v2 manifest、SHA256SUMSの対象・整合を確認し、版別領域へ新規保存する。
4. 承認後に旧stateをhistoryへ保存し、storage_state=pending_verificationとして通常commit/pushする。今回この操作は行わない。
5. リモートから新規領域へ再取得し、登録Commit/Tree、全9点、旧v1の対象、v2の10対象を照合する。失敗時は停止し、verifiedにしない。
6. 成功後だけ検証記録とstateへ固定成果物Commit/Treeを登録し、結果を別commitで保存する。共通toolingの固定Commit取得・verifyを再確認する。
7. 独立した新規セッションによる取得検証は別の結果として管理し、未実施なら未実施とする。履歴強制書換え、旧版削除、GitHub Releaseへの移行は行わない。

## 6. 残存未確認事項と停止状態

- WebKit：実行基盤不足で未検証。
- 現在のCloudflare接続/build/Preview/Access設定：運営者画面での事前再確認待ち。
- MON-01のPreview配信、認証後表示、実配信hash/キャッシュ：未実施。
- 改修後のiPhone上の解析停止の独立観測：未実施。フラグ操作の実機結果とは別。
- 本番反映日、新版ON/OFF/復旧kit、manifest/checksum、正式登録：計画提示のみ。
- フラグ消失時は通常計測へ戻る。長期保持を保証しない。

今回追加したものはreview配下の報告・ローカル検査記録だけ。既存実装と正式成果物を保持し、Preview起動につながるcommit/pushや反映へは進まず、ここで停止する。

## 主な根拠資料

- 運営procedures/publication.md、recovery.md、production-credentials.md、state/production.json。
- 運営releases/production-20261203-a24f2c4/wa-03-final-evaluation/technical-check-cloudflare-readonly.json（2026-12-03の設定記録）。
- 本体docs/static-hosting.md、docs/caa-artwork-report.md（build/output）、docs/pr63-panel-tuning/report.md（Previewの同一tree・履歴保全）。古い資料の17ファイル等の件数は当時の値で、今回の候補は25点で確認した。
- [GitHub deploy/preview先端Commit](https://github.com/kochitaro/my-music-archive/commit/5c34feea649c93f98dba50052badd4268d663adc)と当該Cloudflareチェック（2026-12-01成功）。
