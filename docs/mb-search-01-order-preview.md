# MB-SEARCH-01 A/B/C comparison Preview

Base: Production b7c9dca5995d98e2fdc171114e63ab47c3cbd4d2. Build: mb-search-order-preview-01. This branch is for operator evaluation only.

## Operation

Start in C and perform an ordinary artist search. The comparison panel provides A/B/C and a diagnostic copy button. Switching methods reads memory only. If that method has not been acquired, press the existing Search button explicitly. No extra data are acquired merely by switching.

- C: original Browse request, 100 raw rows per page, API return order; first 30 eligible unique works displayed. Additional pages are necessary if filtering/deduplication leaves fewer than 30 works.
- B: release-group Search query `arid:<selected artist> AND (primarytype:album OR primarytype:ep OR primarytype:single)`, 100 raw rows, actual response order. No local relevance approximation or sort is applied. Identity selection uses the Production name/alias rule. A second artist with the same name still requires the original candidate choice.
- A: shares the exact same Browse pages with C. It acquires missing pages only on an explicit Search. The original Production type/date comparator and first-ID-wins deduplication are applied to the complete captured Browse dataset. Incomplete or count-inconsistent data are never presented as a complete A ranking. All-pages acquisition has the same offset-pagination snapshot limitations as Production: an unchanged total does not prove absence of server-side edits during collection.
- More: reveals 30 more eligible works, reusing memory first and requesting a page only if needed. No background drain/prefetch.

For a small catalog completed by C's first page, switch directly to A without additional requests. For a large catalog, A needs the remaining pages; that cost is explicitly included in A's new operation. After A completion, C can reuse all those pages. Search/Browse relevance and order may differ deliberately; classification and ID deduplication remain the same.

## Memory and measurements

Comparison snapshots are pinned for this document lifetime to compare the same captured data, with up to five query entries and five artist-store entries (evicted stores may remain referenced by retained queries). Nothing is persisted. This is not a Production cache redesign. The original underlying per-request five-minute/180-entry cache remains unchanged. Reload removes comparison data and diagnostic runs, but does not delete or shorten shared traffic state.

Each operation records new API attempts, pages, reuse, method, dataset completion, snapshot age and timing. Switching records zero attempts. Time includes identification and necessary requests for that operation. Reuse makes later methods warm; do not treat those times as independent cold benchmarks. Two requestAnimationFrames measure a paint opportunity, not verified pixels or interaction readiness. Images are observed separately and are not part of list-display timing.

Diagnostic copy retains at most 20 operations in memory and excludes query strings, names, MBIDs, request URLs, response bodies and library records. Environment information and the requested application User-Agent are included for troubleshooting. No diagnostic upload or persistent storage is added. Native clipboard, legacy copy and a selectable text fallback are available.

## Request safety

The Production shared traffic key/schema, Web Locks, serial queue, minimum 1250ms start interval, User-Agent, timeout and Retry-After parser are retained. Automatic retries are disabled for this Preview. HTTP failure or current-document network/body failure stops subsequent network acquisition in that document. Existing buffered views remain usable. Intentional background/supersession interruption ends that operation without permanently marking the provider as failed; shared cooldown and locks still apply. Neither reload nor method switching clears the traffic state. Existing null-stop state remains stopped.

The browser may override/remove User-Agent. Wire headers, OPTIONS count/time, CORS versus generic TypeError, hidden Retry-After headers and server/DNS/TLS internals remain unmeasured. Preview and Production origins do not coordinate their traffic state; evaluate in one Preview window and avoid parallel Production searches.

## Verification boundary

Local VM and Chromium checks use synthetic metadata and intercepted external requests only. They do not establish actual MusicBrainz success rate, actual relevance, iPhone behavior or Safari clipboard support. No MusicBrainz/CAA requests are sent by the Codex test environment. The operator's normal searches in this Access-protected Preview provide the real-device comparison.

No Production deployment, main merge, Access/Cloudflare configuration change, API token issuance or alteration of previous immutable Preview deployments is part of this change.
