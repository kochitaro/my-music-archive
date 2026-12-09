# MON-01 Preview反映前確認 — 停止報告

確認日：2026-12-09 UTC。運営者から最終レビュー・Preview準備のA判定を受領した。

**作業開始前の現在設定確認を完了できないため、指示2「必要な設定を確認できない場合は、推測でpushせず停止」に従い、Git書込み・PR・Preview反映より前で停止した。**

## 今回確認した現在の状態

GitHub APIによる現在値：

| 対象 | Commit SHA |
|---|---|
| 本体main | a24f2c4f8242d604f87f939af323b37d903efc47 |
| 運営main | e6002f77cb0fe42712fe3fda87543f02b48abb79 |
| deploy/preview | 5c34feea649c93f98dba50052badd4268d663adc |
| deploy/holding-page | 3cfb40b0a4a52f652b0873b326fcc7cde88d8222 |

本体のローカルHEADは正式mainと一致し、基準Treeは `d8cecf672a59ecbe153d0432759d3b73cacb9ceb`。MON-01の承認済み未commit差分は保持している。このTreeは基準mainのTreeであり、未commit候補のTreeとして扱わない。新しい作業ブランチCommit/Treeは未作成。

運営リポジトリはHEAD一致・clean。Cloudflareの本番操作用Secret、outbound identityはいずれも現在の環境にない。削除済みトークンを探索・復元していない。

## 現在確認できない事項

| 必須確認 | 保存記録 | 今回の現在値確認 |
|---|---|---|
| PagesとGitHubの接続先・連携有効性 | 過去のgithub:push成功あり | 未確認 |
| Preview対象branch | deploy/previewだけをinclude | 未確認 |
| build/output/root | node scripts/build-static.cjs / dist / repo rootという手順記録 | 未確認 |
| PreviewのAccess保護 | 保護・未認証リダイレクトを確認する運用記録 | 未確認 |
| Production branch | deploy/holding-page | 未確認 |
| Production自動反映無効 | production_deployments_enabled=false | 未確認 |
| 現在の本番Deployment | 70d8a76a-41df-4d7b-a5bf-2ffe5427c64f | 未確認 |

上記Cloudflare設定の読取記録は2026-12-03T23:43:51Z。本番Deploymentは現行運営stateの記録。GitHub上のdeploy/holding-page先端と本番DeploymentのアプリCommitは別であり、branchのSHAだけから現在の本番を推定しない。

過去のPreview成功は2026-12-01、Deployment `c7716665-acf1-49d7-9172-3b4287685419`、Commit `5c34feea649c93f98dba50052badd4268d663adc`。MON-01の配信ではない。

## 確認できなかった理由と実行境界

- Cloudflare APIの宛先自体は既存通信許可に含まれるが、利用できるCloudflare認証情報がない。
- Cloudflare管理画面へのブラウザ読取も検討したが、このチャットにはブラウザ操作ツールがない。デスクトップ関連のプログラムがインストールされていることだけを、認証済み画面を読める証拠にしない。
- dash.cloudflare.comは現在の通信許可先に含まれない。追加許可は求めず、別経路を使って取得していない。
- 既存Previewに未認証HEADを通常の通信経路で試みたが、環境proxyへの接続が失敗した。AccessのHTTPステータスまで到達していないため、保護あり／なしのどちらも実測したとは扱わない。
- 通信設定変更、権限拡大、新規トークン発行、ブラウザ機能の有効化、制限を避ける接続は行っていない。

既存GitHub連携が記録どおり有効なら新Cloudflareトークンは不要だが、現時点でその条件は満たしたと認定できない。推測でfeature branchやdeploy/previewへpushせず、PRも作成していない。

## 運営者による確認手順（変更・保存操作なし）

運営者自身の通常ブラウザで実施する。画面名はCloudflare UIの版により異なる。APIトークンや認証コード、Access Cookie等を取得・共有する必要はない。

1. Cloudflareへログインし、Workers & Pagesから **my-listening-archive** を開く。正式サイトのprojectであることを確認する。
2. Git連携設定を表示し、接続先が **kochitaro/my-music-archive**、連携が有効であることを確認する。変更・再接続ボタンは操作しない。
3. Build設定を表示し、framework **None**、build command **node scripts/build-static.cjs**、output **dist**、root **リポジトリルート**を確認する。環境変数の値は共有しない。
4. Branch controlsを表示し、Previewがcustomで **deploy/preview** を対象にしていること、対象を妨げるexcludeがないことを確認する。
5. Production branchが **deploy/holding-page**、Productionの自動デプロイが **無効** であることを確認する。画面上の語句と確認時刻を記録する。
6. Deploymentsで現在の **Production** を開き、Deployment ID・対応Commit・状態を記録する。保存記録はID **70d8a76a-41df-4d7b-a5bf-2ffe5427c64f**、Commit **a24f2c4f8242d604f87f939af323b37d903efc47**。違っていても戻す操作はせず、その現在値を報告する。
7. PagesのPreview Access設定とZero Trustの対応Access applicationを表示し、PreviewのブランチURL・固有Deployment URLを保護する対象範囲、認証要求、意図しないBypassがないことを確認する。設定を保存・変更しない。
8. 別の未認証ブラウザ／プライベートウインドウで、既存ブランチURLと既存の固有Preview URLを開き、アプリ本文より先にAccessログインを要求されることを確認する。本番rootは開かない。既存Cookieでログイン済みの通常画面だけを保護確認の根拠にしない。
9. 確認時刻（JST等のtimezone付き）と次の確認票を記録する。Cloudflare設定が記録と異なる場合は変更せず、その内容を報告する。

