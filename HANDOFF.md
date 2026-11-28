# ReelEngine handoff — 2026-11-29 (Asia/Kolkata)

## Current implementation

The shared engine is `reel.py`. It renders the converted replication-lag lesson and the original payment-idempotency lesson from JSON. `episodes/episode.schema.json` defines version 1. The loader checks claims, sources, quiz pairs, node references and event order. Shared Pillow components show state cards, packet arrivals and losses, and prediction reveals. The legacy `pilot.py` command remains available.

The latest diagram pass adds rounded paths, separate request and reply lanes, arrowheads that move with the message, and clear delivery and drop indicators. Archify's route tracing informed the presentation. The shared renderer implements the motion directly in Pillow. An optional `pending` event label describes the message before its outcome.

Both episodes reuse the existing cached `am_michael` Kokoro voice. The Mac's existing FFmpeg, voice models, whisper.cpp, and Whisper base.en model were reused. The only new Python requirement was `jsonschema` and its dependencies. Encoding happens before alignment, and the same normalized AAC track goes into the MP4. There were zero API requests and $0 API spend. The legacy ledger and its spending caps remain in place.

## Measured results

| Local video | Duration | Cues | Script words matched | Loudness | True peak | Media checks |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `drafts/replication-lag/replication-lag.mp4` | 70.30 s | 22 | 184/189 | −18.05 LUFS | −2.88 dBTP | 8/8 |
| `drafts/payment-idempotency/payment-idempotency.mp4` | 73.50 s | 20 | 179/181 | −18.14 LUFS | −2.88 dBTP | 8/8 |

Both deliver 1080 × 1920 H.264 at 30 FPS and AAC narration. Both contain a matching SRT, a 1080 × 1920 cover, an Instagram caption, references with claim mappings, objectives with prerequisites and trade-offs, a quality report, and an API cost report. All 19 unit tests passed. The two updated exports have the same AAC payload hashes and SRT file hashes as the prior exports. Extracting the AAC audio from the finished MP4 and running the same recognizer reproduced the cue boundaries to the frame in both episodes during the prior review. Fastest cues measured 16.56 and 16.46 characters per second, respectively. An independent accuracy measurement would require audited speech timings.

## Review and limits

Sampled rendered frames verified separate request and reply lanes, replica write delivery, the lost reply turning from a moving arrow into a break marker, and the charge count staying at one on a same-key retry. The payment render spells out INR to fit the available font. The cited PostgreSQL, MongoDB, Stripe and AWS references support the narrated scenarios. The examples assume a healthy primary or an idempotent payment endpoint with an active retry window, as documented in their specs.

Both packages are draft material with `publish_ready: false`. Complete phone playback, perceptual narration review and exact subtitle timing still need qualitative review. The current component library covers flows with up to three nodes, card comparisons and quizzes. Frame events are timed as fractions of their beat. Cue timing uses local recognition estimates and the assembled audio clock. Publishing remains manual.

The previous v0.4 pilot package and voice comparisons remain local. See README.md to render, QUALITY.md for the release criteria, and ARCHITECTURE.md for how the components fit together.
