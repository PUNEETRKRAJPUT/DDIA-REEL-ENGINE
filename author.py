#!/usr/bin/env python3
"""Plan, generate, verify and render one curriculum episode."""

import argparse
from contextlib import closing
from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal
from difflib import SequenceMatcher
import getpass
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
from time import monotonic, time
import warnings

from authoring import (
    generation_prompt, load_evidence, next_lesson, read_json, read_text, require_review,
    review_template, validate_candidate, validate_critique, verification_prompt, WORD,
)
from authoring_api import AuthoringError, BudgetedClient, OpenAITransport, Pricing, load_pricing
from authoring_v2 import (
    OUTPUT_LIMITS, clean_script, compile_critique, compile_episode, narration, response_format,
    reject_weak_narration, script_prompt, storyboard_prompt, verifier_prompt,
)
from budget import Budget, BudgetError, REEL_CAP, REQUEST_CAP
from credentials import load_api_key, store_project_key
from curriculum_progress import ROADMAP, read_roadmap
from episode import EPISODES, spec_digest
from reel import write_json

ROOT = Path(__file__).resolve().parent
LIVE_LEDGER = ROOT / "private" / "ledger.sqlite"
SERIES_CAP = 3_000_000


def save(path, document):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".author-", dir=path.parent) as folder:
        staged = Path(folder) / path.name
        write_json(staged, document)
        staged.replace(path)


class FixtureTransport:
    """Wrap static fixture JSON in the same response contract used by the live client."""

    def __init__(self, path, model):
        self.path, self.model = path, model

    def send(self, stage, body, request_id):
        _ = request_id
        text = read_text(self.path / f"{stage}.json", maximum=262_144)
        output_tokens = (len(text.encode("utf-8")) + 3) // 4 if b'"type": "json_schema"' in body else 4200
        return {"status": "completed", "model": self.model, "service_tier": "default",
                "usage": {"input_tokens": 2400, "output_tokens": output_tokens,
                          "total_tokens": 2400 + output_tokens},
                "output": [{"type": "message", "role": "assistant",
                            "content": [{"type": "output_text", "text": text}]}]}


def ledger_usage():
    with closing(sqlite3.connect(LIVE_LEDGER.resolve().as_uri() + "?mode=ro", uri=True)) as ledger:
        return ledger.execute("""
            SELECT COALESCE(SUM(actual), 0),
                   COALESCE(SUM(actual IS NULL OR actual > maximum), 0) FROM reservations
        """).fetchone()


def series_policy(pricing, path):
    policy = read_json(path).get("experiment")
    if (not isinstance(policy, dict) or set(policy) != {"id", "lessons", "baseline_microdollars"}
            or not isinstance(policy["id"], str) or not policy["id"].strip()
            or not isinstance(policy["lessons"], list) or len(policy["lessons"]) != 3
            or any(not isinstance(lesson, str) or not lesson for lesson in policy["lessons"])
            or len(set(policy["lessons"])) != 3
            or type(policy["baseline_microdollars"]) is not int or policy["baseline_microdollars"] < 0
            or not 0 < pricing.funded_microdollars - policy["baseline_microdollars"] <= SERIES_CAP
            or pricing.max_attempts != 1 or not pricing.project_id
            or pricing.max_output_tokens < max(OUTPUT_LIMITS.values())):
        raise AuthoringError("Series pricing needs a fixed three-lesson scope, one attempt, project and $3 increment")
    spent, unresolved = ledger_usage()
    if unresolved or not policy["baseline_microdollars"] <= spent <= pricing.funded_microdollars:
        raise AuthoringError("Series ledger is unresolved or disagrees with the recorded baseline")
    return policy, spent


