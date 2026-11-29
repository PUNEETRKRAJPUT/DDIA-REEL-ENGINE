#!/usr/bin/env python3
"""Run the approved, single-lesson GPT-6.2 authoring benchmark."""

import argparse
from copy import deepcopy
from dataclasses import replace
import subprocess
import sys
from time import monotonic

from author import LIVE_LEDGER, ROOT, ledger_usage, save
from authoring import (
    load_evidence, next_lesson, read_json, require_review, review_template, validate_candidate, validate_critique,
)
from authoring_api import (
    AuthoringError, BudgetedClient, COUNTED_MODELS, OpenAITransport, experiment_stage_id, load_pricing,
)
from authoring_v2 import (
    clean_script, compile_critique, compile_episode, response_format, script_prompt, storyboard_prompt,
    narration, validate_shape, verifier_prompt,
)
from budget import Budget, BudgetError, REEL_CAP, REQUEST_CAP, TOTAL_CAP
from credentials import load_api_key
from curriculum_progress import ROADMAP, read_roadmap
from episode import EPISODES, spec_digest

EXPERIMENT = "mvcc-gpt62-v1"
SLUG = "mvcc"
WORK = ROOT / "drafts" / "model-benchmark"
MANIFEST = ROOT / "fixtures" / "authoring" / "transactions" / SLUG / "evidence.json"
FUNDING = ROOT / "private" / "transactions-006-008-pricing.json"
BASELINE = 64_589
CAP = 3_000_000
SCRIPT_LIMIT = 8192
TRIALS = {
    f"{family}-{effort}": (f"gpt-6.2-{family}", effort)
    for family in ("astra", "sol") for effort in ("medium", "high")
}
BRIEF = (
    "Teach a working backend engineer to predict which committed row version a plain Postgres SELECT sees "
    "under Read Committed and Repeatable Read, and choose the right snapshot scope for a production task."
)
REQUIREMENTS = (
    "Use one original, concrete production scenario and one named row, with a starting value, a writer "
    "committing a specific change between two reader queries, and the two different outcomes in a replay. "
    "Use the same primary and ordinary SELECTs. State when each snapshot is established. Explain how both "
    "outcomes can be correct and why older versions can remain visible. Contrast choosing one consistent "
    "view for a multi-query task with preferring fresher queries, and give a practical limit or trade-off. "
    "Use the quiz to ask for a prediction in the scenario, then explain the answer aloud. Speak terms and "
    "numbers naturally. Plan roughly twenty spoken cues of eight to ten words across the full lesson. "
    "Target 175–205 spoken words, with space for a memorable opening and an explanation in every section."
)


def context():
    roadmap = read_roadmap(ROADMAP)
    if (EPISODES / f"{SLUG}.json").is_file():
        episode = read_json(EPISODES / f"{SLUG}.json")
        lesson = {**next(row for row in roadmap if row["id"] == SLUG), "number": episode["number"]}
    else:
        lesson = next_lesson(roadmap, EPISODES, SLUG)
    return {**lesson, "objective": BRIEF}, load_evidence(MANIFEST)


def pricing_for(model, output_limit):
    # The existing verified pricing file supplies today's funding attestation and project.
    funding = load_pricing(FUNDING)
    spent, unresolved = ledger_usage()
    cap = min(BASELINE + CAP, funding.funded_microdollars, TOTAL_CAP)
    if unresolved or not BASELINE <= spent <= cap:
        raise AuthoringError("Benchmark ledger has unresolved usage or disagrees with the starting balance")
    rates = COUNTED_MODELS[model]
    return replace(funding, model=model, context_tokens=1_050_000, input_rate=rates[0],
                   output_rate=rates[1], max_output_tokens=output_limit, funded_microdollars=cap,
                   max_attempts=1)


def prompt_for_script(lesson, evidence):
    prompt = script_prompt(lesson, evidence)
    return [{**prompt[0], "content": f"{prompt[0]['content']} {REQUIREMENTS}"}, *prompt[1:]]


def pin_citation_ids(document, stage, evidence):
    """Normalize exact URLs with exact quoted text to a single pinned source ID."""
    validate_shape(document, stage)
    normalized = deepcopy(document)
    aliases = 0
    for claim in normalized["claims"]:
        for citation in claim["evidence"]:
            if citation["source"] in evidence or len(citation["quote"].strip()) < 16:
                continue
            matches = [key for key, source in evidence.items()
                       if source["url"] == citation["source"] and citation["quote"] in source["text"]]
            if len(matches) == 1:
                citation["source"] = matches[0]
                aliases += 1
    return normalized, aliases


def check_script_trial(trial, doc, evidence):
    first_error = None
    try:
        script, metrics = clean_script(doc, evidence)
        aliases = 0
    except AuthoringError as exc:
        first_error = str(exc)
        normalized, aliases = pin_citation_ids(doc, "script", evidence)
        script, metrics = clean_script(normalized, evidence)
    result = {"script": script, "metrics": metrics, "first_attempt_error": first_error,
              "pinned_source_ids_normalized": aliases}
    save(WORK / trial / "script.json", result)
    return result

