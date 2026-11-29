# ReelEngine handoff — 2026-11-29 (Asia/Kolkata)

## Current implementation

Fast-forwarded `main` to the ChatGPT authoring update at `d16647a`. Both contributed specs now render through `reel.py`, alongside replication lag and payment idempotency. The shared Pillow renderer handles all four with the existing cards, routes and quizzes. The legacy `pilot.py` command and SQLite spending safeguards remain available. The batch reuses the installed FFmpeg, Kokoro voice, whisper.cpp and local models. This work used zero API requests and $0 of API credits.

Lost Update now distinguishes the value read from the value computed by each worker, contrasts writing 9 twice with two SQL decrements, and keeps the product ID filter in the stock guard. The example assumes PostgreSQL Read Committed and one existing inventory row. Message Redelivery shows the reward commit, the lost acknowledgment, a new delivery channel, and the result of the attempted unique insert before the consumer acknowledges the repeated delivery. The reward and processed-event record share one database transaction. Narration spells out acknowledgment where speech recognition previously confused the shorthand.

## Measured results

| Local package | Duration | Cues | Script words matched | Loudness | True peak | Media checks |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `drafts/replication-lag/` | 70.30 s | 22 | 184/189 | −18.05 LUFS | −2.88 dBTP | 8/8 |
| `drafts/payment-idempotency/` | 73.50 s | 20 | 179/181 | −18.14 LUFS | −2.88 dBTP | 8/8 |
| `drafts/lost-update/` | 79.50 s | 22 | 177/183 | −18.15 LUFS | −2.89 dBTP | 8/8 |
| `drafts/message-redelivery/` | 73.00 s | 18 | 157/174 | −17.94 LUFS | −2.93 dBTP | 8/8 |

Every package includes the 1080 × 1920 H.264/AAC reel at 30 FPS, SRT, cover, Instagram caption, references, objectives, quality report and API cost report. The 21 tests passed. The shared batch validated and rendered all four specs. Sampled final frames confirm the stock changes, separate request and reply paths, lost acknowledgment and duplicate check. Re-running the same local recognizer on extracted AAC reproduced caption starts to the frame. Numerals and E7 account for most unmatched script tokens in Message Redelivery. Peak caption reading speeds on the two new reels are 16.15 and 17.03 characters per second. Recognition repeatability measures consistency on the exported audio. A complete listening and phone playback review is still needed for publication.

## Production and curriculum

- `python reel.py --all --validate` checks the four specs and their layouts.
- `python reel.py --all` renders them in episode order. Pass explicit JSON paths to render a subset.
- `python curriculum_progress.py` shows 4 verified renders and 11 planned lessons. Use `--json` for structured output. The shared sprint data lives in `curriculum/roadmap.json`.
- Review, approval and publication are explicit manual milestones tied to the spec and rendered files. All four exports remain drafts. The tracker checks hashes and ignores milestones from another package version. Local output and milestone files stay out of Git.
