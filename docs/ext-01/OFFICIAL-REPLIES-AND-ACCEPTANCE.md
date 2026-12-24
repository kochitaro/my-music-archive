# EXT-01：MusicBrainz公式回答と最終実用受入

記録日：2026-12-24公開候補準備時。本文は運営者提供の回答原文。メールの独立認証、先方での実測完了を意味しない。

## 回答1

問い合わせ送信：2026-12-13。回答日：2026-12-14。送信者：Nicolás。

> Many Chromium based browsers do not currently allow setting a custom user-agent. For those, it is fine to just send the browser user-agent as a fallback. For browsers that do allow it (I understand Firefox and Safari should, at least), do please try to send a better user-agent.
>
> Cheers,
> Nicolás

## 回答2

送信者：Nicolás。回答日は今回提供文では明示されていないため補完しない。運営者が今回の正式公開候補確定指示で原文を提供。

> Hi Kodai,
>
> My understanding is that you can use https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API/Using_Fetch#setting_headers to set the header, but that Chrome (and some related browsers) will override that, while Firefox and others will honor it. But I have not tested it myself.
>
> Anyway, hopefully it helps!
>
> Cheers and happy holidays,
> Nicolás

## 採用方式と留保

既存MusicBrainz Fetchに共通User-Agentを指定する実装の判断根拠として2通を使用する。ブラウザ名による固定分岐、UA専用の再送、プロキシ、Origin/Referer/独自クエリによる代替識別は追加しない。

```
MyListeningArchive/1.0 (https://mylisteningarchive.com/; mylisteningarchive@gmail.com)
```

先方自身が回答2で未実測と明記している。MLAでも実iPhoneから送信されたUAの直接計測は未実施。資料とコード上の指定を、実送信の証明と扱わない。Chromiumの標準UAフォールバックは独立ローカルHTTP試験で確認済み。

## 運営者実機受入：2026-12-23

iPhone 15における運営者報告：

- 統合候補Safari：検索成功約30秒・35秒。別試行では失敗。
- 統合候補ホーム画面：Albert Aylerの30件を約10秒で正常表示。
- 現行正式版：検索成功約3秒・10秒、約40秒後の失敗も発生。
- 運営者決定：EXT-01は実用上合格。

性能低下の有無は確定していない。検索時間の差をUA改修だけに帰属させない。時計検知は正式版での既存事象として正常復帰済み・別管理・経過観察とし、この公開候補で変更しない。

旧調査・実装文書の「実機受入待ち」は作成当時の履歴として保持する。本記録が今回の運営者受入決定を追記するものであり、未計測事項を合格へ置き換えない。316項目の台帳原本を推測で補完せず、EXT-01は別管理とする。