def client_for(args, stage=None, lesson=None):
    if args.fixture:
        today = date.today()
        pricing = Pricing("reel-fixture-v1", 128_000, Decimal(".15"), Decimal(".60"),
                          8192, 5_000_000, today, today + timedelta(days=1))
        if stage:
            pricing = replace(pricing, max_output_tokens=OUTPUT_LIMITS[stage], max_attempts=1)
        return "fixture", BudgetedClient(
            Budget(args.workspace / "fixture-ledger.sqlite"), pricing,
            FixtureTransport(args.fixture, pricing.model),
        )
    if not args.activate_api or not args.pricing:
        raise AuthoringError("Select --fixture or explicitly activate the API with verified --pricing")
    if args.context and not args.share_context:
        raise AuthoringError("Use --share-context to authorize sending the named local files")
    pricing = load_pricing(args.pricing)
    if stage:
        policy, _ = series_policy(pricing, args.pricing)
        if policy["id"] != args.experiment or lesson not in policy["lessons"]:
            raise AuthoringError("Explicit experiment ID and lesson must match the private series policy")
        pricing = replace(pricing, max_output_tokens=OUTPUT_LIMITS[stage])
    total = pricing.funded_microdollars
    ledger = Budget(LIVE_LEDGER, existing=True, total=total, per_reel=min(REEL_CAP, total),
                    per_call=min(REQUEST_CAP, total))
    transport = OpenAITransport(load_api_key(), activated=args.activate_api, project_id=pricing.project_id)
    return "live", BudgetedClient(ledger, pricing, transport)


