# ReelEngine handoff — 2026-11-29 (Asia/Kolkata)

## Current state

The v0.3 GitHub `main` branch was fetched into the selected DDAI ENGINE workspace through the user's `github-personal` SSH alias. The project still renders with the original Python path. New source adds a replaceable, cached local Kokoro voice, larger diagrams, state changes when events arrive, clean phrase cuts, a private pilot package, and tests for cache reuse and invalidation. No API call, key or paid service was used.

## Measured results on this Mac

- Machine: Apple M2 MacBook Air, 16 GB RAM. FFmpeg 9.1, Python 3.12, Kokoro ONNX runtime and local Whisper base.en were installed with free local dependencies. Model files and samples are in `~/.cache/reelengine/`, outside Git. Both model assets matched their GitHub release SHA-256 digests.
- Baseline reproduction: all 10 original tests and all 8 media checks passed. New eSpeak render: 65.733 seconds, 14 captions, -18.43 LUFS, -2.88 dBTP.
- Neural pilot: 13 tests passed; all 8 media checks passed. Render: 62.633 seconds, 1080 × 1920, 30 FPS, H.264/AAC, 14 phrase captions, -18.18 LUFS, -2.86 dBTP.
- Local ASR recovered the narration's main technical wording. This is not a perceptual voice or exact alignment certification.
- API expenditure: $0; no API request was made.

## Local output

`drafts/replication-lag-pilot.mp4` is the current draft. The same stem has the thumbnail, Instagram caption, SRT, source references, objectives, quality report, cost report and render report. All are ignored by Git. The original downloaded v0.3 MP4 is untouched. Voice comparison samples for `am_michael`, `am_fenrir`, `bm_george`, `am_liam`, `hm_omega` and Apple `Aman` are under `~/.cache/reelengine/`.

## Quality status and limits

The main causal sequence and trade-offs were compared with PostgreSQL standby and MongoDB read-consistency documentation. Versions 41 and 42 are illustrative positions, not database-specific LSNs. The visual contact sheet shows improved hierarchy and larger values, but the animation remains relatively simple. Naturalness, Indian English fit, full-motion quality and exact pronunciation cannot be certified without listening and phone-screen review. `qa.py` correctly reports `publish_ready: false`. Phrase subtitles are timed from each generated WAV duration; they are not word-aligned.

The episode is still hardcoded. There is no validated declarative episode schema, general-purpose animation library, precise local forced alignment, sound design, OpenAI client or unattended batch pipeline. The SQLite budget ledger remains offline and is not an API safety guarantee until the future client, price table, retries, caching and activation gate are implemented and tested.

## Next priorities

1. Review the full pilot video on a phone and listen to the full narration. Fix any unnatural phrases and verify technical terms. Keep the release flag false until this is done.
2. Improve motion around the replication delay and read routing, then validate comprehension with target engineers. Consider Remotion only if the Python renderer cannot deliver the required animation quality.
3. Extract the hand-authored pilot into a validated data-only episode schema and prove reuse with a second episode. Add source-to-claim review records and better subtitle alignment.
4. Add opt-in API integration only after explicit approval and verified grant/pricing. Retain the $5 total and $1 per-reel ceilings.
