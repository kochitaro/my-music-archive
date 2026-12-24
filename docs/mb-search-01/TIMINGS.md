# ローカルブラウザー計測

全値ms。Headless Chromium、390px、合成API 250ms、各1標本。artistは先行title検索後の間隔待ちを含む。cacheは同一文書内。実iPhone/実API速度ではない。

|版|言語|方式|cache|初回操作可能|全件JSON読取|初回可視画像完了|API要求|
|---|---|---|---|---:|---:|---:|---:|
|before|ja|title|cold|336.2|対象外|404.4|1|
|before|ja|title|warm|30.5|cache|45.4|0|
|before|ja|artist|cold|3488.8|3452.3|3509.6|3|
|before|ja|artist|warm|17.6|cache|23.0|0|
|after|ja|title|cold|290.3|対象外|320.0|1|
|after|ja|title|warm|35.1|cache|59.1|0|
|after|ja|artist|cold|3546.7|3529.2|3574.6|3|
|after|ja|artist|warm|29.8|cache|36.4|0|
|before|en|title|cold|289.5|対象外|311.9|1|
|before|en|title|warm|31.0|cache|35.4|0|
|before|en|artist|cold|3612.9|3581.9|3637.5|3|
|before|en|artist|warm|17.1|cache|21.8|0|
|after|en|title|cold|295.8|対象外|329.6|1|
|after|en|title|warm|22.4|cache|30.3|0|
|after|en|artist|cold|3608.8|3578.1|3629.9|3|
|after|en|artist|warm|19.0|cache|24.4|0|

画面外のlazy画像は完了対象外。全件JSON読取と整列・描画完了は別。warmの全件データは既存cache内であり、新しいHTTP読取時点はない。

通信・互換試験：

- {"kind": "cancel inflight, late Retry-After", "nextRequestSeconds": 7.021275467999658, "minimumSeconds": 7}
- {"kind": "native two document serialization", "observedRouteSeconds": 1.2536104069995417, "fetchIntervalMs": 1253.30029296875}
- {"kind": "safe clock recovery, old client retained", "oldStopped": "clock", "observedRouteSeconds": 1.2525972630000979, "schema": ["cooldownUntil", "lastStartAt", "version"]}
- {"kind": "JP HTTP failure", "text": "MusicBrainzが検索を完了できませんでした。時間をおいてお試しください。"}
