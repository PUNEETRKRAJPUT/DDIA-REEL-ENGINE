import copy
from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal
import json
from pathlib import Path
import sqlite3
import shutil
from tempfile import TemporaryDirectory
from threading import Event, Thread
from unittest import TestCase
from unittest.mock import patch

from author import main
from authoring import (
    generation_prompt, load_evidence, next_lesson, read_json, require_review,
    review_template, validate_candidate, validate_critique, verification_prompt,
)
from authoring_api import (
    AuthoringError, BudgetedClient, NotSent, OpenAITransport, Pricing, load_pricing,
)
from budget import Budget, BudgetError
from credentials import load_api_key, store_project_key
from curriculum_progress import ROADMAP, read_roadmap

FIXTURE = Path(__file__).with_name("fixtures") / "authoring"
MODEL = "reel-fixture-v1"


def result(document=None, **changes):
    return {
        "model": MODEL, "service_tier": "default", "status": "completed",
        "usage": {"input_tokens": 190, "output_tokens": 52, "total_tokens": 242},
        "output": [{"type": "message", "role": "assistant", "content": [
            {"type": "output_text", "text": json.dumps({"ok": True} if document is None else document)}
        ]}],
        **changes,
    }


class FakeTransport:
    def __init__(self, *steps):
        self.steps = iter(steps)
        self.calls = []

    def send(self, stage, body, request_id):
        self.calls.append((stage, json.loads(body), request_id))
        step = next(self.steps)
        if isinstance(step, Exception):
            raise step
        return step


