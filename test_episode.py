import copy
import json
import tempfile
import unittest
from pathlib import Path

from alignment import align
from episode import EpisodeError, load_episode
from motion import flow_state, preflight

ROOT = Path(__file__).parent
REPLICATION = ROOT / "episodes" / "replication-lag.json"
PAYMENT = ROOT / "episodes" / "payment-idempotency.json"


class EpisodeTests(unittest.TestCase):
    def test_both_episodes_use_the_same_loader_and_layout(self):
        for path in (REPLICATION, PAYMENT):
            with self.subTest(path=path.name):
                spec = load_episode(path)
                preflight(spec)
                self.assertEqual(spec["id"], path.stem)

    def test_invalid_data_never_reaches_the_renderer(self):
        original = load_episode(PAYMENT)
        cases = (
            ("unknown action", lambda data: data["scenes"][0]["beats"][0].update(code="print()"),
             "Additional properties"),
            ("unsafe id", lambda data: data.update(id="../draft"), "does not match"),
            ("unknown claim", lambda data: data["scenes"][0].update(claims=["missing"]),
             "unknown claims"),
            ("reversed event", lambda data: data["scenes"][1]["beats"][0]["visual"]["events"][0].update(end=.01),
             "chronological"),
            ("wrong quiz choice", lambda data: data["scenes"][-1]["beats"][-1]["visual"].update(answer=2),
             "preceding quiz"),
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "test.json"
            for name, mutation, message in cases:
                with self.subTest(name=name):
                    invalid = copy.deepcopy(original)
                    mutation(invalid)
                    path.write_text(json.dumps(invalid), encoding="utf-8")
                    with self.assertRaisesRegex(EpisodeError, message):
                        load_episode(path)

    def test_charge_survives_a_dropped_reply(self):
        visual = load_episode(PAYMENT)["scenes"][1]["beats"][0]["visual"]
        self.assertEqual(flow_state(visual, .4)[0]["bottom"]["value"], "0 charges")
        in_flight, event, _ = flow_state(visual, .75)
        self.assertEqual(in_flight["bottom"]["value"], "1 charge")
        self.assertTrue(event["drop"])
        timed_out, _, _ = flow_state(visual, .95)
        self.assertEqual(timed_out["top"]["value"], "Timed out")
        self.assertEqual(timed_out["bottom"]["value"], "1 charge")


class AlignmentTests(unittest.TestCase):
    def test_authored_text_and_acoustic_boundary(self):
        beats = [{"start": 0, "end": 100, "cues": ["You save the new value.", "The replica is behind."]}]
        times = [("you", .12), ("save", .24), ("a", .50), ("new", .63), ("value", .86),
                 ("the", 1.53), ("replica", 1.72), ("is", 1.99), ("behind", 2.05)]
        spans, stats = align(beats, times, 30)
        self.assertEqual(spans, [(0, 46, "You save the new value."), (46, 100, "The replica is behind.")])
        self.assertEqual(stats["matched_words"], 8)

    def test_rejects_missing_speech(self):
        beats = [{"start": 0, "end": 90, "cues": ["Save your address.", "The app timed out."]}]
        with self.assertRaisesRegex(ValueError, "matched only"):
            align(beats, [("address", .5)], 30)
