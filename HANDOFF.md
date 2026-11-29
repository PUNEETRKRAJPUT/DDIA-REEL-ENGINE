# ReelEngine handoff — 2026-11-29 (Asia/Kolkata)

## AI authoring milestone

`author.py plan` selects objective 005, which covers two simultaneous bookings under PostgreSQL Read Committed and a unique slot key. Separate generation and technical verification commands accept pinned, locally stored source notes and optional context files. The verifier's citations must match the pinned evidence, and the authoring render requires a separate review record tied to the exact spec, evidence and critique. A source-backed fixture review demonstrates this gate. It is a simulated independent approval for the demo.

The complete offline run used mock Responses payloads for generation and verification, then rendered through `reel.py`. The demo is `drafts/authoring-proof/videos/transaction-concurrency/transaction-concurrency.mp4`. It measures 66.70 seconds, 18 caption cues, 157/162 matched script words, −18.18 LUFS and −2.93 dBTP. It passed all eight media checks. Sampled frames show both empty reads, the duplicate before the constraint, the waiting insert and the skipped result after commit. Both repeat stage calls hit the persistent cache. The simulated ledger settled 5,760 microdollars across two mocked requests. Live API calls and spend were both zero.

Live authoring requires an explicitly activated stage, a dated OpenAI model snapshot, current owner-verified pricing and funding, and the persistent pilot ledger. The client reserves the full verified context at the input price plus the output limit, up to $0.50 per request, $1 per reel and $5 total. It settles trusted usage and caches the response atomically. A failed pre-dispatch connection may retry within the attempt cap. Other uncertain outcomes retain their reservation and block further spending. Provider pricing and funded balance are owner attestations. The owner will configure credentials after testing. See [AUTHORING.md](AUTHORING.md) for the offline demo and the setup.

The 37 tests cover duplicate and concurrent requests, cache reuse after restart, expired pricing, excessive usage, unresolved holds, bounded pre-dispatch retries, technical evidence and the review gate. All four production specs still pass validation and layout checks. The fixture episode stays outside `episodes/`, so the production tracker still reports four verified drafts and eleven planned lessons.

## Message Redelivery speech audit

The exported narration reproduced the original 157/174 exact word matches. Normalizing the spoken numbers and event ID to match recognizer spellings yielded 165/167. The two remaining differences were “an” versus “and” and “IDs” versus “ID.” The recognizer recovered the commit, acknowledgment, new channel, unique event ID, missing returned row, conflict handling, skipped reward, and external calls. These checks establish the recognizer retained those terms and their sequence. A listening review is still needed to judge pronunciation and delivery. The detailed comparison is in `drafts/message-redelivery/speech-review.json`.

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
