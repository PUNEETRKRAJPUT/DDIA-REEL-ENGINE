import copy
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from jsonschema import Draft202012Validator

from author import ledger_usage, production_quote, series_policy
from authoring import load_evidence, next_lesson, read_json, require_review, validate_critique
from authoring_api import AuthoringError, BudgetedClient
from authoring_v2 import (SCHEMAS, clean_script, compile_critique, compile_episode, narration,
                          reject_weak_narration, response_format, validate_shape)
from budget import Budget, BudgetError
from curriculum_progress import ROADMAP, read_roadmap
from episode import EpisodeError, validate_episode
from test_authoring import FakeTransport, result
from authoring_api import Pricing
from datetime import date, timedelta
from decimal import Decimal

FIXTURES = Path(__file__).parent / "fixtures" / "authoring" / "transactions"


class StructuredTests(TestCase):
    def setUp(self):
        self.folder = FIXTURES / "mvcc"
        self.script = read_json(self.folder / "script.json")
        self.board = read_json(self.folder / "storyboard.json")
        self.evidence = load_evidence(self.folder / "evidence.json")
        self.empty_episodes = Path(self.enterContext(TemporaryDirectory()))
        self.lesson = next_lesson(read_roadmap(ROADMAP), self.empty_episodes, selected="mvcc")

    def compile(self):
        return compile_episode(self.script, self.board, self.lesson, self.evidence)

    def test_rejects_real_short_stage_directions_and_invalid_render_spec(self):
        rejected = read_json(FIXTURES / "rejected-live-005.json")
        with self.assertRaisesRegex(AuthoringError, "52 words"):
            reject_weak_narration(narration(rejected))
        with self.assertRaisesRegex(EpisodeError, "invalid event nodes"):
            validate_episode(rejected)

    def test_only_corrects_caption_boundaries_and_whitespace(self):
        original = self.script["scenes"][0]["beats"][0]["cues"]
        joined = " ".join(original)
        self.assertGreater(len(joined), 72)
        original[:] = [f"  {joined}  "]
        fixed, metrics = clean_script(self.script, self.evidence)
        cues = fixed["scenes"][0]["beats"][0]["cues"]
        self.assertEqual(" ".join(cues), joined)
        self.assertEqual(len(metrics["normalizations"]), 2)
        initial = self.script["claims"][0]["evidence"][0]
        self.assertEqual(initial, fixed["claims"][0]["evidence"][0])

    def test_rejects_false_source_quiz_and_stale_flow_transition(self):
        bad = copy.deepcopy(self.script)
        bad["claims"][0]["evidence"][0]["quote"] = "This sentence is not in the pinned technical source."
        with self.assertRaisesRegex(AuthoringError, "pinned evidence"):
            clean_script(bad, self.evidence)
        bad = copy.deepcopy(self.script)
        bad["quiz"]["answer"] = 2
        with self.assertRaisesRegex(AuthoringError, "Quiz needs"):
            clean_script(bad, self.evidence)
        event = self.board["beats"][2]["events"][0]
        event["changes"][0]["before"] = "555"
        with self.assertRaisesRegex(AuthoringError, "stale precondition"):
            self.compile()
        event["changes"][0]["before"] = "500"
        event["destination"] = event["origin"]
        with self.assertRaisesRegex(AuthoringError, "different existing endpoints"):
            self.compile()

    def test_rejects_overlapping_and_impossible_wait_state(self):
        visual = self.board["beats"][2]
        visual["events"][1]["cue"] = visual["events"][0]["cue"]
        with self.assertRaisesRegex(EpisodeError, "chronological, without overlap"):
            self.compile()
        visual["events"][1]["cue"] = 2
        visual["events"][0]["outcome"] = "waiting"
        with self.assertRaisesRegex(AuthoringError, "requesting entity"):
            self.compile()

    def test_production_references_are_manifest_scoped_and_claims_are_canonical(self):
        script = self.script
        aliases = {}
        for count, claim in enumerate(script["claims"], start=10):
            aliases[claim["id"]] = f"claim-{count}"
            claim["id"] = aliases[claim["id"]]
        for scene in script["scenes"]:
            scene["claims"] = [aliases[key] for key in scene["claims"]]
        script["quiz"]["claim"] = aliases[script["quiz"]["claim"]]
        schema = response_format("script", self.evidence)["schema"]
        validate_shape(script, "script", schema)
        clean, metrics = clean_script(script, self.evidence, canonical_claims=True)
        self.assertEqual([claim["id"] for claim in clean["claims"]],
                         [f"claim-{i:02d}" for i in range(1, len(aliases) + 1)])
        self.assertNotEqual(script["quiz"]["claim"], clean["quiz"]["claim"])
        self.assertFalse(metrics["normalizations"])
        board_episode, _ = compile_episode(clean, self.board, self.lesson, self.evidence)
        self.assertEqual(set(board_episode["claims"]), {claim["id"] for claim in clean["claims"]})
        critique = response_format("verify", self.evidence, claim_ids=board_episode["claims"])["schema"]
        props = critique["properties"]["claims"]["items"]["properties"]
        self.assertEqual(set(props["id"]["enum"]), set(board_episode["claims"]))
        citation = script["claims"][0]["evidence"][0]
        citation["source"] = self.evidence[citation["source"]]["url"]
        with self.assertRaisesRegex(AuthoringError, "source"):
            validate_shape(script, "script", schema)
        script["quiz"]["claim"] = "claim-24"
        with self.assertRaisesRegex(AuthoringError, "defined and used"):
            clean_script(clean | {"quiz": script["quiz"]}, self.evidence, canonical_claims=True)

    def test_production_layout_requires_character_and_pixel_fit(self):
        flow = self.board["beats"][2]
        slot = next(node for node in flow["nodes"] if node["slot"] in ("left", "right"))
        old_value = slot["card"]["value"]
        slot["card"]["value"] = "W" * 16
        schema = response_format("storyboard", self.evidence)["schema"]
        with self.assertRaises(AuthoringError):
            validate_shape(self.board, "storyboard", schema)
        slot["card"]["value"] = "W" * 15
        for event in flow["events"]:
            for change in event["changes"]:
                if change["slot"] == slot["slot"] and change["before"] == old_value:
                    change["before"] = slot["card"]["value"]
                    break
        validate_shape(self.board, "storyboard", schema)
        with self.assertRaisesRegex(ValueError, "Text does not fit"):
            self.compile()

    def test_lock_release_requires_a_visible_state_change(self):
        event = self.board["beats"][2]["events"][0]
        event["outcome"] = "released"
        event["changes"] = []
        with self.assertRaisesRegex(AuthoringError, "lock release must show"):
            self.compile()

    def test_three_original_fixtures_compile_with_separate_digest_bound_reviews(self):
        for number, slug in enumerate(("mvcc", "write-skew", "deadlocks"), 6):
            with self.subTest(slug=slug):
                folder = FIXTURES / slug
                evidence = load_evidence(folder / "evidence.json")
                lesson = next_lesson(read_roadmap(ROADMAP), self.empty_episodes, selected=slug)
                episode, metrics = compile_episode(read_json(folder / "script.json"),
                                                   read_json(folder / "storyboard.json"), lesson, evidence)
                self.assertEqual((episode["id"], episode["number"]), (slug, number))
                self.assertFalse(metrics["normalizations"])
                critique = compile_critique(read_json(folder / "verify.json"))
                validate_critique(critique, episode, evidence)
                review = read_json(folder / "review.json")
                require_review(review, episode, evidence, critique, "fixture")
                with self.assertRaisesRegex(AuthoringError, "different content"):
                    require_review(review, episode, evidence, critique, "live")

    def test_provider_schemas_use_closed_objects_and_nested_union(self):
        def check(subschema):
            if subschema.get("type") == "object":
                self.assertEqual(set(subschema["required"]), set(subschema["properties"]))
                self.assertIs(subschema["additionalProperties"], False)
                for child in subschema["properties"].values():
                    check(child)
            if "items" in subschema:
                check(subschema["items"])
            for child in subschema.get("anyOf", []):
                check(child)

        for stage, schema in SCHEMAS.items():
            Draft202012Validator.check_schema(schema)
            self.assertEqual(schema["type"], "object")
            self.assertIs(response_format(stage)["strict"], True)
            check(schema)


