# Author an episode

`author.py plan` selects the first roadmap objective without a production spec in `episodes/`. An approved production spec can be added there separately. The authoring workspace holds candidate files, evidence review and costs. A fixture run keeps the roadmap unchanged and produces a draft video.

## Structured transaction rehearsal

The structured path uses three separate responses for `script`, `storyboard` and `verify`. The first writes dialogue and a quiz against the pinned source notes. The second maps the accepted script to existing renderer components. Working Lost Update and Transaction Concurrency excerpts demonstrate hooks, explanatory narration and state transitions in the prompts. OpenAI's documented strict schema subset is used for those payloads. The renderer's full schema and preflight still run locally. [Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs)

The compiler requires 150–235 spoken words, a five-part lesson, distinct quiz choices, source excerpts that match the evidence and chronological cue-anchored events. It builds both quiz beats from one question and answer. Flow changes name their currently visible value and apply after the event completes. A wait cannot mutate the entity it is waiting on. A single local correction pass normalizes whitespace and reflows long captions at word boundaries. Other failures stop the stage and leave the original response for diagnosis. Technical equivalence between claims, diagrams and narration is checked independently.

Rehearse `write-skew` or `deadlocks` using the source-reviewed fixture directory. The fixture responses were written locally and the review records are tied to their exact compiled drafts. The historical MVCC fixture remains available using a separate `--episodes-dir` that contains only production specs 001–005.

```sh
lesson=write-skew
fixture="fixtures/authoring/transactions/$lesson"
work=drafts/transactions-rehearsal/verified
for stage in script storyboard verify; do
  python author.py --workspace "$work" --lesson "$lesson" "$stage" --fixture "$fixture" --evidence "$fixture/evidence.json"
done
python author.py --workspace "$work" --lesson "$lesson" render --allow-fixture-review \
  --evidence "$fixture/evidence.json" --review "$fixture/review.json" --output drafts/transactions-rehearsal/videos
python fixtures/authoring/transactions/reproduce.py
```

The reproduction uses a locally cached PostgreSQL 18 image with networking disabled. The three cases cover snapshot visibility, the cross-row invariant violation and a confirmed deadlock abort. Use the official sources and fresh independent review for any live candidate. Fixture results measure local gates and rendering.

## Counted GPT-6.2 benchmark

`benchmark_authoring.py` isolates the single-episode MVCC comparison. The four script trials use the same prompt, pinned sources, strict schema and 8,192-token output allowance. Each trial requires separate `--activate-api` and permits one dispatch. The optional storyboard and advisory verification stages require a recorded script selection. They use the same ledger and the same MVCC episode ID. A prior MVCC charge counts toward its $1 cap.

