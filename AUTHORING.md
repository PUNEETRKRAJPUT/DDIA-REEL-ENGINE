# Author an episode

`author.py plan` selects the first roadmap objective without a production spec in `episodes/`. An approved production spec can be added there separately. The authoring workspace holds candidate files, evidence review and costs. A fixture run keeps the roadmap unchanged and produces a draft video.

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