確認票：

```text
確認日時・timezone：
Pages project：
GitHub接続先／有効性：
Build command／output／root／framework：
Preview対象と除外branch：
Production branch：
Production自動デプロイ：
現在のProduction Deployment ID／Commit／状態：
Preview Accessの対象範囲・認証要求・Bypass有無：
未認証ブランチURLでの結果：
未認証の既存固有Preview URLでの結果：
設定変更をしていないこと：
```

既存ブランチURL：`https://deploy-preview.my-listening-archive.pages.dev/`

既存の固有URL：`https://c7716665.my-listening-archive.pages.dev/`

これらはMON-01候補のURLではない。特に固有URLにアプリが表示できない場合も、別のURLへ推測で置き換えず、結果をそのまま記録する。

## 条件確認後の次工程（今回は未実施）

確認結果を保存し、実行直前にもGitHubのmainとdeploy/preview先端が想定と一致するか照合する。新しい本番Deploymentが見つかった場合は、その基準で影響を再評価してから進める。

1. MON-01だけを含む正式main基準の作業ブランチへcommit・通常pushする。日付は未確定・未施行のままとする。
2. 未mergeのPRを作成し、22件単体・12ケースChromium結果、WebKit未実施、公開差分2点、日付・復旧上の残件を説明する。
3. 最新deploy/previewを親に、承認候補と同一treeのPreview commitを作り、履歴を保持した通常pushで既存GitHub連携を起動する。force pushやmain mergeをしない。
4. 新しいCloudflare check、environment=preview、branch/Commit、Deployment ID・固有URL・Access保護を確認する。過去の成功を新候補の結果に使わない。
5. 配信25点・候補hash、analytics.js、日英ポリシー、主要機能・UI、非正式originでの解析停止を検証する。個人データを移さず、合成データだけを使う。
6. 正式originの模擬では全通信mockで未設定・除外・解除・例外を確認する。Previewの送信0件だけで除外合格としない。送信条件を緩和しない。

本番反映・日付確定・新正式ON/OFF/復旧キット登録は別工程のまま。旧成果物は保持する。

## iPhone手順の準備（新MON-01 Preview配信後に実施）

次の手順には、まだ発行されていない **新MON-01固有Preview URL** を使う。上記旧URLでは新候補の合格判定をしない。

| 順番 | 一操作 | 期待結果 |
|---|---|---|
| 1 | 新固有URLを未認証のSafariで開く | Access認証が先に要求される |
| 2 | 通常の許可されたAccessログインを完了する | 候補MLAが表示される |
| 3 | 表示URLが新固有Preview originであることを確認する | 正式originではない |
| 4 | Listeningを開く | 個人記録を移していない空の状態。既存Preview記録があれば削除せず別に記録 |
| 5 | Collectionへ切り替える | 正常表示 |
| 6 | Liveへ切り替える | 正常表示 |
| 7 | Insightsを開く | 空データ相当の正常表示 |
| 8 | 言語を日本語へ切り替える | 表示崩れなし |
| 9 | プライバシーポリシーを開く | 第4/5条に除外フラグ説明、改定・施行日は未確定・未施行、解析開始日は2026年12月2日 |
| 10 | 法務文書を英語へ切り替える | 対応する説明と日付表示。横はみ出しなし |
| 11 | PreviewのMLAへ戻る | 同じPreview originで正常表示 |
| 12 | 再読み込みする | 同じ候補が表示される |

個人のJSON/CSV、写真、バックアップを読み込まない。記録・写真・バックアップを端末から提供する必要はない。

正式origin用bookmarkletはこのPreviewではorigin条件で何もしない。Previewでの正式フラグ設定を試みない。Previewと正式originのlocalStorage/IndexedDBは共有されず、ブランチURLと固有URLの間も共有されない。

この実機手順はUI・配信確認の準備であり、除外判定の実機送信停止を証明するものではない。正式originの設定/保持結果と、今回の隔離mock試験を別に扱う。

## 今回の完了報告項目

| 項目 | 結果 |
|---|---|
| PR番号・URL | 未作成（開始条件未確認で停止） |
| 作業Commit・Tree SHA | 未作成。基準mainの値は上記 |
| MON-01 Preview URL・Deployment | 未作成 |
| Preview保護 | 現在値未確認。旧記録は現在値の代用にしない |
| 自動検証 | 既報の単体22件・Chromium12ケース合格を保持。今回配信検証は未着手 |
| WebKit | 実行環境不足の未実施を維持。追加許可・権限拡大なし |
| 本番への影響 | 本番変更操作なし。現在Deployment自体の再確認は未完了 |
| iPhone手順 | 新Preview配信後の手順案を上記に提示。実行していない |

本番反映には別途承認が必要。現在設定の確認結果が得られるまで、追加のGit書込み・PR・Preview反映へ進まず停止する。
