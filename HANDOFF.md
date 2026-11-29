# ReelEngine handoff — 2026-11-29 (Asia/Kolkata)

## Structured transaction authoring

Archived the original live 005 response as a regression fixture. It had 52 spoken words, six self-routes, overlapping handoffs and quiz reveals without a prediction beat. The previous prompt expressed these constraints as instructions and attempted narration and animation in one response. The new path in `authoring_v2.py` separates the script, storyboard and advisory verification, uses excerpts from the original episodes as examples, and compiles the renderer JSON locally. One logged correction pass may normalize whitespace or split a caption at word boundaries. The gate rejects bad evidence, shallow narration, invalid routes or state preconditions, and invalid quizzes. Independent review remains required.

Prepared original offline drafts for 006 MVCC, 007 Write Skew and 008 Deadlocks. The PostgreSQL 18.7 reproduction observed 500 → 500 at Repeatable Read versus 500 → 550 at Read Committed, two disjoint commits violating the on-call rule at Repeatable Read, one `40001` abort at Serializable, and one `40P01` deadlock victim. A full retry restored both test balances to 10. The fixture review records link exact compiled specs to PostgreSQL documentation and those observed outcomes. [Snapshot and isolation semantics](https://www.postgresql.org/docs/19/transaction-iso.html) · [Deadlocks](https://www.postgresql.org/docs/19/explicit-locking.html#LOCKING-DEADLOCKS) · [Retry scope](https://www.postgresql.org/docs/19/mvcc-serialization-failure-handling.html)

All 51 tests and five existing production layouts passed. All three fixture rehearsals passed schema and layout on their first attempt. After inspecting the exported audio, revised six cues to speak “Postgres” and spell out the MVCC prices clearly. The tracked fixtures reproduce the final reviewed drafts. All exports use Heart at 0.98× and the unchanged Beyond / CRUD renderer.

| Offline draft | Runtime | Captions | Exact recognizer words | Cues edited | Final render | Rehearsal wall time |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 006 MVCC | 63.50 s | 20 | 135/153 | 4 | 45.53 s | 307.73 s |
| 007 Write Skew | 68.20 s | 21 | 163/167 | 1 | 46.57 s | 307.34 s |
| 008 Deadlocks | 68.70 s | 21 | 162/165 | 1 | 46.37 s | 305.18 s |

Wall time includes technical review, the first render and the pronunciation iteration. Each package in `drafts/transactions-rehearsal/videos/` passed 8/8 media checks and includes a contact sheet, source review and speech report. A second decode recovered the targeted technical terms. Exact matching counts numeric formatting and homophones as differences. Sampled frames were inspected. Continuous listening and phone playback remain open. This fixture rehearsal measures the pipeline, and the live experiment will measure provider generation and editorial effort.

The staged live policy `transactions-006-008` uses `gpt-5.4-mini-2026-03-17` and a $3 incremental cap above the current $0.059687 ledger balance. Nine maximum reservations total $2.817504, or $0.939168 per episode. It permits one dispatch per stage. Live provider acceptance, first-attempt generation quality and actual cost for this run await explicit owner approval. No live request was made during preparation.

## Beyond / CRUD hybrid production

Kokoro Heart is the default through `production-voice.json`, with the approved 0.98× rate, a 0.16-second beat gap, and local pronunciation overrides. The renderer reads the same profile for individual renders, local batches and authoring exports. `design-system.json` and [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md) define the new palette, licensed Inter and JetBrains Mono type roles, illustrated covers, portrait safe regions and pacing. The shared renderer gained progressive nodes, event-timed state changes, stage focus and short transitions, cue-anchored paths, SQL line highlighting, caption emphasis and event timeline marks.

Lost Update was the first full hybrid pilot. The finished story opens on the discrepancy, stages both stale reads and the overwritten stock, shows the update expression and result guard as readable SQL, and visualizes the second writer waiting before stock reaches eight. A two-session PostgreSQL 18.7 reproduction independently confirmed the stale writes, lock wait, relative decrement and zero-row guard. The pilot package is in `drafts/hybrid-pilot/lost-update/`. The selected deliverables include its MP4, cover, SRT, Instagram caption, contact sheet, technical review, media report and API cost.

Lesson 005, Transaction Concurrency, is now tracked in `episodes/`. The live experiment is complete as an AI-assisted episode. Both the original generation and separate verification match the settled ledger receipts, and the independent technical review matches the edited spec's digest. The raw live generation failed schema and layout checks and required a substantial local rewrite. The media experiment was separate. The revised publication package preserves the verified claims and adjusts only four hold lengths for Heart. The next uncovered objective is 006, MVCC.

All four historical billable requests reconcile with the persistent ledger. Generation was $0.008213, technical verification was $0.005178, the temporary voice test was $0.011616 and the image test was $0.034680. The total is $0.059687 with no unresolved reservations. The project dashboard showed $0.01 on the authoring key and $0.05 on the media key at its displayed precision. The temporary media key was revoked. This production run used local tools and incurred $0 in additional API charges.

All five exact packages are in `drafts/hybrid-production/`. Each includes a full-size cover, SRT, caption, source and objective sidecars, media and cost reports, a technical review, a speech review and a contact sheet. The collection summary records the verified hashes and ledger reconciliation.

| Episode | Runtime | Captions | Recognizer words | Peak chars/sec | Media checks |
| --- | ---: | ---: | ---: | ---: | ---: |
| Replication Lag | 66.90 s | 22 | 184/189 | 18.07 | 8/8 |
| Payment Idempotency | 70.90 s | 20 | 179/181 | 17.71 | 8/8 |
| Lost Update | 85.30 s | 25 | 191/196 | 16.84 | 8/8 |
| Message Redelivery | 69.70 s | 18 | 158/174 | 17.34 | 8/8 |
| Transaction Concurrency | 61.10 s | 21 | 149/155 | 16.50 | 8/8 |

All 43 tests and five layout checks passed. A second recognition pass on each finished AAC track recovered the targeted technical terms. For Lost Update, the narration uses “first worker” and “second worker” after the recognizer dropped an isolated letter, and treats its “Postgres SQL” spelling as the same technical term. Sampled frames confirmed state order, routes, SQL focus, captions and quiz reveals. Continuous by-ear playback and an Instagram phone preview remain unverified, so the packages are local drafts. The tracker reports five rendered and ten planned.

## One-episode live experiment

Created the restricted `reelengine-local` key, verified it in macOS Keychain, and ran the approved GPT-5.4 mini experiment for lesson 005. The experiment-wide cap was $1, with one attempt per stage and the original persistent ledger. There were two settled requests and zero retries. Requests used 982 bytes of original PostgreSQL reference notes, the episode schema, and the revised storyboard for verification.

| Stage | Input tokens | Output tokens | Estimated billable cost | Timing |
| --- | ---: | ---: | ---: | --- |
| Generate | 2,346 | 1,434 | $0.008213 | 7 s between provider timestamps, 10.03 s command wall time |
| Verify | 2,859 | 674 | $0.005178 | 5.046 s client API latency |
| Total | 5,205 | 2,108 | $0.013391 | 0 cached tokens |

The first response supplied a usable booking example and identified the relevant technical claims. Its 52-word script read as stage directions, its animation used self-routes and overlapping events, and it omitted a valid quiz setup. Preflight rejected it. A local editorial revision retained the booking race and technical sequence, expanded it to 155 spoken words, and rebuilt the motion and quiz. The paid verifier supported all six claims and raised four advisory issues. The independent review resolved each issue against the exact storyboard, primary documentation, and a local two-session PostgreSQL 18.7 reproduction. Both sessions read an empty slot. Distinct booking IDs committed without a slot constraint. Under the constraint the losing writer waited, returned zero rows after a competing commit, and inserted on rollback. The reproduction also accepted overlapping ranges with distinct start times. [Isolation](https://www.postgresql.org/docs/19/transaction-iso.html#XACT-READ-COMMITTED) · [Uniqueness](https://www.postgresql.org/docs/19/index-unique-checks.html) · [INSERT](https://www.postgresql.org/docs/19/sql-insert.html) · [Ranges](https://www.postgresql.org/docs/19/rangetypes.html#RANGETYPES-CONSTRAINT)

The original live pilot is at `drafts/live-experiment/videos/transaction-concurrency/`. Local render, alignment and media audit took 38.26 seconds. The 60.20-second video passed 8/8 checks, with 21 captions, 148/155 exact recognizer word matches, −18.19 LUFS, and −2.93 dBTP. The four manually authored comparison lessons ran 70.30–79.50 seconds and had 90.2% to 98.9% exact word matches. Sampled frames confirmed the race, wait, commit, skipped result and quiz reveal. The original response, verification, review and measured report are local. All 41 tests and the four layouts passed at that milestone. The experiment is closed.

## OpenAI API pilot setup

Created the dedicated global ReelEngine project in the linked API organization and verified that eligible promotional credits cover the pilot allocation. No billing or data-sharing changes were made. The project Limits page showed model and rate controls. It exposed no monthly spend control or hard limit, and the Alerts page required a spend limit before it would accept any thresholds. The $5 project limit and $1/$4 alerts remain unset. The local caps apply to requests made by ReelEngine through its ledger. [Credits benefit](https://help.openai.com/en/articles/20001626-api-credits-benefit-for-eligible-chatgpt-subscriptions) · [Project controls](https://help.openai.com/en/articles/9186755-managing-projects-in-the-api-platform)

Configured the ignored pricing file for `gpt-5.4-mini-2026-03-17` at $0.75 input and $4.50 output per million tokens. This dated snapshot supports Responses and has a 400,000-token context and 128,000-token model output limit. The client caps output at 8,192 tokens. The conservative reservation is $0.336864 per request and $0.673728 for two stages. At the offline fixture's 2,400 input and 4,200 output tokens per stage, the illustrative two-stage cost is $0.041400. The persistent pilot ledger starts with zero reservations and now holds the settled requests recorded above. Pricing and funding attestation expires December 6. Refresh it before activating if it has expired. [Model card](https://developers.openai.com/api/docs/models/gpt-5.4-mini) · [API pricing](https://developers.openai.com/api/docs/pricing)

GPT-6.2 Sol and GPT-6.1 Terra offer more headroom for demanding work. Their verified full-context price exceeds the per-request cap. GPT-6 Luna is cheaper and aimed at high-volume tasks. The official cards list undated IDs for all three GPT-6 candidates. GPT-5.4 mini fits the existing dated-snapshot and reservation policy and has coding and reasoning capabilities appropriate for a source-grounded first experiment. Live technical quality and project model access are untested. [Sol](https://developers.openai.com/api/docs/models/gpt-6.2-sol) · [Terra](https://developers.openai.com/api/docs/models/gpt-6.1-terra) · [Luna](https://developers.openai.com/api/docs/models/gpt-6-luna)

The `reelengine-local` key enables Responses Write as its only endpoint and has a 30-day expiry. The macOS client reads it from Keychain and fails closed if the item is missing. Any additional live run requires new owner approval.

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

- `python reel.py --all --validate` checks the five specs and their layouts.
- `python reel.py --all --output drafts/hybrid-production` renders in episode order. Pass explicit JSON paths to render a subset.
- `python curriculum_progress.py --output drafts/hybrid-production` checks the current batch. Use `--json` for structured output. The shared sprint data lives in `curriculum/roadmap.json`.
- Review, approval and publication are explicit manual milestones tied to the spec and rendered files. The tracker checks hashes and ignores milestones from another package version. Local output and milestone files stay out of Git.
