"""Studio integration tests with isolated media, reviews and spending records."""

import os
from pathlib import Path
import shutil
import tempfile
from time import monotonic, sleep
import unittest
from unittest.mock import patch

try:
    from fastapi.testclient import TestClient
except ModuleNotFoundError:
    raise unittest.SkipTest("Install requirements-studio.txt to run Studio tests") from None

from budget import Budget
from episode import load_episode, spec_digest
from reel import package_hashes, write_json
from studio.app import create_app

SOURCE = Path(__file__).resolve().parent
SLUG = "lost-update"
API = "http://127.0.0.1:8765"
WRITE = {"Origin": API, "X-ReelEngine-Intent": "studio"}
EPISODE = f"/api/episode/{SLUG}"
MEDIA = f"/media/hybrid/{SLUG}"
REVIEW = f"/api/review/hybrid/{SLUG}"


class StudioTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        shutil.copytree(SOURCE / "curriculum", self.root / "curriculum")
        spec = self.root / "episodes" / f"{SLUG}.json"
        spec.parent.mkdir()
        shutil.copy2(SOURCE / "episodes" / spec.name, spec)
        self.episode = load_episode(spec)
        self.package = self.root / "drafts" / "hybrid-production" / SLUG
        self.package.mkdir(parents=True)
        for filename in ("thumbnail.png", "learning-objectives.json", "sources.json", "api-cost.json"):
            (self.package / filename).write_bytes(b"{}")
        (self.package / "instagram-caption.txt").write_text("Local caption.", encoding="utf-8")
        (self.package / f"{SLUG}.srt").write_text(
            "1\n00:00:00,000 --> 00:00:01,000\nOne, two.\n", encoding="utf-8")
        self.video = self.package / f"{SLUG}.mp4"
        self.video.write_bytes(b"0123456789")
        self.report()
        ledger = Budget(self.root / "private" / "ledger.sqlite")
        ledger.reserve("historic-receipt", SLUG, 9000)
        ledger.settle("historic-receipt", 3000, response={"usage": {
            "input_tokens": 120, "output_tokens": 60}, "private_response": "never send"})
        ledger.reserve("uncertain-receipt", "mvcc", 1500)
        self.engine = self.root / "reel.py"
        self.engine.write_text(
            "import os, sys, time\n"
            "assert 'OPENAI_API_KEY' not in os.environ\n"
            "print('Rendering · Example', flush=True)\n"
            "print('Secret redaction check sk-proj-test-EXAMPLE', flush=True)\n"
            "if '--validate' not in sys.argv: time.sleep(3)\n",
            encoding="utf-8",
        )
        self.client = self.enterContext(TestClient(create_app(self.root), base_url=API))

    def report(self):
        write_json(self.package / "quality.json", {
            "duration_seconds": 65.0, "media_pass": True,
            "provenance": {"spec_sha256": spec_digest(self.episode),
                           "artifacts_sha256": package_hashes(self.package, SLUG)},
        })

    def post(self, url, body, headers=WRITE):
        return self.client.post(url, json=body, headers=headers)

    def wait_for_job(self, key, states):
        deadline = monotonic() + 6
        while monotonic() < deadline:
            job = next(job for job in self.client.get("/api/jobs").json() if job["id"] == key)
            if job["state"] in states:
                return job
            sleep(.06)
        self.fail(f"Job did not reach {states}: {job}")

    def test_catalog_reads_roadmap_and_ledger_without_private_payloads(self):
        path = self.root / "private" / "ledger.sqlite"
        original_ledger = path.read_bytes()
        response = self.client.get("/api/studio")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(len(data["modules"]), 14)
        self.assertEqual(len(data["lessons"]), 15)
        self.assertEqual(data["counts"]["rendered"], 1)
        usage = data["usage"]
        self.assertEqual((usage["settled"], usage["reserved"], usage["remaining"]), (3000, 1500, 4995500))
        self.assertEqual(usage["rows"][1]["input_tokens"], 120)
        self.assertEqual(usage["unresolved"], 1)
        self.assertNotIn("historic-receipt", response.text)
        self.assertNotIn("never send", response.text)
        self.assertEqual(path.read_bytes(), original_ledger)

    def test_model_benchmark_shows_actual_settlements_from_ledger(self):
        folder = self.root / "drafts" / "model-benchmark"
        (folder / "sol-medium").mkdir(parents=True)
        write_json(folder / "sol-medium" / "script-plan.json", {
            "request_id": "counted-test", "model": "gpt-6.2-sol", "effort": "medium", "stage": "script",
        })
        write_json(folder / "summary.json", {
            "selected": "Sol medium", "grades": {"sol-medium": "Accepted · 24/30"},
            "outcome": "Reviewed by the producer.", "settled": 999999,
        })
        ledger = Budget(self.root / "private" / "ledger.sqlite", existing=True)
        ledger.reserve("counted-test", "mvcc", 90000)
        ledger.settle("counted-test", 20000, response={"usage": {"input_tokens": 1200, "output_tokens": 1800}})
        result = self.client.get("/api/studio").json()["usage"]["benchmark"]
        self.assertEqual(result["settled"], 20000)
        self.assertEqual(result["selected"], "Sol medium")
        self.assertEqual(result["rows"][0]["result"], "Accepted · 24/30")
        self.assertNotIn("request_id", result["rows"][0])

    def test_studio_production_cost_and_review_follow_exact_package(self):
        canonical = self.root / "drafts" / "studio-production" / SLUG
        shutil.copytree(self.package, canonical)
        review = {"spec_sha256": spec_digest(self.episode), "decision": "approved",
                  "example_animation_and_quiz": "Checked with PostgreSQL.", "claim_notes": {}}
        write_json(canonical / "technical-review.json", review)
        cost = {
            "package_sha256": spec_digest(self.client.get(EPISODE).json()["package"]["quality"]["provenance"]),
            "spec_sha256": spec_digest(self.episode), "review_sha256": spec_digest(review),
            "mode": "live", "live_cost_upper_microdollars": 6666,
            "stages": [{"stage": "script", "model": "gpt-6.2-astra", "effort": "high", "microdollars": 6666}],
        }
        write_json(canonical / "authoring-cost.json", cost)
        package = self.client.get(EPISODE).json()["package"]
        self.assertEqual(package["collection"], "studio")
        self.assertEqual(package["authoring"]["cost"]["live_cost_upper_microdollars"], 6666)
        self.assertEqual(package["technical_review"]["example_animation_and_quiz"], "Checked with PostgreSQL.")
        write_json(canonical / "technical-review.json", {**review, "example_animation_and_quiz": "Changed"})
        self.assertIsNone(self.client.get(EPISODE).json()["package"]["technical_review"])
        write_json(canonical / "authoring-cost.json", {**cost, "package_sha256": "stale"})
        self.assertNotIn("cost", self.client.get(EPISODE).json()["package"]["authoring"])

    def test_host_origin_intent_and_typed_job_requests(self):
        self.assertEqual(self.client.get("/", headers={"Host": "elsewhere.invalid:8765"}).status_code, 400)
        body = {"action": "render", "episodes": [SLUG]}
        for headers in ({}, {"Origin": "https://elsewhere.invalid", "X-ReelEngine-Intent": "studio"}, {"Origin": API}):
            self.assertEqual(self.post("/api/jobs", body, headers).status_code, 403)
        self.assertEqual(self.post("/api/jobs", {**body, "command": "touch anything"}).status_code, 422)
        self.assertEqual(self.post("/api/jobs", {**body, "episodes": ["../../private"]}).status_code, 409)
        self.assertEqual(self.client.get("/api/jobs").json(), [])
        self.assertIn("frame-ancestors 'none'", self.client.get("/").headers["content-security-policy"])

    def test_invalid_production_spec_stays_selectable_for_validation(self):
        path = self.root / "episodes" / f"{SLUG}.json"
        path.write_text('{"incomplete":true}', encoding="utf-8")
        lesson = next(row for row in self.client.get("/api/studio").json()["lessons"] if row["id"] == SLUG)
        self.assertEqual(lesson["status"], "blocked")
        self.assertTrue(lesson["production_spec"])

    def test_media_ranges_download_and_paths(self):
        response = self.client.get(f"{MEDIA}/video", headers={"Range": "bytes=2-4"})
        self.assertEqual(response.status_code, 206)
        self.assertEqual(response.content, b"234")
        self.assertIn("attachment", self.client.get(f"{MEDIA}/cover?download=true").headers["content-disposition"])
        track = self.client.get(f"{MEDIA}/track")
        self.assertIn("00:00:00.000 --> 00:00:01.000", track.text)
        self.assertIn("One, two.", track.text)
        self.assertEqual(self.client.get(f"{MEDIA}/quality.json").status_code, 404)
        self.assertEqual(self.client.get(f"/media/private/{SLUG}/video").status_code, 404)
        secret = self.root / "private" / "simulated.txt"
        secret.write_text("never served", encoding="utf-8")
        self.video.unlink()
        self.video.symlink_to(secret)
        self.assertEqual(self.client.get(f"{MEDIA}/video").status_code, 404)

    def test_review_requires_notes_exact_digest_and_milestone_order(self):
        data = self.client.get(EPISODE).json()
        digest = data["package"]["package_sha256"]
        reviewed = {"stage": "reviewed", "digest": digest,
                    "technical": "Checked both lock events against PostgreSQL documentation.",
                    "playback": "Checked caption timing and the clear lock marker during playback."}
        self.assertEqual(self.post(REVIEW, {**reviewed, "playback": "fine"}).status_code, 409)
        approval = {"stage": "approved", "digest": digest,
                    "note": "Approved this exact rendition after reviewing the finished clip."}
        self.assertEqual(self.post(REVIEW, approval).status_code, 409)
        self.assertEqual(self.post(REVIEW, reviewed).status_code, 200)
        self.assertEqual(self.post(REVIEW, approval).status_code, 200)
        publish = {"stage": "published", "digest": digest,
                   "note": "Recorded the public address after manual publishing."}
        self.assertEqual(self.post(REVIEW, {**publish, "url": "http://example.org"}).status_code, 409)
        self.assertEqual(self.post(REVIEW, {**publish, "url": "https://example.org/reel"}).status_code, 200)
        self.assertEqual(self.client.get(EPISODE).json()["package"]["status"], "published")
        self.video.write_bytes(b"replacement with a different digest")
        self.report()
        self.assertEqual(self.post(REVIEW, reviewed).status_code, 409)
        fresh = self.client.get(EPISODE).json()["package"]
        self.assertEqual(fresh["status"], "rendered")
        self.assertEqual(fresh["milestones"], [])
        self.assertNotEqual(fresh["package_sha256"], digest)

    def test_local_queue_serializes_actions_and_cancels(self):
        self.enterContext(patch.dict(os.environ, {"OPENAI_API_KEY": "test-only-not-a-credential"}))
        first = self.post("/api/jobs", {"action": "render", "episodes": [SLUG]}).json()
        self.wait_for_job(first["id"], ("Running",))
        second = self.post("/api/jobs", {"action": "validate", "episodes": [SLUG]}).json()
        self.assertEqual(self.wait_for_job(second["id"], ("Queued",))["state"], "Queued")
        self.assertEqual(self.post(f"/api/jobs/{first['id']}/cancel", {}).status_code, 200)
        self.wait_for_job(first["id"], ("Cancelled",))
        checked = self.wait_for_job(second["id"], ("Completed",))
        self.assertTrue(any("[redacted]" in line for line in checked["logs"]))
        self.assertNotIn("sk-proj-test", str(checked["logs"]))