class SeriesTests(TestCase):
    def test_production_bound_counts_reasoning_and_maximum_cache_price(self):
        quote = production_quote()
        self.assertEqual(quote, {"script": 422180, "storyboard": 105545, "verify": 95190})
        self.assertLess(sum(quote.values()), 1_000_000)
        self.assertLess(sum(quote.values()) * 3, 3_000_000)

    def test_same_experiment_stage_caches_and_changed_input_cannot_charge(self):
        with TemporaryDirectory() as temporary:
            ledger = Budget(Path(temporary) / "ledger.sqlite")
            today = date.today()
            pricing = Pricing("reel-fixture-v1", 128_000, Decimal(".15"), Decimal(".6"),
                              2048, 3_000_000, today, today + timedelta(days=1), max_attempts=1)
            stub = FakeTransport(result())
            client = BudgetedClient(ledger, pricing, stub)
            msg = [{"role": "user", "content": "original prompt"}]
            kwargs = {"once": "approved-series", "output_format": response_format("script")}
            self.assertFalse(client.request("mvcc", "script", msg, **kwargs)[1]["cache_hit"])
            self.assertTrue(client.request("mvcc", "script", msg, **kwargs)[1]["cache_hit"])
            with self.assertRaisesRegex(BudgetError, "different inputs"):
                client.request("mvcc", "script", [{"role": "user", "content": "different"}], **kwargs)
            self.assertEqual(1, len(stub.calls))
            self.assertEqual(stub.calls[0][1]["text"]["format"], response_format("script"))

    def test_series_policy_blocks_unknown_usage_and_excess_funding(self):
        with TemporaryDirectory() as temporary:
            path = Path(temporary)
            today = date.today()
            pricing = Pricing("mock-2026-01-01", 400_000, Decimal(".75"), Decimal("4.50"),
                              8192, 3_000_050, today, today + timedelta(days=1), 1, "proj_fixture")
            config = path / "experiment.json"
            config.write_text('{"experiment":{"id":"series","lessons":["mvcc","write-skew","deadlocks"],'
                              '"baseline_microdollars":50}}')
            ledger = Budget(path / "ledger.sqlite")
            ledger.reserve("existing", "old", 100)
            ledger.settle("existing", 50, not_sent=False)
            with patch("author.LIVE_LEDGER", ledger.path):
                self.assertEqual(ledger_usage(), (50, 0))
                self.assertEqual(series_policy(pricing, config)[1], 50)
                ledger.reserve("unresolved", "other", 100)
                with self.assertRaisesRegex(AuthoringError, "unresolved"):
                    series_policy(pricing, config)
            with patch("author.ledger_usage", return_value=(50, 0)):
                too_high = Pricing(**{**pricing.__dict__, "funded_microdollars": 3_000_051})
                with self.assertRaisesRegex(AuthoringError, "\\$3 increment"):
                    series_policy(too_high, config)