class ClientTests(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "ledger.sqlite"
        self.ledger = Budget(self.path)
        today = date.today()
        self.pricing = Pricing(MODEL, 1000, Decimal(".5"), Decimal("2"),
                               100, 5_000_000, today, today + timedelta(days=1))
        self.prompt = [{"role": "developer", "content": "Return JSON."}]

    def test_full_bound_reserved_before_dispatch_and_cache_survives_restart(self):
        self.assertEqual(self.pricing.maximum, 700)
        transport = FakeTransport(result())
        original = transport.send

        def inspect(*args):
            self.assertEqual(self.ledger.spent_or_reserved(), 700)
            return original(*args)

        transport.send = inspect
        client = BudgetedClient(self.ledger, self.pricing, transport)
        doc, receipt = client.request("reel", "generate", self.prompt)
        self.assertEqual(doc, {"ok": True})
        self.assertEqual(receipt["reserved_upper_microdollars"], 700)
        self.assertEqual(receipt["usage"]["total_tokens"], 242)
        self.assertGreaterEqual(receipt["api_latency_seconds"], 0)
        body = transport.calls[0][1]
        self.assertEqual(body["max_output_tokens"], 100)
        self.assertEqual(body["service_tier"], "default")
        self.assertEqual(body["truncation"], "disabled")
        self.assertFalse(body["store"])
        self.assertEqual(self.ledger.spent_or_reserved(), 199)
        no_calls = FakeTransport()
        reopened = BudgetedClient(Budget(self.path, existing=True), self.pricing, no_calls)
        cached = reopened.request("reel", "generate", self.prompt)[1]
        self.assertTrue(cached["cache_hit"])
        self.assertEqual(cached["usage"], receipt["usage"])
        self.assertNotIn("api_latency_seconds", cached)
        self.assertEqual(no_calls.calls, [])

    def test_retries_only_before_dispatch_and_persist_across_runs(self):
        transport = FakeTransport(NotSent(), NotSent())
        client = BudgetedClient(self.ledger, self.pricing, transport)
        for _ in range(2):
            with self.assertRaisesRegex(AuthoringError, "attempts were exhausted"):
                client.request("reel", "generate", self.prompt)
        self.assertEqual(len(transport.calls), 2)
        self.assertNotEqual(transport.calls[0][-1], transport.calls[1][-1])
        self.assertEqual(self.ledger.spent_or_reserved(), 0)

    def test_safe_pre_dispatch_retry_can_succeed(self):
        transport = FakeTransport(NotSent(), result())
        client = BudgetedClient(self.ledger, self.pricing, transport)
        self.assertEqual(client.request("reel", "generate", self.prompt)[0], {"ok": True})
        self.assertEqual(len(transport.calls), 2)
        self.assertEqual(self.ledger.spent_or_reserved(), 199)

    def test_timeout_blocks_duplicate_and_unrelated_requests_after_restart(self):
        transport = FakeTransport(TimeoutError())
        client = BudgetedClient(self.ledger, self.pricing, transport)
        with self.assertRaisesRegex(BudgetError, "requires reconciliation"):
            client.request("reel", "generate", self.prompt)
        reopened = BudgetedClient(Budget(self.path, existing=True), self.pricing, transport)
        with self.assertRaisesRegex(BudgetError, "without a reusable result"):
            reopened.request("reel", "generate", self.prompt)
        with self.assertRaisesRegex(BudgetError, "prior request"):
            reopened.request("another-reel", "verify", self.prompt)
        self.assertEqual(len(transport.calls), 1)
        self.assertEqual(self.ledger.spent_or_reserved(), 700)

    def test_concurrent_duplicate_never_reaches_mock_transport(self):
        entered, finished = Event(), Event()
        transport = FakeTransport(result())
        original = transport.send

        def paused(*args):
            entered.set()
            if not finished.wait(3):
                raise TimeoutError()
            return original(*args)

        transport.send = paused
        client = BudgetedClient(self.ledger, self.pricing, transport)
        results = []
        worker = Thread(target=lambda: results.append(client.request("reel", "generate", self.prompt)))
        worker.start()
        try:
            self.assertTrue(entered.wait(3))
            rival = FakeTransport()
            with self.assertRaises(BudgetError):
                BudgetedClient(Budget(self.path, existing=True), self.pricing, rival).request(
                    "reel", "generate", self.prompt
                )
            self.assertEqual(rival.calls, [])
        finally:
            finished.set()
            worker.join(4)
        self.assertEqual(len(results), 1)
        self.assertEqual(len(transport.calls), 1)

    def test_missing_usage_wrong_model_and_excess_output_each_fail_closed(self):
        cases = (result(usage=None), result(model="different-model"),
                 result(usage={"input_tokens": 30, "output_tokens": 101, "total_tokens": 131}))
        for index, payload in enumerate(cases):
            with self.subTest(index=index):
                ledger = Budget(self.path.with_name(f"case-{index}.sqlite"))
                transport = FakeTransport(payload)
                client = BudgetedClient(ledger, self.pricing, transport)
                with self.assertRaisesRegex(BudgetError, "requires reconciliation"):
                    client.request("reel", "verify", self.prompt)
                self.assertEqual(ledger.spent_or_reserved(), 700)
                self.assertEqual(len(transport.calls), 1)

    def test_settled_incomplete_response_is_terminal(self):
        transport = FakeTransport(result(status="incomplete"))
        client = BudgetedClient(self.ledger, self.pricing, transport)
        for _ in range(2):
            with self.assertRaisesRegex(AuthoringError, "incomplete"):
                client.request("reel", "generate", self.prompt)
        self.assertEqual(self.ledger.spent_or_reserved(), 199)
        self.assertEqual(len(transport.calls), 1)

    def test_expired_pricing_and_budget_caps_block_all_dispatch(self):
        transport = FakeTransport()
        for policy in (replace(self.pricing, expires_on=date.today()-timedelta(days=1)),
                       replace(self.pricing, input_rate=Decimal("501"))):
            client = BudgetedClient(self.ledger, policy, transport)
            with self.assertRaises(AuthoringError):
                client.request("reel", "generate", self.prompt)
        for prior in ("a", "b"):
            self.ledger.reserve(prior, "reel", 500_000)
            self.ledger.settle(prior, 500_000)
        with self.assertRaises(BudgetError):
            BudgetedClient(self.ledger, self.pricing, transport).request("reel", "generate", self.prompt)
        self.assertEqual(transport.calls, [])

    def test_live_mode_requires_existing_ledger(self):
        fresh = self.path.with_name("never-initialized.sqlite")
        with self.assertRaises(sqlite3.Error):
            Budget(fresh, existing=True)
        self.assertFalse(fresh.exists())

    def test_transport_never_dispatches_without_activation_and_does_not_retry_http_errors(self):
        with self.assertRaises(AuthoringError):
            OpenAITransport("fixture-token")
        with patch("authoring_api.HTTPSConnection") as connection:
            connection.return_value.getresponse.return_value.status = 429
            pricing = replace(self.pricing, project_id="proj_fixture")
            transport = OpenAITransport("fixture-token", activated=True, project_id=pricing.project_id)
            client = BudgetedClient(self.ledger, pricing, transport)
            with self.assertRaisesRegex(BudgetError, "requires reconciliation"):
                client.request("reel", "generate", self.prompt)
            self.assertEqual(connection.call_count, 1)
            self.assertEqual(connection.return_value.request.call_args.args[:2], ("POST", "/v1/responses"))
            self.assertEqual(connection.return_value.request.call_args.kwargs["headers"]["OpenAI-Project"],
                             "proj_fixture")
            self.assertEqual(self.ledger.spent_or_reserved(), 700)

    def test_distinct_project_configuration_does_not_reuse_cached_response(self):
        transport = FakeTransport(result(), result({"from": "second project"}))
        for project in ("proj_first", "proj_second"):
            pricing = replace(self.pricing, project_id=project)
            document, receipt = BudgetedClient(self.ledger, pricing, transport).request(
                "reel", "generate", self.prompt
            )
            self.assertFalse(receipt["cache_hit"])
        self.assertEqual(document, {"from": "second project"})
        self.assertNotEqual(transport.calls[0][2], transport.calls[1][2])

    def test_pricing_parsing_requires_verified_exact_values(self):
        path = self.path.with_suffix(".json")
        today = date.today().isoformat()
        payload = {"model": "test-model-2026-01-01", "context_tokens": 1000, "max_output_tokens": 100,
                   "currency": "USD", "service_tier": "default", "input_usd_per_million": "0.5",
                   "output_usd_per_million": "2.0", "funded_microdollars": 5_000_000,
                   "verified_on": today, "expires_on": today,
                   "pricing_url": "https://developers.openai.com/api/docs/pricing",
                   "model_url": "https://developers.openai.com/api/docs/models/"}
        path.write_text(json.dumps(payload), encoding="utf-8")
        self.assertEqual(load_pricing(path).maximum, 700)
        path.write_text(json.dumps({**payload, "input_usd_per_million": 0.5}), encoding="utf-8")
        with self.assertRaises(AuthoringError):
            load_pricing(path)
        path.write_text(json.dumps({**payload, "project_id": "proj_fake\nheader"}), encoding="utf-8")
        with self.assertRaisesRegex(AuthoringError, "Invalid OpenAI project ID"):
            load_pricing(path)


class CredentialTests(TestCase):
    def test_macos_does_not_fall_back_to_an_unrelated_environment_key(self):
        with (patch("credentials.sys.platform", "darwin"),
              patch.dict("credentials.os.environ", {"OPENAI_API_KEY": "other-environment-key"}),
              patch("credentials.keychain_api_key", side_effect=ValueError("missing"))):
            with self.assertRaisesRegex(ValueError, "missing"):
                load_api_key()

    def test_keychain_rejects_invalid_input_and_never_overwrites_existing_key(self):
        with (patch("credentials.sys.platform", "darwin"),
              patch("credentials.security_framework") as security):
            with self.assertRaisesRegex(ValueError, "Expected a project API key"):
                store_project_key(b"invalid")
            security.assert_not_called()
            security.return_value.SecKeychainAddGenericPassword.return_value = -25299
            with self.assertRaisesRegex(ValueError, "already exists"):
                store_project_key(b"sk-proj-" + b"x" * 24)


class WorkflowTests(TestCase):
    def setUp(self):
        snapshot = TemporaryDirectory()
        self.addCleanup(snapshot.cleanup)
        self.episodes = Path(snapshot.name)
        for slug in ("replication-lag", "payment-idempotency", "lost-update", "message-redelivery"):
            filename = f"{slug}.json"
            shutil.copyfile(FIXTURE.parents[1] / "episodes" / filename, self.episodes / filename)
        self.lesson = next_lesson(read_roadmap(ROADMAP), self.episodes)
        self.evidence = load_evidence(FIXTURE / "evidence.json")
        self.episode = read_json(FIXTURE / "generate.json")
        self.critique = read_json(FIXTURE / "verify.json")

    def test_fixture_generates_renderer_spec_and_separate_source_critique(self):
        self.assertEqual(self.lesson["id"], "transaction-concurrency")
        self.assertEqual(self.lesson["number"], 5)
        validate_candidate(self.episode, self.lesson, self.evidence)
        validate_critique(self.critique, self.episode, self.evidence)
        prompt = generation_prompt(self.lesson, self.evidence, ["Local context"])
        self.assertIn("Local context", prompt[-1]["content"])
        self.assertNotEqual(prompt, verification_prompt(self.episode, self.evidence))
        require_review(read_json(FIXTURE / "review.json"), self.episode, self.evidence,
                       self.critique, "fixture")

    def test_digest_detects_evidence_changes_and_requires_independent_review(self):
        review = review_template(self.episode, self.evidence, self.critique, "live")
        with self.assertRaisesRegex(AuthoringError, "Independent approval"):
            require_review(review, self.episode, self.evidence, self.critique, "live")
        fixture = read_json(FIXTURE / "review.json")
        with self.assertRaisesRegex(AuthoringError, "different content"):
            require_review(fixture, self.episode, self.evidence, self.critique, "live")
        changed = copy.deepcopy(self.episode)
        changed["caption"] += " Edited."
        with self.assertRaisesRegex(AuthoringError, "different content"):
            require_review(fixture, changed, self.evidence, self.critique, "fixture")

        manifest = read_json(FIXTURE / "evidence.json")
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "evidence.json").write_text(json.dumps({"isolation": manifest["isolation"]}))
            (folder / "isolation.txt").write_text("Replaced source material.")
            with self.assertRaisesRegex(AuthoringError, "digest is unverified"):
                load_evidence(folder / "evidence.json")

    def test_fabricated_source_quotes_and_unresolved_issues_cannot_release(self):
        invented = copy.deepcopy(self.critique)
        invented["claims"]["race"]["evidence"][0]["quote"] = "A fabricated evidence passage"
        with self.assertRaisesRegex(AuthoringError, "outside the pinned evidence"):
            validate_critique(invented, self.episode, self.evidence)
        uncertain = {**self.critique, "issues": ["State transition contradicts the narration"]}
        with self.assertRaisesRegex(AuthoringError, "Resolve technical verification"):
            require_review(read_json(FIXTURE / "review.json"), self.episode, self.evidence,
                           uncertain, "fixture")

    def test_independent_review_must_resolve_each_advisory_issue_and_match_digest(self):
        advisory = {**self.critique, "issues": ["Check the answer reveal", "Check the wait order"]}
        review = review_template(self.episode, self.evidence, advisory, "fixture")
        approved = read_json(FIXTURE / "review.json")
        review.update({key: approved[key] for key in ("decision", "reviewer", "claim_notes",
                                                       "example_animation_and_quiz")})
        review["advisory_resolutions"] = ["The answer is revealed in the next beat."]
        with self.assertRaisesRegex(AuthoringError, "Resolve technical verification"):
            require_review(review, self.episode, self.evidence, advisory, "fixture")
        review["advisory_resolutions"].append("The second writer waits until the first transaction ends.")
        require_review(review, self.episode, self.evidence, advisory, "fixture")
        edited = {**advisory, "issues": list(reversed(advisory["issues"]))}
        with self.assertRaisesRegex(AuthoringError, "different content"):
            require_review(review, self.episode, self.evidence, edited, "fixture")

    def test_candidate_cannot_invent_sources_or_skip_layout_validation(self):
        changed = copy.deepcopy(self.episode)
        changed["sources"]["isolation"]["url"] = "https://example.org/invented"
        with self.assertRaisesRegex(AuthoringError, "verified manifest"):
            validate_candidate(changed, self.lesson, self.evidence)
        with patch("authoring.preflight", side_effect=ValueError("layout overflow")):
            with self.assertRaisesRegex(ValueError, "layout overflow"):
                validate_candidate(self.episode, self.lesson, self.evidence)

    def test_render_cli_does_not_call_renderer_without_independent_record(self):
        with TemporaryDirectory() as tmp, patch("author.subprocess.run") as render:
            common = ["author.py", "--workspace", tmp, "--episodes-dir", str(self.episodes)]
            for stage in ("generate", "verify"):
                with patch("sys.argv", common + [stage, "--fixture", str(FIXTURE),
                                                   "--evidence", str(FIXTURE / "evidence.json")]):
                    main()
            template = Path(tmp) / self.lesson["id"] / "review-template.json"
            with patch("sys.argv", common + ["render", "--evidence", str(FIXTURE / "evidence.json"),
                      "--review", str(template), "--allow-fixture-review"]):
                with self.assertRaises(SystemExit) as error:
                    main()
            self.assertEqual(error.exception.code, 1)
            render.assert_not_called()
