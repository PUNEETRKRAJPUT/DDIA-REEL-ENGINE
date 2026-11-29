# ReelEngine handoff — 2026-11-29 (Asia/Kolkata)

## Launch tranche 007–009

Ran the approved `launch-007-009` scope with Astra High for scripts and Sol Medium for storyboards and advisory verification. Nine requests settled at **$0.627110** total, based on provider-reported token usage and verified Standard rates. There were **zero paid retries** and zero unresolved reservations. The pilot ledger now shows **$0.978717** settled and **$4.021283** remaining. The tranche is closed and its private activation file has been archived. [OpenAI pricing](https://developers.openai.com/api/docs/pricing)

### First attempts and editorial work

| Episode | Script gate | Storyboard gate | Advisory gate | Settled authoring |
| --- | --- | --- | --- | ---: |
| [007 Write Skew](http://127.0.0.1:8765/#/episode/write-skew/studio) | Passed untouched | Passed | All 5 claims supported | $0.194172 |
| [008 Deadlocks and Safe Transaction Retries](http://127.0.0.1:8765/#/episode/deadlocks/studio) | Passed untouched | Passed | 7 supported, 1 uncertain on the lost reply | $0.224427 |
| [009 B-tree Lookups](http://127.0.0.1:8765/#/episode/btree-lookups/studio) | Passed after one deterministic cue split | Failed card-count and font-fit checks | All 7 claims supported after the layout repair | $0.208511 |

The original paid payloads and receipts are preserved under `drafts/launch-007-009/live/`. Two of three storyboards passed the first complete structural check. All episodes needed local production edits. Write Skew distinguishes staged flags from the committed count, adds the Serializable replay and makes the roster lock wait, release and recount legible. Deadlocks clarifies the abort, lock handoff, missing reply and alert deduplication. B-tree adds the missing hook card, shortens split-card labels, separates a point lookup from a new range, stages the plan comparison, and tests a three-leaf scan in the final quiz. The Pillow, Heart 0.98× and Beyond / CRUD configuration is unchanged.

### Independent technical evidence

- **Write Skew:** PostgreSQL 18.7 reproduced two disjoint commits leaving zero responders at Repeatable Read. Serializable left one responder after a `40001`. An independent retry saw one and kept the final responder available. The shared lock variant waited, then a separate Read Committed statement saw the updated roster. A three-responder test confirmed the quiz's conditional sign-off. [Transaction isolation](https://www.postgresql.org/docs/19/transaction-iso.html) · [Explicit locking](https://www.postgresql.org/docs/19/explicit-locking.html)
- **Deadlocks:** The illustrated victim received `40P01`. The survivor committed balances of 9 and 11, and a full retry restored both to 10. In the ordered version the second writer waited on bin 7 before both committed. Sol's original uncertain verdict remains intact. The revised spec adds evidence for the distinction between a confirmed abort and an unobserved COMMIT outcome. A separate lookup saw no move ID while the transaction was in flight and saw both the ID and the stock update after commit. Disconnecting with an open transaction exposed neither change. The database experiment checked those outcomes directly. The lost-reply packet is illustrated in the video. A separate local fact-check and exact-spec review approved the revised candidate after the original live gate rejected it. [Deadlocks](https://www.postgresql.org/docs/19/explicit-locking.html#LOCKING-DEADLOCKS) · [Retry handling](https://www.postgresql.org/docs/19/mvcc-serialization-failure-handling.html) · [Message flow](https://www.postgresql.org/docs/19/protocol-flow.html) · [COMMIT](https://www.postgresql.org/docs/19/sql-commit.html)
- **B-tree:** The exact and ordered ten-key queries used an Index Scan. The unordered query covering 49,000 of 50,000 rows chose a Seq Scan. The illustrated separators and leaf boundaries differ from the physical test index. `pageinspect` located boundaries between keys 366/367 and 732/733. The ordered 364–735 test crossed all three leaves and reported 372 rows with one index search. [B-tree implementation](https://www.postgresql.org/docs/19/btree.html) · [Index ordering](https://www.postgresql.org/docs/19/indexes-ordering.html) · [Using EXPLAIN](https://www.postgresql.org/docs/19/using-explain.html)

### Final packages

| Episode | Runtime | Captions | Exact ASR matches | Final render and audit | Total render time | Elapsed from first stage | Cues touched versus provider |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 007 | 76.8 s | 21 | 159/174 | 47.06 s | 103.34 s | 892.75 s | 7 |
| 008 | 78.8 s | 18 | 180/189 | 60.54 s | 128.47 s | 549.26 s | 2 |
| 009 | 75.2 s | 21 | 186/195 | 58.27 s | 58.27 s | 463.83 s | 7 |

Elapsed times include generation, technical checks, editing and rendering. Work overlapped across episodes, and the tranche took 20 minutes 22 seconds from its first stage to its last verified render. “Cues touched” counts both rewrites and caption-boundary changes. The ledger recorded 28,520 input tokens and 23,276 output tokens across the nine requests, with reasoning included in output. Detailed receipts, separate advisory and local review records, rendered-frame samples and aggregate metrics are in `drafts/launch-007-009/`. The aggregate report is `launch-report.json`.

All 74 tests passed, all nine tracked specs passed schema and layout, and each new package passed 8/8 media checks. Studio serves the tracked script, video, cover, subtitles, sources, independent review and stage costs for all three. The export samples showed distinct prediction and reveal states. A second local speech decode recovered the rephrased Deadlocks instruction to suppress duplicates and the main B-tree terminology. It transcribed “write skew” as the homophone “right skew” after the narration polish, while the captions and graphics carry the correct spelling. Continuous listening and phone playback remain open before manual publication.

## MVCC promoted and launch tranche prepared

**006 MVCC is the sixth tracked production spec.** Promoted the stronger, independently reviewed Astra High lesson about two prices in one quote. Checked the selected script hash, the advisory review scope, the final independent review digest and all passing media artifact hashes before promotion. The tracked spec digest is `99989aa624252a3e3b53061f52a4756acb5e971c56cc757831539b41b16d1361`. The local Studio package digest is `eae89bf1e4365221c1281d2302c2a6a3371fb0905abe7f95728def954d78d92a`.

[MVCC in ReelEngine Studio](http://127.0.0.1:8765/#/episode/mvcc/studio) shows the script, storyboard, sources, video, cover, subtitles, media report, independent technical review and three settled stage costs totaling **$0.158476**. Broader MVCC experimentation accounts for **$0.291920** in the ledger across all runs. The promoted package reuses the 78.00-second export with 19 captions and 8/8 media checks. It inherits the prior sampled-frame review. Continuous listening and phone playback remain open, and publication stays manual.

Provisional authoring is Astra High for scripts and Sol Medium for storyboards and advisory checks. The new schemas enumerate manifest IDs and the script compiler assigns canonical claim IDs. Shorter field limits catch common overflow before compilation, and the existing Pillow preflight checks actual text widths. State checks require current before values and a visible change on release. Independent source review still adjudicates claims, animation and quiz. Heart at 0.98× and the Beyond / CRUD identity carry forward.

| Episode | Prepared lesson | Local PostgreSQL 18.7 result |
| --- | --- | --- |
| 007 Write Skew | The final responder stays on call after a Serializable retry rereads the shared roster. Compare retries with a shared row-lock protocol. | Both disjoint writes committed at Repeatable Read and left zero available. Serializable returned `40001` for one transaction and left one available. |
| 008 Deadlocks | Follow opposite bin transfers from staged debits through a wait cycle, rollback and retry. Compare consistent lock order with waiting. | One request received `40P01`. The survivor left balances 11 and 9. A full retry restored both to 10. |
| 009 B-tree Lookups | A parcel console descends to one key or starts at the lower bound and follows ordered leaves. An unordered bulk export illustrates the selectivity trade-off. | Equality and the ten-row ordered range used `parcels_lookup`. The 49,000-of-50,000 unordered range used a sequential scan. |

Briefs are in `curriculum/roadmap.json`. Write Skew and Deadlocks use the existing pinned transaction evidence and network-isolated reproduction. B-tree has new primary-source notes and `fixtures/authoring/storage/btree-lookups/reproduce.sql`. Query plans are observations from this fixture. [Isolation](https://www.postgresql.org/docs/19/transaction-iso.html) · [Deadlocks](https://www.postgresql.org/docs/19/explicit-locking.html#LOCKING-DEADLOCKS) · [Retry handling](https://www.postgresql.org/docs/19/mvcc-serialization-failure-handling.html) · [B-tree implementation](https://www.postgresql.org/docs/19/btree.html) · [Using EXPLAIN](https://www.postgresql.org/docs/19/using-explain.html)

`python author.py quote-production` computes **$1.868745** in worst-case reservations for nine requests if all input counts fit. Per-stage ceilings are $0.422180 for script, $0.105545 for storyboard and $0.095190 for advisory verification, or $0.622915 per episode. Proposed owner authorization is **up to $3 incremental**. The ledger holds **$0.351607** settled, **$4.648393** remaining and zero unresolved reservations. The $0.50/request, $1/episode and $5 pilot caps remain in place. Requests cannot be retried under this scope. [OpenAI pricing](https://developers.openai.com/api/docs/pricing)

All **74 tests** and all **six tracked production layouts** passed. An offline Deadlocks fixture replay passed the new strict script, storyboard and advisory payload checks, using deterministic claim IDs. Schema-compatible provider output and first-attempt quality remain unmeasured for the new profile. Existing offline Write Skew and Deadlocks packages remain available in Studio.

At this staging milestone the tranche was inactive and incurred zero spend. The approved execution and reconciled ledger appear above.

## GPT-6.2 MVCC quality benchmark

**Selected Astra at high effort for the MVCC script, then Sol at medium effort for storyboard translation and advisory verification.** The same objective, source bundle, prompt, strict output schema and 8,192-token generation allowance were used for all four script trials. The educational review scored masked scripts on mechanism, assumptions, story and production use, trade-offs, animation readiness, and retrieval or transfer. It evaluated one script per setting. [Astra model card](https://developers.openai.com/api/docs/models/gpt-6.2-astra) · [Sol model card](https://developers.openai.com/api/docs/models/gpt-6.2-sol)

| Script model | Score | Spoken words | Of output, reasoning tokens | Latency | Settled |
| --- | ---: | ---: | ---: | ---: | ---: |
| Sol medium | 28/30 | 190 | 707 | 26.96 s | $0.026094 |
| Sol high | 27/30 | 200 | 1,515 | 35.29 s | $0.034514 |
| Astra medium | 26/30 | 165 | 0 reported | 23.12 s | $0.067934 |
| Astra high | 29/30 | 184 | 1,284 | 57.59 s | $0.122854 |

Four responses completed and all four met the narration length gate. Zero passed the full strict script gate on the first attempt. Each used exact quoted evidence with source URLs in place of the manifest IDs. A deterministic exact-URL and exact-quotation mapping recovered three scripts. Sol medium still had two underscored claim IDs that violate ReelEngine's slug schema. Astra high offered the strongest story and transfer question. It opens on two prices in one quote and then moves the writer's commit to after `BEGIN` and before the first `SELECT`. Its quiz tests whether the viewer can apply the snapshot boundary to that different timing.

Sol's storyboard needed local text-fit edits and a correction to display the statement snapshot as reader state. Its advisory verification supported all four claims and raised six issues. Independent review resolved them against PostgreSQL's documentation and a PostgreSQL 18.7 replay. The corresponding reads returned 12 then 15 at Read Committed, 12 twice at Repeatable Read, and 15 twice when the writer committed between `BEGIN` and the reader's first query. The final storyboard shows the intervening commit, and the quiz reveal holds 0.65 seconds after the answer. The selected 184-word narration received zero local rewrites. [PostgreSQL isolation](https://www.postgresql.org/docs/19/transaction-iso.html#XACT-REPEATABLE-READ) · [Routine VACUUM](https://www.postgresql.org/docs/19/routine-vacuuming.html#VACUUM-FOR-SPACE-RECOVERY)

The benchmark settled **$0.287018** across six generation requests, with zero retries and zero unresolved reservations. The finalist's three stages cost **$0.158476**. The MVCC ledger total including its previous attempt is $0.291920. The pilot ledger now totals $0.351607. The largest request hold was $0.360920. The existing Responses Write key could use the free input count endpoint. The provider count matched reported input on all six requests. The new bound reserves a framing allowance, the highest documented cache-write price, and all output including reasoning. Settlement uses the recorded cache usage and standard rates. The benchmark is closed. [Input-count billing](https://help.openai.com/en/articles/4936856-understanding-and-counting-tokens) · [Pricing](https://developers.openai.com/api/docs/pricing) · [Prompt caching](https://developers.openai.com/api/docs/guides/prompt-caching)

The 78.00-second draft in `drafts/model-benchmark/videos/mvcc/` used the existing Heart and Pillow renderer. Its 19 cues matched 168 of 184 script words in the local recognizer, and it passed 8/8 media checks. The full local render and audit took 67.81 seconds. Sampled frames show the commit and both outcomes. Continuous listening, phone playback and learner retention remain unmeasured. Studio API usage shows the model recommendation, gates, scores and reconciled ledger costs. The render appears as an additional read-only benchmark variant alongside the earlier offline draft.

## ReelEngine Studio

The local-first dashboard is running at [127.0.0.1:8765](http://127.0.0.1:8765/). Launch it with `python -m studio` from the existing engine environment after installing `requirements-studio.txt`. It shows the 15-lesson sprint, 14 proposed modules, eight current draft reels, and historical render packages. MVCC, Write Skew and Deadlocks are labeled as offline transaction drafts with their independent technical review records. The failed live MVCC attempt remains visible on Overview and API usage.

Studio reads the curriculum, verified artifact hashes, existing review records, and authoritative ledger. Production invokes the existing Pillow engine with Heart at 0.98×. It validates or renders tracked production specs, with one local worker and a cancellable queue. Review records require separate technical and playback notes and apply to the exact package digest. Publishing is manual. The ledger showed five requests, $0.064589 settled, zero pending reservations and $4.935411 remaining under the $5 pilot cap. Studio made zero API requests.

Browser checks played all eight current drafts with selectable English tracks. A dashboard-run Lost Update validation took 1.11 seconds and the local render took 40.54 seconds. Its 85.30-second export passed all eight media checks. The current output lives in `drafts/studio-production/lost-update/`. All 60 tests and five production layout validations passed. Tests exercised cross-origin writes, Host validation, safe media paths, byte ranges, the read-only ledger, queue cancellation, required review notes, and stale approval invalidation.

The pinned Impeccable Codex skill was installed and used for source and rendered checks. The final desktop and phone-width scans reported only the bundled Inter font advisory. The 390 px browser checks found no page-wide horizontal overflow. [Studio operations](studio/README.md) and [design audit](studio/AUDIT.md) document setup, browser evidence and remaining limits. Screenshots are in `drafts/studio-audit/`. Offline drafts support playback and review in Studio. The production queue takes tracked specs from `episodes/`.

## Production motion and live authoring result

Pillow is the permanent renderer. Its split-node routes now curve into the ports. Waits stop short of the destination and retain a pause marker. Separate waiting routes remain visible during a deadlock. Lost Update shows Worker B waiting with stock at 9, Worker A committing and releasing the lock, then Worker B resuming the same route and updating stock to 8. SQL dissolves into the diagram over 0.24 seconds inside the stage. Caption timing and emphasis use the existing frame clock. Quiz takeaways appear on reveal so the prediction hold does not give away the answer. The HyperFrames prototype stays in the isolated local comparison workspace.

**The approved live series stopped at its first stage.** GPT-5.4 mini returned a parseable MVCC script in 9.359 seconds. It had 99 spoken words against a minimum of 150 and would have needed at least 51 more. Independent source review supported the three statements about row versions, snapshot boundaries and vacuum eligibility. The narration also jumped from a lost-update hook to snapshot visibility without showing which versions two readers saw. The script received zero manual changes. Storyboard, live technical verification, and later lessons received zero paid requests. The live acceptance result is 0/1 at the script gate. [MVCC](https://www.postgresql.org/docs/19/mvcc-intro.html) · [Isolation](https://www.postgresql.org/docs/19/transaction-iso.html) · [Vacuum](https://www.postgresql.org/docs/19/routine-vacuuming.html#VACUUM-FOR-SPACE-RECOVERY)

The single request used 1,100 input tokens, zero cached tokens and 906 output tokens. It settled at **$0.004902** at verified standard rates after reserving $0.309216. The pilot ledger now records $0.064589 in settled usage with zero unresolved reservations. There were zero retries. No further paid production is authorized by this run. The provider response, token receipt and aggregate report are in `drafts/transactions-live/`. [Model and pricing](https://developers.openai.com/api/docs/models/gpt-5.4-mini)

All three lessons were completed locally using the independently reviewed, original offline scripts and storyboards in `fixtures/authoring/transactions/`. The current motion renders, captions, covers, sources and reports are in `drafts/transactions-live/offline/videos/`. Each compiled and validated on the first offline attempt with zero new script edits. All three use Heart at 0.98× and have identical AAC and SRT payloads to their source-reviewed rehearsal packages.

| Offline episode | Runtime | Captions | Recognizer matches | Reviewed claims | Media checks | Render and audit |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 006 MVCC | 63.50 s | 20 | 135/153 | 4 | 8/8 | 49.01 s |
| 007 Write Skew | 68.20 s | 21 | 163/167 | 3 | 8/8 | 54.05 s |
| 008 Deadlocks | 68.70 s | 21 | 162/165 | 5 | 8/8 | 54.18 s |

Final render timings are wall-clock totals from concurrent local jobs. The fresh PostgreSQL 18.7 reproduction confirmed that the second read stayed at 500 under Repeatable Read and saw 550 at Read Committed, that two Repeatable Read commits violated the on-call rule while Serializable rejected one with `40001`, and that a confirmed `40P01` victim could retry the full transaction to restore both balances to 10. Contact sheets show the corresponding visual states and the separate quiz reveals. The MVCC transcript recognized “older row versions,” “Repeatable Read,” “Read Committed,” and “snapshot.” Its lower overall word match remains a listening-review item. Continuous listening and phone playback remain open. Publication is manual. [Isolation](https://www.postgresql.org/docs/19/transaction-iso.html) · [Deadlocks](https://www.postgresql.org/docs/19/explicit-locking.html#LOCKING-DEADLOCKS) · [Retry scope](https://www.postgresql.org/docs/19/mvcc-serialization-failure-handling.html)

The full Lost Update motion pilot is in `drafts/motion-production/lost-update/`, with the original Heart audio and SRT. It passed all eight media checks. All 54 tests and five existing episode layout validations passed.

## Local rendering backend comparison

**Keep the Pillow renderer for production.** HyperFrames ran locally and produced the smoother directional paths, a short SQL-to-diagram crossfade and a visible amber stop short of the database during the lock wait. The current renderer has larger database cards, stronger status labels and caption emphasis. The most useful change to carry forward is the blocked-route marker. The short trial favors a targeted motion improvement over maintaining a second production renderer.

The A/B uses frames 1094–1592 from Lost Update's existing script and SRT. Both 16.633-second exports use the production Beyond / CRUD colors, Inter and JetBrains Mono, and the same AAC payload cut from the cached Heart 0.98× production soundtrack. Both decode fully at 1080 × 1920, 30 FPS and 499 video frames, with byte-identical five-cue SRTs. Browser checks passed on both sides of every subtitle boundary, including reverse seeks, local font loading and caption fit. Sampled frames and the seek assertions show A writing 9, B waiting while stock remains 9, and B writing 8 after A commits. Both storyboard presentations use the last completed card state during a request. The commit cue appears before those cards settle, so a distinct lock-release event would make that short interval clearer. [PostgreSQL Read Committed behavior](https://www.postgresql.org/docs/19/transaction-iso.html#XACT-READ-COMMITTED)

| Backend | Runs | Median wall time | Median peak process-tree RSS |
| --- | ---: | ---: | ---: |
| ReelEngine / Pillow | 3 | 5.22 s | 382 MiB |
| HyperFrames 0.9.106 / two workers | 3 | 16.31 s | 1,999 MiB |
| HyperFrames 0.9.106 / one worker | 2 | 28.28 s | 1,331 MiB |

The three-run A/B alternated order on the M2 Mac with 16 GiB RAM, Node 24.17, installed Chrome 158 and FFmpeg 9.1. HyperFrames used software browser capture and H.264 at CRF 19. Pillow streamed RGB to libx264 with CRF 19 and four encoder threads. Timings include visual rendering and encoding and exclude shared audio prep and the identical final mux. RSS sums sampled resident memory across parent and child processes and may count shared pages more than once. In this setup, the two-worker browser renderer took 3.1× the wall time and 5.2× the sampled memory of Pillow. Hardware-accelerated capture, full-length scenes, cards, quizzes, and phone playback remain unmeasured.

| Project inspected | Local production fit |
| --- | --- |
| [HyperFrames](https://github.com/heygen-com/hyperframes) at `e113bfd` | Apache-2.0. The skills document seekable HTML, SVG, CSS and animation. The engine runs a Chromium capture loop and FFmpeg on Node 22+. Tested with native arm64 Node and installed Chrome. |
| [Remotion skills](https://github.com/remotion-dev/skills) at `a3f4098` | The skills contain frame-based interpolation, transitions, caption and render guidance. The React renderer supports local Chromium, with Node 16+ or Bun and macOS 15+ per the current docs. The skills checkout has no standalone license file. Remotion's separate source-available runtime license provides free eligibility for individuals and teams of up to three. [Setup](https://www.remotion.dev/docs/) · [License](https://www.remotion.dev/docs/terms) |
| [Higgsfield Video Engineer](https://github.com/higgsfield-ai/higgsfield-video-engineer) at `082bfd7` | MIT. The skill drives a JSON scene and WGSL path tracer through Chrome WebGPU, using Metal on Mac. Setup checks Node 22.12+, installs two pinned JS packages with lifecycle hooks disabled, and offers optional Python asset tools. FFmpeg assembles video. Relevant to 3D shots and heavier than the two-dimensional database diagrams require. |
| [Open Higgsfield Skills](https://github.com/mojomast/open-higgsfield-skills) at `5a1a2d4` | MIT skill pack with separate workflow and model terms. The director and Python client submit ComfyUI graphs, with independent FFmpeg assembly. The published draft and standard GPU tiers are 16 and 24 GB, against this Mac's 16 GiB of total unified memory. Model installations and Apple GPU feasibility remain untested. [Third-party licenses](https://github.com/mojomast/open-higgsfield-skills/blob/5a1a2d492540d349a2d84d413e4b71f88aa94519/THIRD_PARTY_LICENSES.md) |

The isolated HyperFrames install reviewed the upstream Bun dependency and pinned Chrome scripts, then installed exact npm version 0.9.106 with lifecycle scripts disabled. The other installers were inspected where present. The render subprocess used a temporary home, scrubbed environment, blocked access to the Mac user's home and Keychain, telemetry opt-out, and loopback-only network access. Installed package files used about 110 MiB. No external generation service, model download, or account credentials were used.

The backend prototype retained the existing episode JSON. A local exporter resolved validated beats, cue times and state events to frames before HTML saw them. The prototype implements the selected code/flow sequence and three slots. An optional production backend would need parity for the remaining primitives and layouts, plus pinned Chrome and browser regression checks. Canonical JSON, Heart, alignment and media QA can stay in Python. This benchmark does not justify that additional dependency.

Outputs and reproducible prototype sources are local in `drafts/backend-comparison/`. Start with `side-by-side.mp4`, `comparison.png`, `performance.json`, `media-checks.json` and `browser-checks.json`. At the benchmark milestone, all 51 tests and all five production layout validations passed. API expenditure for the backend trial was $0.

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

The staged live policy `transactions-006-008` used `gpt-5.4-mini-2026-03-17` and a $3 incremental cap above the $0.059687 baseline. Nine maximum reservations totaled $2.817504, or $0.939168 per episode. It permitted one dispatch per stage. The approved attempt and early stop are recorded above.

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
