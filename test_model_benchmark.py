"""Trusted counted requests, settlement, and benchmark input parity."""

from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from authoring_api import AuthoringError, BudgetedClient, Pricing
from authoring_v2 import response_format
from benchmark_authoring import TRIALS, context, pin_citation_ids, prompt_for_script
from budget import Budget, BudgetError
from test_authoring import FakeTransport, result


class CountTransport(FakeTransport):
    def __init__(self, count, *steps):
        super().__init__(*steps)
        self.input_count = count
        self.counts = []

    def count(self, body, request_id):
        self.counts.append(json.loads(body))
        if isinstance(self.input_count, Exception):
            raise self.input_count
        return self.input_count


class CountedModelsTests(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.ledger = Budget(Path(folder.name) / "ledger.sqlite")
        today = date.today()
        self.pricing = Pricing("gpt-6.2-astra", 1_050_000, Decimal(8), Decimal(40),
                               8192, 5_000_000, today, today + timedelta(days=1),
                               max_attempts=1, project_id="proj_test")
        self.prompt = [{"role": "developer", "content": "Use the pinned source."}]

    def call(self, transport, stage="script", effort="high"):
        return BudgetedClient(self.ledger, self.pricing, transport).request(
            "mvcc", stage, self.prompt, output_format=response_format("script"),
            once="approved-benchmark", effort=effort,
        )

    def provider_response(self, *, reasoning=391, reported_input=1080):
        return result(model=self.pricing.model, usage={
            "input_tokens": reported_input, "output_tokens": 415, "total_tokens": reported_input + 415,
            "input_tokens_details": {"cached_tokens": 300, "cache_write_tokens": 400,
                                     "cache_write_tokens_details": {"ttl_30m_tokens": 350, "ttl_12h_tokens": 50}},
            "output_tokens_details": {"reasoning_tokens": reasoning},
        })

    def test_full_prompt_count_precedes_hold_and_settlement_bills_reasoning(self):
        transport = CountTransport(1100, self.provider_response())
        send = transport.send

        def verify_hold(*args):
            self.assertEqual(self.ledger.spent_or_reserved(), 354800)
            return send(*args)

        transport.send = verify_hold
        _, receipt = self.call(transport)
        self.assertEqual(receipt["input_token_limit"], 1356)
        self.assertEqual(receipt["usage_upper_microdollars"], 24260)
        self.assertEqual(self.ledger.spent_or_reserved(), 24260)
        counted, sent = transport.counts[0], transport.calls[0][1]
        self.assertEqual(counted, {key: sent[key] for key in ("model", "input", "reasoning", "text", "truncation")})
        self.assertNotIn("tools", sent)
        self.assertEqual(sent["prompt_cache_options"], {"ttl": "30m"})
        unused = CountTransport(0)
        _, replay = self.call(unused)
        self.assertTrue(replay["cache_hit"])
        self.assertEqual(unused.counts, [])
        with self.assertRaises(BudgetError):
            self.call(unused, effort="medium")
        self.assertEqual(unused.counts, [])

    def test_bad_count_over_cap_and_long_context_never_dispatch(self):
        for count in (True, None, 0, 20_000, 271_000, AuthoringError("HTTP 403")):
            with self.subTest(count=count):
                transport = CountTransport(count)
                with self.assertRaises((AuthoringError, BudgetError)):
                    self.call(transport)
                self.assertEqual(transport.calls, [])
                self.assertEqual(self.ledger.spent_or_reserved(), 0)

    def test_count_ceiling_for_series_blocks_otherwise_affordable_request(self):
        transport = CountTransport(1101, self.provider_response())
        client = BudgetedClient(self.ledger, self.pricing, transport, input_count_cap=1100)
        with self.assertRaisesRegex(AuthoringError, "approved stage ceiling"):
            client.request("mvcc", "script", self.prompt, output_format=response_format("script"),
                           once="approved-stage", effort="high")
        self.assertEqual(len(transport.counts), 1)
        self.assertEqual(transport.calls, [])
        self.assertEqual(self.ledger.spent_or_reserved(), 0)

    def test_out_of_bound_usage_keeps_hold_and_blocks_next_dispatch(self):
        for drift in ("input", "reasoning"):
            with self.subTest(drift=drift):
                other = self.ledger.path.with_name(drift + ".sqlite")
                self.ledger = Budget(other)
                response = (self.provider_response(reported_input=1400) if drift == "input"
                            else self.provider_response(reasoning=416))
                transport = CountTransport(1100, response)
                with self.assertRaisesRegex(BudgetError, "requires reconciliation"):
                    self.call(transport)
                self.assertEqual(self.ledger.spent_or_reserved(), 354800)
                later = CountTransport(1100)
                with self.assertRaisesRegex(BudgetError, "unresolved"):
                    self.call(later, stage="different")
                self.assertEqual(later.calls, [])

    def test_shared_reel_and_incremental_pilot_caps_remain_enforced(self):
        transport = CountTransport(1100)
        self.ledger.reserve("previous", "mvcc", 400000)
        self.ledger.settle("previous", 400000)
        self.ledger.reserve("also", "mvcc", 250000)
        self.ledger.settle("also", 250000)
        with self.assertRaisesRegex(BudgetError, "Budget exceeded"):
            self.call(transport)
        self.assertEqual(transport.calls, [])
        self.ledger = Budget(self.ledger.path.with_name("series.sqlite"), total=660000, per_reel=660000)
        self.ledger.reserve("topic", "other-episode", 400000)
        self.ledger.settle("topic", 400000)
        with self.assertRaisesRegex(BudgetError, "Budget exceeded"):
            self.call(transport)

    def test_pricing_requires_verified_short_context_rates_and_one_attempt(self):
        for changed in (replace(self.pricing, input_rate=Decimal(2)), replace(self.pricing, max_attempts=2),
                        replace(self.pricing, max_output_tokens=13000)):
            with self.assertRaises(AuthoringError):
                changed.check()
        self.pricing.check()
        with self.assertRaisesRegex(AuthoringError, "exact request"):
            _ = self.pricing.maximum

    def test_matrix_uses_one_prompt_and_each_model_effort_pair(self):
        lesson, evidence = context()
        self.assertEqual(lesson["id"], "mvcc")
        self.assertEqual(set(evidence), {"mvcc", "isolation", "vacuum"})
        self.assertEqual(len(set(TRIALS.values())), 4)
        prompt = prompt_for_script(lesson, evidence)
        self.assertIn("practical limit", prompt[0]["content"])
        self.assertIn(lesson["objective"], prompt[1]["content"])

    def test_source_id_repair_requires_exact_pinned_url_and_quote(self):
        _, evidence = context()
        note = evidence["mvcc"]
        bad = "An invented quote with no backing source."
        document = {"issues": [], "claims": [{"id": "versions", "verdict": "supported", "evidence": [
            {"source": note["url"], "quote": note["text"]},
            {"source": note["url"], "quote": bad},
            {"source": note["url"] + "#made-up", "quote": note["text"]},
        ]}]}
        fixed, count = pin_citation_ids(document, "verify", evidence)
        self.assertEqual(count, 1)
        self.assertEqual([citation["source"] for citation in fixed["claims"][0]["evidence"]],
                         ["mvcc", note["url"], note["url"] + "#made-up"])
        self.assertEqual(document["claims"][0]["evidence"][0]["source"], note["url"])
