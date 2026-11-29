import copy
import json
import tempfile
import unittest
from pathlib import Path

from alignment import align
from canvas import pt
from episode import EpisodeError, load_episode, validate_episode
from motion import (
    BG, MINT, SLOTS, STAGE_BOX, TONES, WAITING_DISTANCE, ScenePainter,
    cue_synced_visual, flow_state, preflight, route,
)

ROOT = Path(__file__).parent
PAYMENT = ROOT / "episodes" / "payment-idempotency.json"


class EpisodeTests(unittest.TestCase):
    def test_all_episodes_use_the_same_loader_and_layout(self):
        for path in sorted((ROOT / "episodes").glob("*.json")):
            if path.name.endswith(".schema.json"):
                continue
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

    def test_anchored_update_waits_for_its_narration_and_then_changes_stock(self):
        episode = load_episode(ROOT / "episodes" / "lost-update.json")
        code, corrected = episode["scenes"][3]["beats"]
        timed = cue_synced_visual(corrected["visual"], [(0, .31), (.31, .70), (.70, 1)])
        self.assertEqual(flow_state(timed, .38)[0]["top"]["value"], "9")
        waiting, _, _ = flow_state(timed, .69)
        self.assertEqual(waiting["right"]["value"], "Waiting")
        self.assertEqual(waiting["top"]["value"], "9")
        releasing, event, _ = flow_state(timed, .74)
        self.assertEqual(event["status"], "released")
        self.assertEqual(releasing["right"]["value"], "Waiting")
        released, event, _ = flow_state(timed, .78)
        self.assertEqual(event["status"], "released")
        self.assertEqual(released["right"]["value"], "Ready")
        executing, event, amount = flow_state(timed, .82)
        self.assertEqual(event["status"], "updated")
        self.assertLess(amount, 1)
        self.assertEqual(executing["right"]["value"], "Ready")
        self.assertEqual(executing["top"]["value"], "9")
        self.assertEqual(executing["top"]["detail"], "A released the row lock")
        self.assertEqual(flow_state(timed, 1)[0]["top"]["value"], "8")
        corrected["visual"]["events"][-1]["cue"] = 3
        with self.assertRaisesRegex(EpisodeError, "cue does not exist"):
            validate_episode(episode)
        corrected["visual"]["events"][-1]["cue"] = 2
        code["visual"]["highlights"][0] = [4]
        with self.assertRaisesRegex(EpisodeError, "code highlights"):
            validate_episode(episode)

    def test_waiting_packet_stays_short_of_the_database_during_release(self):
        episode = load_episode(ROOT / "episodes" / "lost-update.json")
        scene = episode["scenes"][3]
        painter = ScenePainter(episode, scene, 1, [(0, .31), (.31, .70), (.70, 1)])
        path = route("right", "top")
        (x, y), _ = path.position(WAITING_DISTANCE)
        color = tuple(bytes.fromhex(TONES["warn"][1:]))
        marker = (pt(x - 6), pt(y - 6), pt(x + 6), pt(y + 6))
        for phase in (.69, .74):
            frame = painter.frame(phase, 2.0, .5, scene["beats"][1]["cues"][1], 1)
            self.assertIn(color, {rgb for _, rgb in frame.crop(marker).getcolors(1000)})
        frame = painter.frame(.78, 2.0, .5, scene["beats"][1]["cues"][2], 2)
        self.assertNotIn(color, {rgb for _, rgb in frame.crop(marker).getcolors(1000)})

    def test_stage_dissolve_preserves_the_new_caption(self):
        episode = load_episode(ROOT / "episodes" / "lost-update.json")
        scene = episode["scenes"][3]
        code = ScenePainter(episode, scene, 0)
        old_stage = code.frame(1, 1, .5, scene["beats"][0]["cues"][2], 2).crop(STAGE_BOX)
        flow = ScenePainter(episode, scene, 1)
        args = (0, 0, .5, scene["beats"][1]["cues"][0])
        initial = flow.frame(*args, previous_stage=old_stage, transition_seconds=.24)
        straight_cut = flow.frame(*args)
        self.assertEqual(initial.crop(STAGE_BOX).tobytes(), old_stage.tobytes())
        below_stage = (0, STAGE_BOX[3], initial.width, initial.height)
        self.assertEqual(initial.crop(below_stage).tobytes(), straight_cut.crop(below_stage).tobytes())

    def test_prediction_hides_the_answer_takeaway_until_reveal(self):
        episode = load_episode(PAYMENT)
        scene = episode["scenes"][-1]
        for beat, color in enumerate((BG, MINT)):
            painter = ScenePainter(episode, scene, beat)
            frame = painter.frame(.5, 1, .5, scene["beats"][beat]["cues"][0])
            self.assertEqual(frame.getpixel((pt(51), pt(900))), tuple(bytes.fromhex(color[1:])))

    def test_bidirectional_routes_have_separate_ports_outside_cards(self):
        for origin, destination in (("top", "left"), ("top", "right"),
                                    ("top", "bottom"), ("left", "right")):
            with self.subTest(origin=origin, destination=destination):
                outbound = route(origin, destination)
                inbound = route(destination, origin)
                self.assertNotEqual(outbound.points[0], inbound.points[-1])
                self.assertNotEqual(outbound.points[-1], inbound.points[0])
                # The wide bottom card is an alternative to the split row.
                slots = ("top", "bottom") if "bottom" in (origin, destination) else ("top", "left", "right")
                for track in (outbound, inbound):
                    for step in range(101):
                        (x, y), _ = track.position(step / 100)
                        for slot in slots:
                            left, top, width, height = SLOTS[slot]
                            self.assertFalse(left < x < left + width and top < y < top + height)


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
