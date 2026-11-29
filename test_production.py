import contextlib
import io
from argparse import Namespace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import curriculum_progress as progress
from episode import EPISODES, load_episode, spec_digest
from reel import load_production_voice, local_speaker, package_hashes, run_batch, write_json


class ProductionTests(unittest.TestCase):
    def test_shared_production_path_uses_the_approved_heart_profile(self):
        args = Namespace(model=Path("model"), voices=Path("voices"), whisper_model=Path(__file__),
                         voice_id=None, speed=None, pronunciations=None)
        profile = load_production_voice()
        with patch("reel.shutil.which", return_value="/bin/tool"), patch("reel.KokoroVoice") as speaker:
            local_speaker(args, profile)
        self.assertEqual(speaker.call_args.kwargs["voice_id"], "af_heart")
        self.assertEqual(speaker.call_args.kwargs["speed"], .98)
        self.assertEqual(profile["beat_gap_seconds"], .16)

    def test_batch_rejects_duplicate_ids_and_keeps_independent_specs(self):
        first = EPISODES / "replication-lag.json"
        second = EPISODES / "payment-idempotency.json"
        log = io.StringIO()
        with contextlib.redirect_stdout(log), contextlib.redirect_stderr(log), patch("reel.preflight"):
            code = run_batch([first, first, second], Namespace(validate=True))
        self.assertEqual(code, 1)
        self.assertIn("Duplicate episode ID in batch: replication-lag", log.getvalue())
        self.assertIn("Valid episode and layout: payment-idempotency", log.getvalue())

    def test_progress_checks_exact_render_and_requires_manual_milestone_order(self):
        row = {"id": "lost-update", "topic": "Lost update", "module": "Transactions"}
        episode = load_episode(EPISODES / "lost-update.json")
        planned = {"id": "future-topic", "topic": "Future topic", "module": "Transactions"}
        with tempfile.TemporaryDirectory() as temp, patch("curriculum_progress.preflight"):
            output = Path(temp)
            self.assertEqual(progress.lesson_status(planned, output, {})["status"], "planned")
            self.assertEqual(progress.lesson_status(row, output, {})["status"], "spec validated")
            with self.assertRaisesRegex(ValueError, "verified render"):
                progress.record_milestone(row, output, "reviewed", "Checked", None)

            package = output / "lost-update"
            package.mkdir()
            for name in ("lost-update.mp4", "lost-update.srt", "thumbnail.png", "instagram-caption.txt",
                         "learning-objectives.json", "sources.json", "api-cost.json"):
                (package / name).write_text(name, encoding="utf-8")
            quality = {"media_pass": True, "provenance": {
                "spec_sha256": spec_digest(episode), "artifacts_sha256": package_hashes(package, episode["id"])
            }}
            write_json(package / "quality.json", quality)
            self.assertEqual(progress.lesson_status(row, output, {})["status"], "rendered")
            with self.assertRaisesRegex(ValueError, "milestone order"):
                progress.record_milestone(row, output, "approved", "Out of order", None)
            progress.record_milestone(row, output, "reviewed", "Checked", None)
            progress.record_milestone(row, output, "approved", "Release approved", None)
            with self.assertRaisesRegex(ValueError, "published URL"):
                progress.record_milestone(row, output, "published", "Live", None)
            progress.record_milestone(row, output, "published", "Live", "https://example.com/reel")
            reviews = progress.read_reviews(output / "curriculum-reviews.json")
            self.assertEqual(progress.lesson_status(row, output, reviews)["status"], "published")

            (package / "lost-update.srt").write_text("Changed", encoding="utf-8")
            changed = progress.lesson_status(row, output, reviews)
            self.assertEqual(changed["status"], "spec validated")
            self.assertIn("files differ", changed["detail"])
            quality["provenance"]["artifacts_sha256"] = package_hashes(package, episode["id"])
            write_json(package / "quality.json", quality)
            self.assertEqual(progress.lesson_status(row, output, reviews)["status"], "rendered")
