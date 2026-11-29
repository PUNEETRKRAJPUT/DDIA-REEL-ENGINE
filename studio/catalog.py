"""Read the episode catalog, local packages and pilot ledger."""

from collections import Counter
from contextlib import closing
from datetime import datetime, timezone
from functools import lru_cache
from importlib.util import find_spec
import json
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess

from authoring import load_evidence, require_review
from budget import TOTAL_CAP
from canvas import FPS, H, W
from curriculum_progress import ID, package_status, read_reviews, read_roadmap
from design import COMPOSITION
from episode import load_episode, spec_digest
from motion import preflight
from reel import CACHE, load_production_voice


# Order reflects preferred production lineage. Each path is relative to the repo.
COLLECTIONS = {
    "studio": ("drafts/studio-production", "Studio renders", "production", None),
    "motion": ("drafts/motion-production", "Motion production", "production", None),
    "hybrid": ("drafts/hybrid-production", "Hybrid production", "production", None),
    "offline": ("drafts/transactions-live/offline/videos", "Offline transaction drafts", "offline",
                "drafts/transactions-live/offline"),
    "model-benchmark": ("drafts/model-benchmark/videos", "MVCC model benchmark draft", "archive",
                        "drafts/model-benchmark/specs"),
    "rehearsal": ("drafts/transactions-rehearsal/videos", "Transaction rehearsal", "archive",
                  "drafts/transactions-rehearsal/verified"),
    "live-pilot": ("drafts/live-experiment/videos", "Live authoring pilot", "archive", "drafts/live-experiment"),
    "legacy": ("drafts", "Early production", "archive", None),
    "hybrid-pilot": ("drafts/hybrid-pilot", "Hybrid pilot", "archive", None),
    "heart": ("drafts/heart-version", "Voice revision", "archive", None),
    "author-demo": ("drafts/authoring-demo/videos", "Authoring demo", "archive", "drafts/authoring-demo"),
    "author-proof": ("drafts/authoring-proof/videos", "Authoring proof", "archive", "drafts/authoring-proof"),
}

ASSETS = {"video": "{slug}.mp4", "cover": "thumbnail.png", "subtitles": "{slug}.srt"}
HASHED_METADATA = ("instagram-caption.txt", "learning-objectives.json", "sources.json", "api-cost.json")
AUTHOR_RECEIPTS = (
    ("Generation", "drafts/live-experiment/transaction-concurrency/generation.json"),
    ("Verification", "drafts/live-experiment/transaction-concurrency/verification.json"),
    ("Script", "drafts/transactions-live/verified/mvcc/script-response.json"),
)
BENCHMARK_DIR = "drafts/model-benchmark"
BENCHMARK_TRIALS = ("sol-medium", "astra-medium", "sol-high", "astra-high")


def read_object(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, UnicodeError, ValueError):
        return {}


def timestamp(path):
    return datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat(timespec="seconds")


@lru_cache(maxsize=40)
def checked_spec(path, modified, size):
    episode = load_episode(path)
    preflight(episode)
    return episode


def bounded_number(value):
    return value if type(value) is int and 0 <= value < 100_000_000 else None


