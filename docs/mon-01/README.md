# MON-01 — operator analytics exclusion

Current status: implementation and local checks accepted by the operator; Preview execution authorized on 2026-12-09. Production deployment and merge remain unapproved.

- Runtime: only the `umami.disabled` localStorage key is read; nonempty values suppress the existing pageview. Read errors skip analytics through the existing catch. No storage writes or flag transmission.
- Public changes: analytics.js and bilingual privacy.html only; the other 23 public files match the current official release.
- Policy revised/effective dates are pending. Analytics start date remains 2026-12-02.
- Unit checks: 22 passed. Chromium checks: 12 passed with all analytics calls mocked. WebKit is unavailable under the existing environment/network policy and remains unverified.
- Operator iPhone flag registration/removal and reload/restart retention were reported successful; final reported state was UNSET. This does not demonstrate suppression by the modified adapter on an actual iPhone.

## Current authorization and evidence

[Operator configuration confirmation and resumed execution scope](preview-resume-authorization.md) supersedes the earlier preflight stop. That stop report and other earlier reports are historical records, not the current authorization status.

[Implementation report](report.md), [final review and release/recovery plan](review/review-and-preview-plan.md), and [iPhone Preview procedure](iphone-preview-checklist.md) distinguish Preview-origin checks, mocked canonical-origin checks, and post-production device checks.

The PR and final execution report identify the actual source Commit/Tree and Preview Deployment once created. No placeholder date or old Preview URL is a production approval or evidence of a new deployment.
