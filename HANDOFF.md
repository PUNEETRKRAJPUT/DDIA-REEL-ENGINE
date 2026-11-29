# ReelEngine handoff — 2026-11-29 (Asia/Kolkata)

## OpenAI API pilot setup

Created the dedicated global ReelEngine project in the linked API organization and verified that eligible promotional credits cover the pilot allocation. No billing or data-sharing changes were made. The project Limits page showed model and rate controls. It exposed no monthly spend control or hard limit, and the Alerts page required a spend limit before it would accept any thresholds. The $5 project limit and $1/$4 alerts remain unset. The local caps apply to requests made by ReelEngine through its ledger. [Credits benefit](https://help.openai.com/en/articles/20001626-api-credits-benefit-for-eligible-chatgpt-subscriptions) · [Project controls](https://help.openai.com/en/articles/9186755-managing-projects-in-the-api-platform)

Configured the ignored pricing file for `gpt-5.4-mini-2026-03-17` at $0.75 input and $4.50 output per million tokens. This dated snapshot supports Responses and has a 400,000-token context and 128,000-token model output limit. The client caps output at 8,192 tokens. The conservative reservation is $0.336864 per request and $0.673728 for two stages. At the offline fixture's 2,400 input and 4,200 output tokens per stage, the illustrative two-stage cost is $0.041400. The persistent pilot ledger has zero reservations and passed SQLite integrity checks. Pricing and funding attestation expires December 6. Refresh it before activating if it has expired. [Model card](https://developers.openai.com/api/docs/models/gpt-5.4-mini) · [API pricing](https://developers.openai.com/api/docs/pricing)

GPT-6.2 Sol and GPT-6.1 Terra offer more headroom for demanding work. Their verified full-context price exceeds the per-request cap. GPT-6 Luna is cheaper and aimed at high-volume tasks. The official cards list undated IDs for all three GPT-6 candidates. GPT-5.4 mini fits the existing dated-snapshot and reservation policy and has coding and reasoning capabilities appropriate for a source-grounded first experiment. Live technical quality and project model access are untested. [Sol](https://developers.openai.com/api/docs/models/gpt-6.2-sol) · [Terra](https://developers.openai.com/api/docs/models/gpt-6.1-terra) · [Luna](https://developers.openai.com/api/docs/models/gpt-6-luna)

The `reelengine-local` creation form is staged with Responses Write as its only enabled endpoint and a 30-day expiry. Chrome requires confirmation before creating the credential. The macOS client is wired for Keychain use and will fail closed if the item is missing. The first experiment still requires explicit owner approval. No live API calls were made. All 40 tests and four production spec and layout checks passed offline.

Structured Outputs could reduce invalid JSON after adapting the episode schema to OpenAI's supported subset. Keep evidence, claim and layout checks. Batch discounts asynchronous jobs by 50%, with up to 24 hours for completion. Keep the generation and verification stages individually approved and synchronous for the pilot. Web search can supply current citations at a metered cost. Keep pinned primary evidence and independent verification. Image and speech generation add metered services. The local renderer, Kokoro voice and transcription already support this pilot. The client continues to take no provider caching discount in its cost accounting. [Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs) · [Batch](https://developers.openai.com/api/docs/guides/batch) · [Search](https://developers.openai.com/api/docs/guides/tools-web-search) · [Images](https://developers.openai.com/api/docs/guides/image-generation) · [Speech](https://developers.openai.com/api/docs/guides/text-to-speech)

## AI authoring milestone

`author.py plan` selects objective 005, which covers two simultaneous bookings under PostgreSQL Read Committed and a unique slot key. Separate generation and technical verification commands accept pinned, locally stored source notes and optional context files. The verifier's citations must match the pinned evidence, and the authoring render requires a separate review record tied to the exact spec, evidence and critique. A source-backed fixture review demonstrates this gate. It is a simulated independent approval for the demo.

The complete offline run used mock Responses payloads for generation and verification, then rendered through `reel.py`. The demo is `drafts/authoring-proof/videos/transaction-concurrency/transaction-concurrency.mp4`. It measures 66.70 seconds, 18 caption cues, 157/162 matched script words, −18.18 LUFS and −2.93 dBTP. It passed all eight media checks. Sampled frames show both empty reads, the duplicate before the constraint, the waiting insert and the skipped result after commit. Both repeat stage calls hit the persistent cache. The simulated ledger settled 5,760 microdollars across two mocked requests. Live API calls and spend were both zero.

Live authoring requires an explicitly activated stage, a dated OpenAI model snapshot, current verified pricing and funding, and the persistent pilot ledger. The client reserves the full verified context at the input price plus the output limit, up to $0.50 per request, $1 per reel and $5 total. It settles trusted usage and caches the response atomically. A failed pre-dispatch connection may retry within the attempt cap. Other uncertain outcomes retain their reservation and block further spending. See [AUTHORING.md](AUTHORING.md) for the offline demo and the setup.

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
