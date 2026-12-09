# MON-01 実装・ローカル自動検証報告

2026-12-09 UTC。独立案件。実装基準Commitは `a24f2c4f8242d604f87f939af323b37d903efc47`、運営mainは `e6002f77cb0fe42712fe3fda87543f02b48abb79`。開始時にAPI mainとローカルHEADの一致、clean状態、origin、正式運用stateを確認した。

**ローカル改修・検証のみ完了。commit/push、Preview、本番反映、Cloudflare変更、APIトークン発行、本番Umamiへの試験送信は実施していない。個人データ・実写真・実バックアップは取得・変更していない。既存正式成果物は変更していない。**

## 実装と変更ファイル

| ファイル | 内容 |
|---|---|
| analytics.js | 重複送信ガード直後に単一フラグ読取を追加。コメントを明確化 |
| privacy.html | 第4条・第5条の日英文言と、未確定の改定・施行日表記 |
| tests/analytics.test.cjs | 既存14件の目的を維持し、単一キー監視と8件を追加 |
| tests/analytics_optout_browser.py | 通信をfetchモック＋全要求interceptするブラウザ試験を追加 |
| docs/mon-01/ | 本報告、差分、単体・Chromium結果、影響範囲／成果物照合、実機報告の出典区分を保存 |
| dist/ | ローカルの未施行ドラフトをビルド。正式成果物ではなく、公開・登録していない |

公開ファイルの変更はanalytics.jsとprivacy.htmlの2点だけ。配信対象25点中、他の23点は既存正式ON ZIPとバイト一致した。アーカイブDB・写真・JSON/CSV・検索・Insights・一般UI・ランキング詳細遷移等は変更していない。

実際のコード差分：

```diff
     const once = Symbol.for('mla.analytics.pageview.sent');
     if (globalThis[once]) return;
+    // Read only the opt-out flag; storage errors skip this pageview via the outer catch.
+    if (localStorage.getItem('umami.disabled')) return;
```

先頭コメントのapplication-dataをarchive-dataに明確化した。それ以外は上記2行のみ。追加部分とコメント変更を除去すると、旧analytics.jsとバイト一致することも照合した。

- 非空文字列（公式値1、true、false、0、nullという文字列、空白、不正JSON等）は除外。
- キー未設定・空文字列は従来どおり送信。
- localStorage getter/getItemの例外は既存catchで処理し、その閲覧は送信しない。
- 除外キー以外の読取、列挙、書込なし。値を本文・ヘッダー・URL等へ追加しない。
- origin/path/ENABLED、送信済みSymbol、7項目、許可リスト、POST先、credentials/referrerPolicy/keepalive、2500ms、独自再試行なしは維持。

[全差分：コード・日英ポリシー・テスト](changes.patch)

## 日英プライバシーポリシー差分と全文確認

第4条の旧文言は、日本語「解析目的でCookieやブラウザ保存領域を読み書きせず」、英語「does not read or write cookies or browser storage for analytics」。変更後はCookie不使用を維持し、localStorageのumami.disabledのみを参照する例外、運営者が設定・解除する目的、値の外部送信なし、計測コードによる書込なし、他の保存情報の非参照を日英で明記した。独自ID非送信、Umamiのセッション識別・匿名性の限界の説明は維持した。

第5条には、運営者自身の除外用設定の参照、広告追跡・個人識別への不使用、記録・写真との分離を日英で追加した。一般利用者向け設定UIや手順は追加していない。

全文を確認した。第2条の端末保存、第3条の外部サービス通信、第6条の運用改善目的、第8条の第三者提供、第9条のバックアップ・削除、第10条の保存消失リスク、第12条・第13条の変更告知と矛盾する記述は検出していない。第4条・第5条以外の24条分（日英各12条）は旧文とバイト一致し、変更対象も限定されている。法務専門家による審査済みという意味ではない。

日付は次のローカルドラフト表記とした。

- 日本語：改定日：未確定・施行日：未確定（本改定は未施行）
- English：Revised: Pending · Effective: Pending (this revision is not yet in effect)
- 解析開始日は日英とも2026-12-02のまま。

