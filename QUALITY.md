# Quality and release gates

## Declarative engine

All five curriculum specs render through `reel.py` with the shared design system and Heart profile. The tool validates each spec and its visual states before synthesis. It aligns internal caption breaks against local speech recognition of the normalized AAC soundtrack and derives the first cue of each beat from the audio assembly clock. One frame timeline drives the burned captions, SRT, code highlights and optional cue-anchored events. The media gate checks the finished package, including a full decode and subtitle reading speed.

The current review sampled exported animation states around commit, response loss, duplicate charge, replica application and quiz reveals. It also checked two writes of the same stock value, two separate SQL decrements, broker redelivery after a lost acknowledgment, and the response from a unique insert before acknowledgment. Review the complete videos on a phone and listen through the narration before publication. Word match counts measure recognition agreement with the authored script. Human review covers perceptual cue timing, pronunciation and narration quality.

The diagram motion review checks that the viewer can tell request from reply, that paths stay outside node cards, and that a lost reply stops before the caller. Arrival and loss labels describe the state visible in that frame. For the Lost Update pilot, sampled frames also check both stale reads, the second absolute write, the SQL line focus, the blocked writer, the final stock of eight and the prediction reveal. A local two-session PostgreSQL reproduction checks the database behavior separately from the animation. Record exact recognition and identify alternate spellings before treating a missing ASR match as a pronunciation error.

The curriculum tracker treats missing or altered package files as an incomplete render for the current spec. Manual review, approval and publication records belong to the exact package reviewed.

## v0.4 neural pilot (historical)

The new draft uses cached local Kokoro narration (`am_michael`), larger database labels, a pale diagram stage, more visible event markers, state changes on event arrival, clean phrase cuts, and a complete sidecar package. On this M2 Mac, the v0.4 render measured 62.633 seconds, 1080 × 1920, 30 FPS, H.264/AAC, 14 phrase-timed caption spans, -18.18 LUFS and -2.86 dBTP. All eight automated media checks passed. The 13 software tests passed. The API cost report is $0. The exact output is in ignored `drafts/` and is not part of Git.

The contact sheet was inspected at phone-like scale. Main headings, address values and the prediction choice are readable; small detail labels and footer remain modest. A local Whisper base.en transcript recognized the full technical story, including asynchronous replication, primary/replica routing and versions 41/42. ASR is a useful intelligibility check, not proof of natural delivery or precise pronunciation. The voice was not independently auditioned. Some movement is limited to one event marker and short transitions, so the reel is a stronger draft, not yet a professional creative release. The QA report therefore leaves publication attestations false.

Before release, listen through the entire video for technical pronunciation, accent, pacing and artifacts; inspect the full-motion video on a phone; verify subtitle timing by eye and ear; and check each claim against its cited source. Pass/fail metadata alone cannot approve publication.

## v0.3 pilot

Original replication-lag lesson, with illustrative versions 41 and 42, a prediction question, timeout/fallback trade-off and single-event packet animation. Versions are schematic ordered positions, not real PostgreSQL LSNs. Assumes one primary, asynchronous replication, no failover or conflicting updates, and reads on the same replication history.

Reference review: DDIA second edition Chapter 6, Synchronous Versus Asynchronous Replication and Reading your own writes. Public technical documentation: https://www.postgresql.org/docs/current/warm-standby.html. No protected source text is stored in this repository.

Historical results: 10 unit tests passed, all eight automated media checks passed on the corrected export (65.733 seconds, 1080x1920, 30 fps, H.264/AAC, 14 caption spans, -18.72 LUFS, -2.29 dBTP). The first v0.3 export failed the peak check and was corrected by attenuating and re-encoding the audio; the renderer's normalization target was also lowered for future runs. The exact corrected export is kept outside the public repository.

Reproduced on this Mac from checked-out source: 10 original unit tests passed. A fresh eSpeak render measured 65.733 seconds, 14 captions, -18.43 LUFS and -2.88 dBTP, with all eight automated media checks passing. This is a new render, not a byte-for-byte comparison with the historical corrected file.

    python -m unittest -v
    python pilot.py --output drafts/replication-lag.mp4
    python qa.py drafts/replication-lag.mp4 --output drafts/replication-lag.qa.json

The v0.3 render used phrase timing and the placeholder eSpeak voice. Its checks covered format and sampled visuals. It was a historical draft.

## Credit protection

The SQLite ledger caps authoring at $5 across the pilot, $1 per reel and $0.50 per request. A live request requires a fresh pricing and funding attestation, explicit activation and a reservation for the full model context and output limit. The client settles trusted usage and retains an unresolved reservation after ambiguity. Only connection failures before dispatch can retry. Verify provider billing controls independently. See [AUTHORING.md](AUTHORING.md).

## Ownership and release process

Project developer owns original curriculum, scripts, claim checking, animation, editing, automated and qualitative QA, and draft packages. Owner retains account access, key configuration, spending approval and manual publishing. Do not ask the owner to perform routine engineering review. Stop at blockers requiring inaccessible local hardware or credentials. No bulk generation until a high-quality pilot and the actual API cost controls have been verified. No claim of equivalent learning to reading the whole book without evidence.