class Catalog:
    def __init__(self, root):
        self.root = Path(root).resolve()

    def fixed(self, relative):
        """Reject aliases and symlinks, including in an allowlisted parent."""
        path = self.root / relative
        if not path.is_relative_to(self.root) or path.resolve() != path:
            raise ValueError("Path does not belong to the Studio catalog")
        return path

    def roadmap(self):
        return read_roadmap(self.fixed("curriculum/roadmap.json"))

    def modules(self):
        text = self.fixed("curriculum/README.md").read_text(encoding="utf-8")
        table = text.split("## Proposed modules", 1)[1].split("##", 1)[0]
        return [{"name": fields[0], "objective": fields[1], "prerequisites": fields[3]}
                for line in table.splitlines() if line.startswith("| ")
                and len(fields := [field.strip() for field in line.strip("|").split("|")]) == 4
                and fields[0] != "Module"]

    def spec_path(self, slug, collection=None):
        if not ID.fullmatch(slug):
            raise ValueError("Invalid lesson ID")
        work = COLLECTIONS[collection][3] if collection else None
        if work:
            path = self.fixed(f"{work}/{slug}/episode.json")
            if path.is_file():
                return path
        return self.fixed(f"episodes/{slug}.json")

    def episode(self, slug, collection=None):
        path = self.spec_path(slug, collection)
        stat = path.stat()
        data = checked_spec(path, stat.st_mtime_ns, stat.st_size)
        if data["id"] != slug:
            raise ValueError("Spec ID differs from the catalog ID")
        return data

    def package_path(self, collection, slug):
        if collection not in COLLECTIONS or not ID.fullmatch(slug):
            raise ValueError("Unknown package")
        return self.fixed(f"{COLLECTIONS[collection][0]}/{slug}")

    def asset(self, collection, slug, key):
        if key not in ASSETS:
            raise ValueError("Unknown asset")
        path = self.package_path(collection, slug) / ASSETS[key].format(slug=slug)
        path = self.fixed(path.relative_to(self.root))
        if not path.is_file():
            raise FileNotFoundError("Asset does not exist")
        return path

    def package(self, collection, slug, *, details=False):
        folder = self.package_path(collection, slug)
        video = self.asset(collection, slug, "video")
        output, label, lineage, _ = COLLECTIONS[collection]
        def metadata(name):
            return read_object(self.fixed(folder.relative_to(self.root) / name))
        quality = metadata("quality.json")
        if not quality:
            raise ValueError("Package does not have a media report")
        provenance = quality.get("provenance")
        episode = None
        try:
            episode = self.episode(slug, collection)
            for filename in (f"{slug}.srt", "thumbnail.png", *HASHED_METADATA):
                self.fixed(folder.relative_to(self.root) / filename)
            state = package_status(folder.parent, episode,
                                   read_reviews(self.fixed(f"{output}/curriculum-reviews.json")))
        except (OSError, ValueError):
            state = {"status": "stale", "milestones": []}
        links = {}
        for key in ASSETS:
            try:
                self.asset(collection, slug, key)
            except (OSError, ValueError):
                continue
            links[key] = f"/media/{collection}/{slug}/{key}"
        authoring = (self.authoring_info(slug, collection, state.get("package_sha256"))
                     if details or collection == "offline" else {})
        result = {
            "id": slug, "collection": collection, "label": label, "lineage": lineage,
            "topic": episode["topic"] if episode else slug.replace("-", " "),
            "number": episode["number"] if episode else None,
            "duration": quality.get("duration_seconds"), "assets": links,
            "modified": timestamp(video), "media_pass": quality.get("media_pass") is True,
            "reviewable": lineage in ("production", "offline") and "package_sha256" in state,
            "technical_review": authoring.get("technical_review"),
            "offline_technical_review": authoring.get("technical_review") if lineage == "offline" else None,
            "spec_matches": episode is not None and isinstance(provenance, dict)
            and provenance.get("spec_sha256") == spec_digest(episode),
            **state,
        }
        if details:
            text = self.fixed(folder.relative_to(self.root) / "instagram-caption.txt")
            result.update(quality=quality, sources=metadata("sources.json"),
                          render_cost=metadata("api-cost.json"), authoring=authoring,
                          caption=text.read_text(encoding="utf-8") if text.is_file() else "")
        return result

    def authoring_info(self, slug, collection=None, package_digest=None):
        paths = []
        if collection and COLLECTIONS[collection][3]:
            paths.append(COLLECTIONS[collection][3])
        if slug == "transaction-concurrency":
            paths.append("drafts/live-experiment")
        info, cost = {}, {}
        if collection == "studio" and package_digest:
            path = self.package_path(collection, slug).relative_to(self.root)
            record = read_object(self.fixed(path / "authoring-cost.json"))
            digest = spec_digest(self.episode(slug, collection))
            if record.get("package_sha256") == package_digest and record.get("spec_sha256") == digest:
                cost = record
                review = read_object(self.fixed(path / "technical-review.json"))
                if (review.get("spec_sha256") == digest and review.get("decision") == "approved"
                        and record.get("review_sha256") == spec_digest(review)):
                    info["technical_review"] = {key: review.get(key) for key in
                                                ("claim_notes", "example_animation_and_quiz")}
        for path in dict.fromkeys(paths):
            if cost:
                break
            cost = read_object(self.fixed(f"{path}/{slug}/authoring-cost.json"))
        if cost:
            keys = ("mode", "live_cost_upper_microdollars", "render_seconds", "editorial_cues_touched",
                    "live_requests_for_successful_stages", "final_spoken_words", "first_attempt_metrics", "stages")
            info["cost"] = {key: cost[key] for key in keys if key in cost}
        if collection in ("offline", "rehearsal"):
            fixture = f"fixtures/authoring/transactions/{slug}"
            review = read_object(self.fixed(f"{fixture}/review.json"))
            work = COLLECTIONS[collection][3]
            verification = read_object(self.fixed(f"{work}/{slug}/verification.json"))
            if review and verification.get("critique"):
                try:
                    episode = self.episode(slug, collection)
                    evidence = load_evidence(self.fixed(f"{fixture}/evidence.json"))
                    require_review(review, episode, evidence, verification["critique"], "fixture")
                except (OSError, ValueError):
                    pass
                else:
                    info["technical_review"] = {key: review[key] for key in
                                                ("claim_notes", "example_animation_and_quiz")}
        return info

    def library(self, rows):
        packages = []
        selected = {}
        for collection in COLLECTIONS:
            for row in rows:
                try:
                    item = self.package(collection, row["id"])
                except (OSError, ValueError):
                    continue
                primary = item["reviewable"] and item["id"] not in selected
                item["current"] = primary
                if primary:
                    selected[item["id"]] = item
                packages.append(item)
        return packages, selected

    def snapshot(self):
        rows = self.roadmap()
        packages, current = self.library(rows)
        lessons = []
        for row in rows:
            slug = row["id"]
            item = {**row, "status": "planned", "number": len(lessons) + 1, "production_spec": False,
                    "objectives": [row["objective"]] if row.get("objective") else [], "prerequisites": []}
            try:
                item["production_spec"] = self.spec_path(slug).is_file()
            except (OSError, ValueError):
                item.update(status="blocked", detail="Production spec path is unavailable")
                lessons.append(item)
                continue
            for collection in (None, "offline"):
                try:
                    episode = self.episode(slug, collection)
                except FileNotFoundError:
                    continue
                except (OSError, ValueError):
                    item["status"] = "blocked"
                    item["detail"] = "Spec or layout did not pass validation"
                    break
                item.update(status="spec validated", number=episode["number"],
                            objectives=episode["objectives"],
                            prerequisites=episode["prerequisites"])
                break
            if slug in current:
                item.update(status=current[slug]["status"], package=current[slug])
            lessons.append(item)
        counts = Counter(lesson["status"] for lesson in lessons)
        return {"lessons": lessons, "counts": counts, "modules": self.modules(), "packages": packages,
                "next": next((lesson for lesson in lessons if lesson["status"] == "planned"), None),
                "usage": self.usage(), "failure": self.failed_experiment(), "settings": self.settings()}

    def workspace(self, slug, collection=None):
        rows = self.roadmap()
        row = next((row for row in rows if row["id"] == slug), None)
        if row is None:
            raise FileNotFoundError("Unknown lesson")
        packages, current = self.library([row])
        collection = collection or current.get(slug, {}).get("collection")
        package = self.package(collection, slug, details=True) if collection else None
        try:
            episode = self.episode(slug, collection) if not package or package["spec_matches"] else None
        except FileNotFoundError:
            episode = None
        # Revision history tracks the production spec and the separate render versions.
        source = self.spec_path(slug)
        history = []
        if source.is_file() and shutil.which("git"):
            result = subprocess.run(["git", "log", "-8", "--format=%h%x09%as%x09%s", "--",
                                     str(source.relative_to(self.root))],
                                    cwd=self.root, capture_output=True, text=True, timeout=4,
                                    env={"PATH": "/opt/homebrew/bin:/usr/bin:/bin", "GIT_CONFIG_NOSYSTEM": "1"})
            history = [dict(zip(("commit", "date", "title"), line.split("\t", 2)))
                       for line in result.stdout.splitlines() if line.count("\t") >= 2]
        return {"lesson": row, "episode": episode, "package": package, "versions": packages, "history": history}

    def failed_experiment(self):
        path = self.fixed("drafts/transactions-live/experiment-summary.json")
        data = read_object(path).get("live")
        if not isinstance(data, dict) or data.get("accepted_scripts") != 0 or data.get("requests") != 1:
            return None
        keys = ("spoken_words", "minimum_words", "cost_usd_at_verified_token_rates", "latency_seconds", "requests")
        return {"lesson": "006 MVCC", "status": "Stopped at script validation", "date": timestamp(path),
                **{key: data.get(key) for key in keys}}

    def usage(self):
        stages = {}
        for name, relative in AUTHOR_RECEIPTS:
            request = read_object(self.fixed(relative)).get("request")
            request_id = request.get("request_id") if isinstance(request, dict) else None
            if isinstance(request_id, str):
                stages[request_id] = name
        planned = {}
        plans = [(name, f"{name}/script-plan.json") for name in BENCHMARK_TRIALS]
        plans.extend((name, f"{name}-plan.json") for name in ("storyboard", "verify"))
        for key, relative in plans:
            plan = read_object(self.fixed(f"{BENCHMARK_DIR}/{relative}"))
            request_id = plan.get("request_id")
            if isinstance(request_id, str):
                planned[request_id] = (key, plan)
                stages[request_id] = f"Benchmark {plan.get('stage', key)}"
        try:
            path = self.fixed("private/ledger.sqlite")
            with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=2)) as connection:
                fields = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                if "authoring_results" in fields:
                    records = connection.execute("""
                        SELECT r.request_id, r.reel_id, r.maximum, r.actual, a.kind,
                            CASE WHEN json_valid(a.payload) THEN json_extract(a.payload, '$.usage.input_tokens') END,
                            CASE WHEN json_valid(a.payload) THEN json_extract(a.payload, '$.usage.output_tokens') END,
                            CASE WHEN json_valid(a.payload) THEN
                                CASE WHEN json_type(a.payload, '$.provider_transcript') = 'text' THEN 'Voice audition'
                                     WHEN json_type(a.payload, '$.size') = 'text'
                                          AND json_type(a.payload, '$.quality') = 'text' THEN 'Image generation'
                                END
                            END
                        FROM reservations r LEFT JOIN authoring_results a USING(request_id) ORDER BY r.rowid DESC
                    """).fetchall()
                else:
                    records = [(*row, None, None, None, None) for row in connection.execute(
                        "SELECT request_id, reel_id, maximum, actual FROM reservations ORDER BY rowid DESC")]
        except (sqlite3.Error, ValueError):
            return {"available": False, "credit_balance": None, "rows": []}
        rows = []
        benchmark = {}
        for request, slug, maximum, actual, kind, inputs, outputs, media_stage in records:
            row = {"episode": slug, "stage": stages.get(request, media_stage or "Unattributed"),
                   "maximum": maximum, "actual": actual, "input_tokens": bounded_number(inputs),
                   "output_tokens": bounded_number(outputs),
                   "state": "Unresolved" if actual is None else "Not sent" if kind == "not_sent" else "Settled"}
            rows.append(row)
            if request in planned:
                key, plan = planned[request]
                benchmark[key] = {**row, "model": plan.get("model"), "effort": plan.get("effort")}
        result = read_object(self.fixed(f"{BENCHMARK_DIR}/summary.json"))
        grades = result.get("grades", {})
        settled = sum(row["actual"] or 0 for row in rows)
        reserved = sum(row["maximum"] for row in rows if row["actual"] is None)
        return {"available": True, "settled": settled, "reserved": reserved, "pilot_cap": TOTAL_CAP,
                "remaining": max(0, TOTAL_CAP - settled - reserved),
                "unresolved": sum(row["actual"] is None for row in rows),
                "request_count": sum(row["state"] != "Not sent" for row in rows),
                "credit_balance": None, "rows": rows,
                "benchmark": {
                    "selected": result.get("selected"),
                    "outcome": result.get("outcome"),
                    "settled": sum(row["actual"] or 0 for row in benchmark.values()),
                    "reserved": sum(row["maximum"] for row in benchmark.values() if row["actual"] is None),
                    "rows": [{**row, "result": grades.get(key)} for key, row in benchmark.items()],
                } if benchmark else None}

    def settings(self):
        profile = load_production_voice()
        return {"voice": {"name": "Kokoro Heart" if profile["voice_id"] == "af_heart" else profile["voice_id"],
                          "speed": profile["speed"], "gap": profile["beat_gap_seconds"]},
                "renderer": "Pillow", "design": "Beyond / CRUD", "paid_api": False,
                "format": {"width": W, "height": H, "fps": FPS},
                "caption_area": COMPOSITION["caption"],
                "dependencies": {name: bool(shutil.which(name)) for name in ("ffmpeg", "ffprobe", "whisper-cli")}
                | {name: find_spec(name) is not None for name in ("PIL", "kokoro_onnx", "soundfile")},
                "models": {name: (CACHE / name).is_file() for name in
                           ("kokoro-v1.0.onnx", "voices-v1.0.bin", "ggml-base.en.bin")},
                "outputs": [path for path, _, lineage, _ in COLLECTIONS.values() if lineage != "archive"]}