**この日付のまま本番公開しない。** 本番反映日の確定後、実際のJST反映日と改定・施行日を一致させ、再ビルド・再検証する。今回の日付を将来の本番反映日として扱っていない。

## 自動検証結果

| 検証 | 結果 |
|---|---|
| Node単体：既存14件＋追加8件 | 22/22合格 |
| Chromium：除外・解除・再読込・例外・実アプリ操作・日英表示 | 12/12ケース合格 |
| 390px／1280pxの日英ポリシー表示 | 言語切替、各14条、横方向はみ出しなし |
| analytics.jsの構文、Python試験コードの構文 | 合格 |
| git diff --check | 合格 |
| 静的ビルド | 25ファイル。公開差分2点、23点不変 |
| 既存固定成果物の再照合 | 9点、3,213,255 bytes、10チェックサム対象の照合成功 |

Nodeでキー未設定・空文字・公式値1・その他非空値・getter/getItem例外・解除・新規document・除外キー以外への非アクセス・非書込／非列挙・重複防止を確認。既存14件の送信7項目、HTTPオプション、origin/path、UTM／参照元許可リスト、失敗時再送なし等の目的を維持した。

個別22件の明細は`--test-isolation=none`で記録した。VMによる各documentの隔離とfetchモックは維持している。通常の`node --test tests/analytics.test.cjs`もファイル単位の結果表示で合格した。初回の追加比較2件ではVM間オブジェクトの参照差を値差として判定したため、リクエスト内容のシリアライズ値を比較するよう試験側を修正した。実装側に送信仕様の修正は加えていない。

Chromiumでは実Storage APIとローカル応答のHTML/JSを使用。非空フラグ時は初回・再読込・同一documentのscript再評価でmock送信0件、privacyで解除して新規rootを表示するとmock送信1件を確認した。未設定・空文字の初回と再読込はdocumentごとに1件、同一documentの再評価は追加0件。getter/getItem例外は初回・再読込とも0件。

実アプリでも除外中にListening・Collection・Live切替、日英切替、再読込でmock送信0件。試験用の新規ブラウザcontextだけを使い、運営者の保存領域には接続していない。

全ナビゲーション前にrouteを登録し、正式originの資源はローカルファイルからfulfill、それ以外はabortする構成。さらにfetchを記録用stubへ置換し、Service Workerをblockした。route.continueや実endpoint呼出しは使用していない。collectorへのHTTP要求0件、想定外外部要求0件、未捕捉ページエラー0件。これはローカル試験中の結果であり、本番の独立ネットワーク観測を行ったという意味ではない。

WebKitの実行ファイルは当環境に存在せず、Playwright WebKit試験は未実施。Chromium結果をiPhone Safariでの改修後解析停止の実測に読み替えない。

再実行コマンド：

```sh
node --test --test-isolation=none tests/analytics.test.cjs
python tests/analytics_optout_browser.py --engine chromium --output docs/mon-01/chromium.json
```

[単体結果](unit-tests.txt) / [Chromium結果](chromium.json) / [影響範囲・旧成果物照合](scope-and-artifacts.json) / [ローカルビルドhash](local-build.json)

## iPhone実機結果の扱い

2026-12-09の運営者報告を[構造化記録](iphone-operator-result.json)へ保存した。

- 設定SET OK、確認EXCLUDED、解除UNSET OK、解除後UNSETは、運営者がスクリーンショットで確認済みと報告。
- 再読込・Safari再起動後の設定保持、および解除状態保持は運営者確認。
- 設定前の初期状態は、確認順序が前後したため未確認。
- 最終状態はUNSET。
- Codexがスクリーンショットを再閲覧した、または実機操作を独立観測したとは記録していない。
- この実機結果はフラグ操作・保持の確認であり、改修後の解析停止の実測ではない。

## 既存機能への影響

公開差分の2点以外は既存正式版とバイト一致するため、Listening／Collection／Live／Insights、IndexedDB、記録・写真、JSON/CSV、MusicBrainz／Cover Art Archive、ランキング詳細遷移は改修していない。実サービスへの検索・画像取得試験は行っていない。全機能の広範な再試験を今回行ったという意味でもない。

