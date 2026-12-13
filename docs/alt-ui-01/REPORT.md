# ALT-UI-01: period input and backdrop dismissal

Baseline: `0e1b49f31ea4048689f86701c7823e886cb3e3d1`, PR #71.

Editing the Yearly year and tapping Share before committing the input can dismiss the report. The operator reproduced this on iPhone 15's Preview home-screen app; Safari stayed open and shared the new year. This fix still needs verification in the updated home-screen app.

## Cause and change

In isolated Chromium touch reproduction, pointerdown/up and touchstart/end target the Share path. The trusted input change then schedules regeneration, invalidates the old PNG and disables sharing. Removing the preview/list reduces the centered dialog from 805.44px to 540px and moves its top from 16.78px to 149.5px. The subsequent click targets the backdrop, whose old handler closes the report. Mouse reproduction also confirms a retargeted click. These coordinates describe the fixture, not the actual iPhone keyboard geometry.

The report modal now records pointer origin, release area and movement. Only a stationary backdrop-to-backdrop gesture authorizes background dismissal. A stationary explicit X press retains its close intent if input blur moves X away before the click. Movement uses the existing report-row 10px threshold. Pointer cancellation, the next press, click consumption and close clear the state. No global gesture handlers, delays, pointer capture or synthetic forwarded clicks were added. X's keyboard activation and Escape remain unchanged.

A Share-origin click retargeted to the backdrop is ignored. Input commitment, PNG invalidation and regeneration run as before; Share may need a second tap after preparation. The share handler still receives a prepared File during the user's activation, never by waiting for generation in the click handler.

Runtime changes: `reports.js` and its versioned script URL in `index.html` (`20261213-alt-ui-01`). Interface versions are unchanged. Renderer/model/CSS, detail adapters, image pool A, storage, analytics/MON-01, search, legal and brand assets are byte unchanged.

## Limited validation

Synthetic data, existing Linux Chromium; actual iPhone/Android and OS share sheets were not operated by Codex.

- New `reports_backdrop.py`: 125 groups across Japanese/English, mobile touch, desktop mouse, and a synthetic standalone media flag. Covers Yearly/AOTY, dirty/committed/unchanged/invalid/empty/future year, Share/X/background/inside actions, Weekly/Monthly periods, cancellation/drags, keyboard close, generation/reopen, other areas' detail/edit/Insights, and share/cancel/error/fallback.
- `--gestures-only`: two languages, native touch scrolling/pointercancel, consecutive taps, unchanged-year PNG preservation, close mid-gesture/reopen.
- `--modals-only`: Listening/Collection/Live edit background dismissal and explicit close, Insights details return, and zero tracked global-handler residue after ten Report cycles per profile.
- Existing period detail test: 12 groups, Weekly/Monthly/year-crossing edit/save/delete/return and no-change PNG preservation.
- Existing Node report/Insights tests: 37 passed. Timezone subprocess tests require an execution context that permits child Node processes; initial sandbox failure is retained in the local evidence.
- Cache test primes old unversioned and versioned assets, including report JS version 13, and verifies the new script URL and existing version guards.
- Weekly/Monthly/Yearly/AOTY before/after PNGs: literal decoded RGBA bytes equal, at 1080×1350 / 1080×1512 respectively. No PNG design changes.

The initial test selector also matched Archive display settings; it was corrected to record rows without changing product behavior or assertions. An initial guard preserved touch but suppressed a dirty-year mouse X click; tracking movement and explicit close intent corrected that candidate. Those failed/intermediate logs are retained separately from the final passing run.

## Preview and remaining review

The PR body and completion report identify the final source/Preview commits, Deployment and URL. Publication uses the existing Git-linked `deploy/preview` branch and static allowlist, with normal fast-forward pushes only. No merge, main/Production/LAB, Access/Cloudflare configuration, token or legal-date changes are authorized.

The operator should repeat dirty-year Share on iPhone's home-screen app and Safari, then share the new-year PNG, test committed input, backdrop and X. A previous immutable deployment URL remains the old version. An existing icon pointing at the stable Preview alias can reload within its origin; an icon pointing at the old immutable URL cannot be updated by reloading it. Preserve the old icon/data. A temporary icon for the new immutable Preview can use an empty/synthetic state without data migration. Actual cache/header/OS behavior remains to be confirmed.

ALT-UI-01: fixed candidate passes simulation; actual home-screen acceptance pending, original S2 history retained. Overall PR assessment remains B pending release review. R-01 stays accepted/monitored. Android real-device conditions remain unverified. The operator sent the EXT-01 inquiry on 2026-12-13; official response is pending, and no MusicBrainz code/identity/proxy changes were made. EXT-02 remains separately managed.