The GPT-6.2 Astra and Sol IDs use the published global Standard short-context prices. Before reserving, the client counts the exact text messages, strict output schema and reasoning setting through the free Responses input-token endpoint. It adds the larger of 256 tokens or 12.5% to that count, requires the bound to stay within 272,000 input tokens, and reserves against the most expensive documented cache-write rate and the full output limit. The output allowance includes reasoning. Actual ledger settlement uses the reported uncached, cached, 30-minute and 12-hour write counts and total billed output. A refused input count blocks generation. An unexpected model, tier or usage result preserves the hold. [Token counting](https://help.openai.com/en/articles/4936856-understanding-and-counting-tokens) · [Pricing](https://developers.openai.com/api/docs/pricing) · [Cache billing](https://developers.openai.com/api/docs/guides/prompt-caching)

Judge scripts on snapshot mechanism, assumptions, story and practical use, explicit trade-offs, animation readiness, and prediction or transfer value. Record first-pass gate success separately from the educational grade. The benchmark may convert an exact source URL and exact quotation to the unique pinned source ID before rerunning the original validator. Raw responses stay available for comparison. The independent technical review still checks the final spec, citations, SQL behavior and quiz before any renderer run.

## Controlled series quote

The provisional production profile in `author.py` uses GPT-6.2 Astra High for scripts and GPT-6.2 Sol Medium for storyboards and advisory technical checks. Run `python author.py quote-production` to check the settled ledger and quote the three prepared episodes without loading a key. The quote charges the full output allowance including reasoning and reserves at the highest published cache-write rates. [OpenAI pricing](https://developers.openai.com/api/docs/pricing)

Production schemas enumerate the exact pinned manifest IDs. The script compiler assigns claim IDs in declaration order and updates scene and quiz references together. It rejects duplicates and missing mappings. Storyboards get shorter field limits on split nodes and must pass Pillow's font-metric preflight. The compiler checks before values and requires a visible change at release. Independent technical review still adjudicates the narration, state transitions, source support and quiz before rendering. [Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs)

After explicit approval, refresh the private funding/pricing attestation for `launch-007-009` using the current ledger baseline, the $3 increment and the ordered IDs `write-skew`, `deadlocks`, `btree-lookups`. Use a single stable experiment ID and workspace. Each manually activated stage uses the pinned manifest in the corresponding fixture folder. The free exact input count must fall at or below its quoted stage ceiling before a request can be reserved. One dispatch is available for each stage and any unresolved reservation blocks spending. Promote each independently reviewed render into the tracked curriculum before starting the next lesson.

Render with the same experiment ID and `--output drafts/studio-production`, then add the exact validated spec to `episodes/`. Studio displays the technical review and settled authoring cost against that package and spec. Phone playback and publishing use the separate manual review milestones.

### Historical GPT-5.4 mini series

The private series pricing file records the dated model, verified standard rates, project, historical ledger baseline and three approved lesson IDs. Set `max_attempts` to one and cap the funded ledger at the baseline plus at most $3. Run `python author.py quote-series --pricing private/transactions-006-008-pricing.json` offline. Each lesson reserves separate bounds for script, storyboard and verification under the existing $1 reel and $0.50 request limits.

The `transactions-006-008` series stopped after its first stage. The stable stage key blocks another dispatch if the request body changes. Unknown request outcomes retain their hold. Each successful response records actual token usage, a separate charge bound and the local validation outcome. Render records elapsed production and rendering times and how many cues changed after compilation.

## Offline workflow

Use the same Python environment as the renderer. The fixture transport returns the checked-in candidate and critique through the same response parser, budget ledger and cache used by live requests. The fixture review demonstrates the approval gate with a separate, documented source check.

```sh
fixture=fixtures/authoring
work=drafts/authoring-proof
baseline="$work/before-episode-005"
mkdir -p "$baseline"
cp episodes/replication-lag.json episodes/payment-idempotency.json episodes/lost-update.json episodes/message-redelivery.json "$baseline/"
python author.py --episodes-dir "$baseline" plan
python author.py --episodes-dir "$baseline" --workspace "$work" generate --fixture "$fixture" --evidence "$fixture/evidence.json" --context "$fixture/context.txt"
python author.py --episodes-dir "$baseline" --workspace "$work" verify --fixture "$fixture" --evidence "$fixture/evidence.json"
python author.py --episodes-dir "$baseline" --workspace "$work" render --evidence "$fixture/evidence.json" --review "$fixture/review.json" --allow-fixture-review --output "$work/videos"
```

Repeat generation or verification with the same inputs to exercise the persistent cache. The simulated costs live in the fixture ledger. The output records $0 in live cost. This fixture run demonstrates the pipeline and its controls. Evaluation of live model output requires a separately activated pilot.

## Source material and review

Make an evidence manifest like [the fixture manifest](fixtures/authoring/evidence.json). Each entry points to a small UTF-8 evidence file beside the manifest. Record the public primary source URL and title, the reviewer who checked the passage against it, and the SHA-256 of the exact local file. Prefer original source notes. Use `--context` for optional editorial background. Keep private or protected material in ignored directories. For live generation, `--share-context` explicitly authorizes sending the named context files. Live generation or verification also sends the contents of the supplied verified evidence notes.

Generation writes `episode.json` only after validating the renderer schema, source links, claim coverage, originality against the supplied passages, and layout. Verification runs a separate prompt and checks each returned citation against the pinned evidence. Unsupported claims and unresolved issues block the authoring render. A rejected generation can be revised locally and validated before verification. Keep the original response and record the revision.

For an independent review, open the original sources, check each claim and the complete example, animation, narration and quiz. Copy `review-template.json` to a separate review file and fill in the reviewer, per-claim notes and the example review. If there are advisory issues, record a source-backed disposition for each one in the original order under `advisory_resolutions`. Fix any confirmed problems and redo verification and review against the revised candidate. Set the decision to `approved` after completing those checks. Render verifies the candidate, review and evidence digests. Rendering still produces a draft. The curriculum tracker handles publication approval separately.

## Live pilot setup

The owner verifies current standard-tier text rates, the dated model snapshot, its context limit, and the funded pilot allowance against the provider account and official documentation. Keep a single authoritative `private/ledger.sqlite` and keep its history across runs. Initialize it once using `python author.py init-ledger --confirm-new-pilot` only after confirming zero previous spend for the pilot. An existing ledger is reused. A missing or invalid ledger blocks live requests.

Save these fields in a private JSON pricing file.

- `model`, `context_tokens`, and `max_output_tokens` for the exact dated model snapshot.
- `input_usd_per_million` and `output_usd_per_million` as verified decimal strings. Use `currency: "USD"` and `service_tier: "default"`.
- `pricing_url` and `model_url` on official OpenAI domains.
- `project_id` for the dedicated OpenAI project. When set, it scopes the request header and cache identity.
- `funded_microdollars` for the total allocated pilot amount, including any recorded spend. It cannot exceed 5000000.
- `verified_on` and `expires_on` as ISO dates at most seven days apart. The verification covers pricing and funds.
- `max_attempts` optionally limits connection attempts to one through three. The default is two.

Run `python author.py quote --pricing private/authoring-pricing.json` for the worst-case cost per request. It uses the full model context at the standard input rate and the configured output limit at the standard output rate. The live client uses standard-tier text requests without tools. It disables truncation and takes no cached-token discount when settling costs. Verify account-level billing separately because local enforcement covers this ledger only.

On macOS, the live client reads the `reelengine-local` item from Keychain under service `com.reelengine.openai`. To provision it manually, run `python author.py store-key` in an interactive terminal and paste the project key into the hidden prompt. Use a restricted project key with only Responses Write. Keep the secret out of files, shell commands and Git. On other systems the client reads `OPENAI_API_KEY` from the environment.

After the owner explicitly approves a live experiment, use `--activate-api --pricing private/authoring-pricing.json` in place of `--fixture` for each approved stage. Reserve caps are $5 total, $1 per reel and $0.50 per request. The client retries only a failed connection before dispatch. It holds the full reservation and blocks other spending after an ambiguous result, including an HTTP error or missing usage. Use the logged request ID to reconcile against trustworthy provider records before settling that reservation. The render cost report covers rendering. `authoring-cost.json` and the SQLite ledger track authoring separately. Successful request receipts record the provider token counts and client API latency. Cached receipts reuse the token counts and omit latency.