既存アプリの通常保存処理はそのまま。計測由来の保存アクセスは単一フラグの読取だけに限定する。保存領域アクセス例外時には一般閲覧も解析欠測になるが、アプリ処理を止めない。フラグが消失すると次の対象documentから通常計測へ戻り、自動復元は行わない。

## 緊急停止・復旧資料への影響と次工程

既存正式ON ZIPのanalytics.jsは旧ソースと一致し、旧OFF ZIPはそこからENABLED=falseにしたものと一致した。正式成果物の9点はバイト不変で保持した。

旧OFFは引き続きENABLED=falseのため全送信停止に使う設計で、フラグ対応はなくても全体停止のガード自体には影響しない。ただし、MON-01版の停止・復旧一式と同等ではない。

**旧ONへのロールバックではumami.disabled対応も戻る。フラグをONにしていても旧版は無視して計測する。** 復旧手順にこの注意と復旧対象版の確認を加える必要がある。

固定キットは旧Commit/Tree・ZIP/manifest hash・25ファイル・旧ポリシー・旧本番IDに結び付いている。特にtransition_policy.pyはOGP-onlyのON→ON変更専用で、analytics.jsの変更を拒否する。MON-01へそのまま流用したり、旧kitのhash・承認範囲を書き換えて通したりしない。

将来の反映前に必要な更新：

1. MON-01を対象とする新しい承認・差分範囲と、本番現在Deploymentの再確認を用意する。
2. 新版ON成果物とmanifestを新規作成する。改定・施行日は実際の反映日で確定する。
3. 新版OFFテンプレートを新規作成する。新analytics.jsのENABLED=falseを使用し、送信0件・フラグ読取0件を再確認する。
4. OFFポリシーは「停止中」「停止前取得データ」「計測を行う場合」の時制を維持し、フラグ参照は計測有効時の説明として整合させる。ON文面を単純に流用しない。
5. 旧policy_dates.pyは旧recovered/privacy.htmlと既定hash・承認待ち4欄を前提にする。新版用の日付確定処理を新規版で用意し、停止日未確定・deployable=false、当日JST検証、解析開始日履歴保持を維持する。
6. 新版復旧キット、ソース／bundle、ロールバック先、ON/OFF両検証、ファイル許可リスト、hash、機密／個人データ検査を新規版として準備する。今回はkitを実行・変更していない。既存のfinalize処理は内部commitを行うため、本作業では起動していない。
7. 本番反映時は、既存のpublication.mdに従い、新しいrelease-idで正式成果物登録・リモート再取得・完全性検証・結果保存を行う。旧成果物・固定Commit・履歴・復旧資料は保持する。

## Preview検証計画（今回は未反映）

- Preview反映が別途承認された後、候補25ファイル、日英ポリシー表示、privacyへの遷移と計測非搭載、キャッシュと候補hashを確認する。
- Preview originは既存originガードの対象外で、フラグ未設定でも送信0件になる。**Previewで0件という結果だけでは、正式originでの除外ガード成功を証明できない。** Preview originのlocalStorageも正式originと別である。
- 正式originの除外・通常・解除後の挙動は今回の隔離mock試験を根拠とし、必要な追加試験も全要求interceptの環境で行う。Preview試験のためにoriginガードを緩めたり、本番Umamiへ送信したりしない。
- iPhoneでの候補版の表示・設定操作確認と、実collectorへ到達させない送信停止確認を区別する。本番rootを開いて試験送信する方法は使わない。
- 本番反映日未確定のドラフトと、日付確定後の最終候補を区別し、後者のhashと検証記録を最終承認対象にする。

## 残存未確認事項・停止状態

WebKit自動試験、改修後のiPhone上の送信停止、Preview配信、キャッシュを含む実配信確認、本番反映日と日付確定、新版ON/OFF成果物・復旧キットの作成と正式登録は未実施。

フラグの長期保持やITP等による消失も無期限保証しない。消失時は通常計測に戻る。運営者の実機最終状態UNSETを今回変更していない。

今回の成果は未commitのローカルファイルと検証記録のみ。正式運営リポジトリへの登録・リモート永続化は、commit/push禁止のため行っていない。追加実装・配信へ進まず、ここで停止する。
