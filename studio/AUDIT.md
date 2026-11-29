# Studio design and verification

## Impeccable

The installed Codex skill is Impeccable 4.12.0 from upstream commit `89dd7ea1627fa5a68fc528212293fa9e46ee8972`. I inspected the npm launcher, provider installer and engine download paths. The Codex skill files were copied from the pinned checkout. Hook registration, live services and agent launch features were left disabled.

The pinned 0.1.32 engine matched the upstream SHA-256 manifest. Its design context, source scan, rendered detector and screenshots ran from a temporary workspace with a scrubbed environment, blocked access to the user's home and Keychain, and loopback-only network access for the rendered scans. The installed skill remains available to Codex on future turns. [Impeccable](https://github.com/pbakaus/impeccable/tree/89dd7ea1627fa5a68fc528212293fa9e46ee8972)

## Critique and polish

The visual critique used the Impeccable operating-surface, layout, audit and polish guidance in one context. The desktop shows the current draft and pipeline without requiring a folder lookup. The narrow layout consolidates navigation, keeps the local render action visible, and uses the library and review as direct links to portrait playback. The primary critique findings were dense labels, job details initially collapsed, and a missing refresh action for files changed outside Studio.

Polish raised functional text to at least 11 px, moved supporting text to 12 px, enlarged mobile actions, added a refresh action, and opened the latest job's log automatically. The native subtitle track is selectable. Burned-in captions are visible without a second caption overlay by default. The final rendered detector at 1440 × 1000 and 390 × 844 reported one advisory at each size for using Inter. Inter is the bundled Beyond / CRUD brand font. Wider WCAG conformance, screen-reader use, and physical-device touch and playback remain outside this check.

## Functional evidence

- Observed 15 sprint lessons, 14 modules, eight current drafts and 22 packages across current and historical collections. Five current drafts use production specs and three come from the separately reviewed offline authoring track.
- Played all eight current MP4s in Chromium. Each reached ready state 4 with a selectable caption track and an advancing playhead. Verified MP4 range requests, downloads and WebVTT conversion in the API tests.
- All seven top-level destinations, the episode workspace, and a review form fit at 390 px with no page-wide horizontal overflow. The skip link focused the main region and keyboard navigation opened review. The usage table has its own labeled scroll region.
- The Production page completed a Lost Update validation in 1.11 s and rendered the 85.30 s package in 40.54 s. The output passed eight media checks and included 25 cues. Tests checked single-worker ordering, cancellation and sanitized logs.
- Temporary fixtures exercised technical and playback notes, review ordering, approval, a manual publication URL, and invalidation after replacing an artifact. Actual lesson milestone records kept their existing values.
- The ledger showed five requests, $0.064589 settled, $0 in unresolved reservations and $4.935411 remaining under the local $5 cap. API expenditure for Studio development and its validation was $0.
- The catalog API responded in 0.12–0.22 seconds over three warm requests. All 60 software tests and all five existing production layout validations passed. Local screenshots and detector output are under `drafts/studio-audit/`.
