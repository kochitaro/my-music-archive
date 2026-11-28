# 検証資料

[実装報告](report.md)を参照。確定PR/Preview情報はPR本文・完了報告に記載する。

再現はリポジトリrootから、Python Playwright/Pillowと`/usr/bin/chromium`、Node.js 22+を用いる。localhost socketとブラウザ実行が許可された環境で、性能測定は他の試験と同時実行しない。

```sh
node scripts/build-static.cjs
node --test tests/*.test.cjs
python tests/static_build.py
python tests/static_distribution.py
python tests/archive_incremental.py
python tests/archive_incremental_upgrade.py
python tests/archive_incremental_navigation.py
python tests/archive_incremental_fields.py
python tests/archive_incremental_performance.py
```

重い境界・順序・状態を分ける場合は`archive_incremental.py --part boundaries|sort|state`。いずれもtest-onlyの閉包アクセスをinterceptした文書だけへ注入し、正式アプリにはprobeを置かない。性能測定もpinned mainと現在ソースの文書に同じ模擬cover URLを注入する。

新規contextと合成データ以外は使用しない。個人データの存在するブラウザや公開URLを自動試験の入力にしない。素材生成コードもブラウザ保存領域へアクセスしない。

旧試験・初回runnerの失敗ログも残すが、最終結果はreportの試験一覧・個別の最終ログ・legacy比較で判断する。既存5試験の失敗を新しいテストの成功として数えない。WebKit未導入をSafariの検証成功と扱わない。
