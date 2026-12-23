# EXT-01 integrated update candidate

Date: 2026-12-23. Production release is not authorized.

## Accepted inputs and implementation

- PR #71: `4780348773885dc260e85db84c1d157ee5f13b8c`.
- UI-01/02/03: `b7ddc32a80fcf088b960f6440d8543b44f12d372`.
- The accepted UI commit is a direct child of the accepted PR #71 commit. This candidate extends that UI commit; no feature transplant or conflict resolution is needed.
- MusicBrainz requests use the existing single Fetch call with the existing Accept header and AbortSignal, plus:

```
MyListeningArchive/1.0 (https://mylisteningarchive.com/; mylisteningarchive@gmail.com)
```

`1.0` identifies the initial MLA identification client revision. It does not change the backup format, database version, or whole-application release numbering.

The same header is supplied on all supported browsers. There is no browser-name branch and no UA-specific fallback retry. Browsers that discard the header retain their standard browser UA. Existing network error retries remain unchanged, including their four-attempt limit and cooldown; a CORS failure is not treated as evidence that a UA-specific retry is safe.

Only `search.js` and the search script cache URL in `index.html` change among the published files. The new URL is `search.js?v=20261223-ext01-01`. Cover Art Archive, report rendering, image scheduling/cache, data storage, analytics, privacy policy and terms are unchanged from the accepted UI tree. Existing completed UI behavior remains intact.

## Official reply and decision basis

Provenance: operator-provided correspondence. Inquiry sent 2026-12-13; reply dated 2026-12-14; reviewed 2026-12-23. Sender: Nicolás. The reply was supplied by the operator; this implementation does not independently authenticate the email.

> Many Chromium based browsers do not currently allow setting a custom user-agent. For those, it is fine to just send the browser user-agent as a fallback. For browsers that do allow it (I understand Firefox and Safari should, at least), do please try to send a better user-agent.
>
> Cheers,
> Nicolás

This explicitly permits the browser UA fallback where custom UA transmission is unavailable. It requests better identification where supported. It does not approve Origin, Referer or custom query parameters as replacement identifiers. No such replacements or proxies are introduced.

References: https://musicbrainz.org/doc/MusicBrainz_API and https://musicbrainz.org/doc/MusicBrainz_API/Rate_Limiting . MusicBrainz's published CORS implementation allows `User-Agent`: https://github.com/metabrainz/musicbrainz-server/blob/master/lib/MusicBrainz/Server/Controller/Role/CORS.pm . Published source and a browser-side header assignment are not themselves proof of the header received from a particular iPhone.

## Focused verification

- Search fixture unit tests and transport tests cover header value, Accept/signal preservation, pending-request deduplication/cache and unchanged error/retry behavior.
- Native Chromium loopback HTTP measurement (no request interception) confirms that custom UA is discarded, browser UA is received, cross-origin requests continue, and cached old unversioned search code is bypassed by the new script URL. Android UA/touch emulation is an emulation only.
- The same probe includes positive and negative native preflight controls. These controls are local only; no diagnostic header is added to the product.
- Existing browser transport tests cover real 1250ms spacing, shared locks, timeout, backoff, cancellation, fail-closed coordination and synthetic-data CRUD/backup/restore. Test selectors are updated to the accepted UI's visible JP/EN controls and backup disclosure; assertions are retained. These tests use network interception and are not used as evidence of native CORS behavior.
- Live MusicBrainz check: one OPTIONS returned 200 with `Access-Control-Allow-Origin: *`, `GET, OPTIONS`, and `Authorization, Content-Type, User-Agent`. The following single artist search GET returned 503 with Retry-After 1. No further live request or retry was made. This is not a successful live-search result or a confirmed UA regression; real-browser successful search remains an acceptance check.
- Only two of the 29 published files differ from the accepted UI version. Removing the UA change from `search.js` and the cache query from `index.html` reproduces their accepted bytes exactly. The explicit static build allowlist excludes tests and this document.

## Device acceptance and release boundaries

Status proposal: **official reply received; minimal implementation completed; iPhone live communication acceptance pending**. Do not mark Safari/home-screen UA transmission or Android OS behavior as measured by Chromium emulation.

On iPhone 15, open the integrated UI Preview in Safari and its test home-screen app, then perform one ordinary public-artist search in each environment. Confirm results or record the existing error message. Do not erase existing personal data, replace a database, delete the Production home-screen icon, or submit an authenticated HAR.

If an existing Mac Safari Web Inspector is available, inspect the normal app request, its actual outgoing User-Agent, OPTIONS/GET and response status. Do not add an extra diagnostic request. Without Web Inspector, functional search acceptance is possible but the exact Safari wire UA remains unverified.

Existing immutable PR #71 and UI Preview deployments are retained. Only the existing `deploy/ui-next-interface` Git Preview route may be updated. No main merge, Production/LAB operation, Cloudflare/Access setting change, token issue, or legal date decision is included.

Remaining release work is limited to operator acceptance, existing final distribution/settings/HTTP checks, release-date terms update and final artifact hashes when authorized, and explicit release approval. This change does not reopen the 316-item comprehensive verification.
