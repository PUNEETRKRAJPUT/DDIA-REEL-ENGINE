# Quality and release gates

## v0.3 pilot

Original replication-lag lesson, with illustrative versions 41 and 42, a prediction question, timeout/fallback trade-off and single-event packet animation. Versions are schematic ordered positions, not real PostgreSQL LSNs. Assumes one primary, asynchronous replication, no failover or conflicting updates, and reads on the same replication history.

Reference review: DDIA second edition Chapter 6, Synchronous Versus Asynchronous Replication and Reading your own writes. Public technical documentation: https://www.postgresql.org/docs/current/warm-standby.html. No protected source text is stored in this repository.

Observed local results: 10 unit tests passed, all eight automated media checks passed on the corrected export (65.733 seconds, 1080x1920, 30 fps, H.264/AAC, 14 caption spans, -18.72 LUFS, -2.29 dBTP). The first v0.3 export failed the peak check and was corrected by attenuating and re-encoding the audio; the renderer's normalization target was also lowered for future runs. The exact corrected export is kept outside the public repository.

    python -m unittest -v
    python pilot.py --output drafts/replication-lag.mp4
    python qa.py drafts/replication-lag.mp4 --output drafts/replication-lag.qa.json

Media pass is not publication approval. Captions are phrase-timed, not word-aligned. Visual states were inspected, but continuous-motion quality, natural narration listening and audience learning outcomes still require validation. The offline placeholder voice is not acceptable for the final release. The code does not implement a general episode generator yet.

## Credit protection

budget.py is an offline reservation ledger, not an API client. Default pilot caps: $5 total, $1 per reel, $0.50 per call. Use a persistent local path such as private/ledger.sqlite. Reserve a conservative upper bound before each future call; leave unresolved reservations charged until reliable usage is available. No resets or automatic retries. Test concurrency, duplicate IDs, actual-usage overruns and restarts. Application limits alone cannot guarantee the provider's billing behavior; verify actual credit grant, project limit, pricing, maximum output tokens and key restrictions before enabling a paid call. No keys or private reference content in GitHub.

## Ownership and release process

Project developer owns original curriculum, scripts, claim checking, animation, editing, automated and qualitative QA, and draft packages. Owner retains account access, key configuration, spending approval and manual publishing. Do not ask the owner to perform routine engineering review. Stop at blockers requiring inaccessible local hardware or credentials. No bulk generation until a high-quality pilot and the actual API cost controls have been verified. No claim of equivalent learning to reading the whole book without evidence.