def paid_stage(name, stage, model, effort, prompt, output_limit, folder):
    if (WORK / "closed.json").exists():
        raise AuthoringError("The approved MVCC benchmark is closed")
    pricing = pricing_for(model, output_limit)
    pricing.check()
    key = f"{stage}:{name}"
    request_id = experiment_stage_id(pricing.project_id, EXPERIMENT, SLUG, key) + "-1"
    plan_file = folder / f"{stage}-plan.json"
    plan = {"model": model, "effort": effort, "stage": stage, "request_id": request_id,
            "prompt_sha256": spec_digest(prompt), "max_output_tokens": output_limit}
    if plan_file.is_file() and read_json(plan_file) != plan:
        raise AuthoringError("This benchmark stage was already planned with different inputs")
    save(plan_file, plan)
    ledger = Budget(LIVE_LEDGER, existing=True, total=pricing.funded_microdollars,
                    per_reel=REEL_CAP, per_call=REQUEST_CAP)
    client = BudgetedClient(ledger, pricing, OpenAITransport(load_api_key(), activated=True,
                                                           project_id=pricing.project_id))
    doc, receipt = client.request(SLUG, key, prompt, output_format=response_format(stage),
                                  once=EXPERIMENT, effort=effort)
    response_file = folder / f"{stage}-response.json"
    if not receipt["cache_hit"] or not response_file.is_file():
        save(response_file, {"document": doc, "request": receipt})
    print(f"{name} {stage}: {receipt['usage']['input_tokens']} in, "
          f"{receipt['usage']['output_tokens']} out, "
          f"${receipt['usage_upper_microdollars'] / 1_000_000:.6f}", flush=True)
    return doc


def run(stage):
    lesson, evidence = context()
    if stage in TRIALS:
        doc = paid_stage(stage, "script", *TRIALS[stage], prompt_for_script(lesson, evidence),
                         SCRIPT_LIMIT, WORK / stage)
        checked = check_script_trial(stage, doc, evidence)
        print(f"Accepted script with {checked['metrics']['spoken_words']} spoken words "
              f"and {checked['pinned_source_ids_normalized']} pinned-source ID normalizations")
        return
    selection = read_json(WORK / "selection.json")
    winner = selection["script_trial"]
    if winner not in TRIALS:
        raise AuthoringError("Select a benchmark trial before downstream stages")
    selected = read_json(WORK / winner / "script.json")["script"]
    if selection.get("script_sha256") != spec_digest(selected):
        raise AuthoringError("The reviewed benchmark script changed")
    if stage == "storyboard":
        board = paid_stage(winner, stage, "gpt-6.2-sol", "medium", storyboard_prompt(selected, evidence),
                           8192, WORK)
        episode, metrics = compile_episode(selected, board, lesson, evidence)
        save(WORK / "episode.json", episode)
        save(WORK / "compilation.json", metrics)
        print("Storyboard passed episode schema and layout checks")
    elif stage == "verify":
        episode = read_json(WORK / "episode.json")
        validate_candidate(episode, lesson, evidence)
        result = paid_stage(winner, stage, "gpt-6.2-sol", "medium", verifier_prompt(episode, evidence),
                            6144, WORK)
        normalized, aliases = pin_citation_ids(result, "verify", evidence)
        critique = compile_critique(normalized)
        validate_critique(critique, episode, evidence)
        save(WORK / "advisory-episode.json", episode)
        save(WORK / "verification.json", {"critique": critique, "spec_sha256": spec_digest(episode),
                                         "pinned_source_ids_normalized": aliases})
        save(WORK / "review-template.json", review_template(episode, evidence, critique, "live"))
        print("Advisory verification recorded. Independent review is required.")
    elif stage == "render":
        episode = read_json(WORK / "episode.json")
        validate_candidate(episode, lesson, evidence)
        verification = read_json(WORK / "verification.json")
        advisory = read_json(WORK / "advisory-episode.json")
        if (verification["spec_sha256"] != spec_digest(advisory)
                or any(episode[key] != advisory[key] for key in ("id", "claims", "sources", "assumptions"))
                or narration(episode) != narration(advisory)):
            raise AuthoringError("Advisory verification no longer covers the episode's claims or narration")
        require_review(read_json(WORK / "review.json"), episode, evidence, verification["critique"], "live")
        spec_folder = WORK / "specs" / SLUG
        spec = spec_folder / "episode.json"
        save(spec, episode)
        start = monotonic()
        subprocess.run([sys.executable, str(ROOT / "reel.py"), str(spec), "--output", str(WORK / "videos")],
                       check=True)
        receipts = [read_json(path)["request"] for path in (
            WORK / winner / "script-response.json", WORK / "storyboard-response.json",
            WORK / "verify-response.json",
        )]
        save(spec_folder / "authoring-cost.json", {"mode": "live", "render_seconds": round(monotonic() - start, 3),
                                                  "live_requests_for_successful_stages": len(receipts),
                                                  "live_cost_upper_microdollars": sum(
                                                      item["usage_upper_microdollars"] for item in receipts)})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=(*TRIALS, "storyboard", "verify", "render"))
    parser.add_argument("--activate-api", action="store_true")
    args = parser.parse_args()
    if args.activate_api == (args.stage == "render"):
        parser.error("Explicit API activation is required only for the paid stages")
    try:
        run(args.stage)
    except (AuthoringError, BudgetError, OSError, ValueError) as exc:
        if isinstance(exc, BudgetError) and exc.__cause__:
            print(f"{type(exc.__cause__).__name__}: {exc.__cause__}", file=sys.stderr)
        parser.exit(1, f"benchmark: {exc}\n")


if __name__ == "__main__":
    main()