def initialize_ledger():
    LIVE_LEDGER.parent.mkdir(parents=True, exist_ok=True)
    descriptor = os.open(LIVE_LEDGER, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    os.close(descriptor)
    Budget(LIVE_LEDGER)
    print(f"Initialized an empty pilot ledger at {LIVE_LEDGER}")


def v2_stage(args, lesson, evidence, folder):
    slug, stage = lesson["id"], args.command
    mode, client = client_for(args, stage, slug)
    script_file = folder / "script.json"
    if stage == "script":
        started = time()
        contexts = [read_text(path) for path in args.context]
        if sum(len(text.encode("utf-8")) for text in contexts) > 28_000:
            raise AuthoringError("Combined local context exceeds the input limit")
        prompt = script_prompt(lesson, evidence, contexts)
    else:
        record = read_json(script_file)
        if (record.get("mode") != mode or record.get("experiment") != args.experiment
                or record.get("evidence_sha256") != spec_digest(evidence)
                or record.get("script_sha256") != spec_digest(record["script"])):
            raise AuthoringError("Script, mode, experiment or evidence changed since generation")
        prompt = storyboard_prompt(record["script"], evidence)
    document, receipt = client.request(slug, stage, prompt, output_format=response_format(stage),
                                       once=args.experiment if mode == "live" else None)
    save(folder / f"{stage}-response.json", {"document": document, "request": receipt})
    if stage == "script":
        script, metrics = clean_script(document, evidence, contexts)
        save(script_file, {"script": script, "metrics": metrics, "request": receipt, "mode": mode,
                           "experiment": args.experiment, "evidence_sha256": spec_digest(evidence),
                           "script_sha256": spec_digest(script), "started": started})
        print(f"Validated educational script: {script_file}")
        return
    episode, metrics = compile_episode(record["script"], document, lesson, evidence)
    metrics["normalizations"] = record["metrics"]["normalizations"]
    metrics["first_attempt_valid_without_correction"] = not metrics["normalizations"]
    save(folder / "episode.json", episode)
    save(folder / "generation.json", {"mode": mode, "pipeline": "structured", "experiment": args.experiment,
                                     "spec_sha256": spec_digest(episode), "metrics": metrics,
                                     "requests": [record["request"], receipt], "started": record["started"],
                                     "compiled_narration": narration(episode)})
    print(f"Validated storyboard and layout: {folder / 'episode.json'}")


def run(args):
    if args.command == "store-key":
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            try:
                secret = getpass.getpass("ReelEngine project API key: ").strip().encode("utf-8")
            except (EOFError, getpass.GetPassWarning) as exc:
                raise AuthoringError("Key storage requires an interactive terminal with hidden input") from exc
        store_project_key(secret)
        print("Saved reelengine-local in macOS Keychain")
        return
    if args.command == "init-ledger":
        if not args.confirm_new_pilot:
            raise AuthoringError("Confirm this is a new pilot with no prior spend")
        initialize_ledger()
        return
    if args.command == "quote":
        pricing = load_pricing(args.pricing)
        print(f"{pricing.model} · reserve up to ${pricing.maximum / 1_000_000:.6f} per request")
        return
    if args.command == "quote-series":
        pricing = load_pricing(args.pricing)
        policy, spent = series_policy(pricing, args.pricing)
        maxima = {stage: replace(pricing, max_output_tokens=limit).maximum
                  for stage, limit in OUTPUT_LIMITS.items()}
        per_reel = sum(maxima.values())
        total = per_reel * len(policy["lessons"])
        if (max(maxima.values()) > REQUEST_CAP or per_reel > REEL_CAP
                or total + spent > pricing.funded_microdollars):
            raise AuthoringError("Full series reservation would exceed a spending cap")
        for stage, amount in maxima.items():
            print(f"{stage}: ${amount / 1_000_000:.6f} maximum per request")
        print(f"Three episodes: ${total / 1_000_000:.6f} reserve across nine requests")
        return

    lesson = next_lesson(read_roadmap(args.roadmap), args.episodes_dir, args.lesson)
    slug = lesson["id"]
    if args.command == "plan":
        print(f"{lesson['number']:03d} · {slug}\n{lesson['objective']}")
        return

    evidence = load_evidence(args.evidence)
    folder = args.workspace / slug
    draft = folder / "episode.json"
    generation_file = folder / "generation.json"
    verification_file = folder / "verification.json"
    if args.command in ("script", "storyboard"):
        v2_stage(args, lesson, evidence, folder)
        return
    if args.command == "generate":
        contexts = [read_text(path) for path in args.context]
        if sum(len(text.encode("utf-8")) for text in contexts) > 28_000:
            raise AuthoringError("Combined local context exceeds the input limit")
        mode, client = client_for(args)
        episode, receipt = client.request(slug, "generate", generation_prompt(lesson, evidence, contexts))
        validate_candidate(episode, lesson, evidence, contexts)
        save(draft, episode)
        save(generation_file, {"mode": mode, "spec_sha256": spec_digest(episode), "request": receipt})
        print(f"Valid authoring draft: {draft}")
        return

    generation = read_json(generation_file)
    if not isinstance(generation, dict):
        raise AuthoringError("Generation receipt is invalid")
    episode = read_json(draft)
    validate_candidate(episode, lesson, evidence)
    structured = generation.get("pipeline") == "structured"
    if structured and generation.get("experiment") != args.experiment:
        raise AuthoringError("Use the same experiment ID across generation, verification and rendering")
    if structured:
        reject_weak_narration(narration(episode))
    if args.command == "verify":
        expected_mode = "fixture" if args.fixture else "live"
        if expected_mode != generation.get("mode"):
            raise AuthoringError("Generation and verification must use the same mode")
        mode, client = client_for(args, "verify" if structured else None, slug)
        if structured:
            document, receipt = client.request(slug, "verify", verifier_prompt(episode, evidence),
                                               output_format=response_format("verify"),
                                               once=args.experiment if mode == "live" else None)
            save(folder / "verify-response.json", {"document": document, "request": receipt})
            critique = compile_critique(document)
        else:
            critique, receipt = client.request(slug, "verify", verification_prompt(episode, evidence))
        validate_critique(critique, episode, evidence)
        save(verification_file, {"critique": critique, "request": receipt, "mode": mode,
                                 "spec_sha256": spec_digest(episode), "evidence_sha256": spec_digest(evidence)})
        template = folder / "review-template.json"
        save(template, review_template(episode, evidence, critique, mode))
        print(f"Advisory verification recorded: {verification_file}")
        print(f"Independent review template: {template}")
        return

    verification = read_json(verification_file)
    mode = generation.get("mode")
    if (not isinstance(verification, dict) or mode not in ("fixture", "live")
            or verification.get("mode") != mode
            or verification.get("spec_sha256") != spec_digest(episode)
            or verification.get("evidence_sha256") != spec_digest(evidence)):
        raise AuthoringError("Verification is missing or stale")
    if (mode == "fixture") != args.allow_fixture_review:
        raise AuthoringError("Fixture review is only accepted in an explicitly flagged demo")
    require_review(read_json(args.review), episode, evidence, verification["critique"], mode)
    started = monotonic()
    subprocess.run([sys.executable, str(ROOT / "reel.py"), str(draft), "--output", str(args.output)], check=True)
    duration = round(monotonic() - started, 3)
    receipts = [*(generation["requests"] if structured else [generation["request"]]), verification["request"]]
    final_cues = narration(episode)
    edits = {}
    if structured:
        original_cues = generation["compiled_narration"]
        edit_blocks = [change for change in SequenceMatcher(None, original_cues, final_cues).get_opcodes()
                       if change[0] != "equal"]
        edits = {
            "production_wall_seconds": round(time() - generation["started"], 3),
            "editorial_cues_touched": sum(max(a2 - a1, b2 - b1) for _, a1, a2, b1, b2 in edit_blocks),
            "editorial_change_blocks": len(edit_blocks),
        }
    save(folder / "authoring-cost.json", {
        "mode": mode, "stage_receipts": receipts,
        "live_requests_for_successful_stages": (
            sum(not receipt["cache_hit"] for receipt in receipts) if mode == "live" else 0
        ),
        "referenced_usage_upper_microdollars": sum(r["usage_upper_microdollars"] for r in receipts),
        "live_cost_upper_microdollars": (sum(r["usage_upper_microdollars"] for r in receipts)
                                       if mode == "live" else 0),
        "render_seconds": duration,
        "first_attempt_metrics": generation.get("metrics"),
        "final_spoken_words": sum(len(WORD.findall(cue)) for cue in final_cues),
        "edited_after_compilation": generation.get("spec_sha256") != spec_digest(episode),
        **edits,
    })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--roadmap", type=Path, default=ROADMAP)
    parser.add_argument("--episodes-dir", type=Path, default=EPISODES,
                        help="inspect a particular production-spec collection")
    parser.add_argument("--workspace", type=Path, default=Path("drafts/authoring"))
    parser.add_argument("--lesson", help="select a particular uncovered lesson ID")
    parser.add_argument("--experiment", help="stable ID of an approved live series")
    subcommands = parser.add_subparsers(dest="command", required=True)
    subcommands.add_parser("plan")
    subcommands.add_parser("store-key", help="save the project credential using hidden input on macOS")
    init = subcommands.add_parser("init-ledger")
    init.add_argument("--confirm-new-pilot", action="store_true")
    quote = subcommands.add_parser("quote", help="compute the upper cost bound without a request")
    quote.add_argument("--pricing", type=Path, required=True)
    series = subcommands.add_parser("quote-series", help="quote the structured series offline")
    series.add_argument("--pricing", type=Path, required=True)
    for name in ("generate", "script", "storyboard", "verify"):
        stage = subcommands.add_parser(name)
        stage.add_argument("--evidence", type=Path, required=True)
        modes = stage.add_mutually_exclusive_group(required=True)
        modes.add_argument("--fixture", type=Path)
        modes.add_argument("--activate-api", action="store_true")
        stage.add_argument("--pricing", type=Path)
        if name in ("generate", "script"):
            stage.add_argument("--context", type=Path, nargs="*", default=[])
            stage.add_argument("--share-context", action="store_true")
        else:
            stage.set_defaults(context=[], share_context=False)
    render = subcommands.add_parser("render")
    render.add_argument("--evidence", type=Path, required=True)
    render.add_argument("--review", type=Path, required=True)
    render.add_argument("--allow-fixture-review", action="store_true")
    render.add_argument("--output", type=Path, default=Path("drafts"))
    args = parser.parse_args()
    try:
        run(args)
    except (ValueError, RuntimeError, OSError, sqlite3.Error, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"author: {exc}\n")


if __name__ == "__main__":
    main()
