#!/usr/bin/env python3
"""Report local curriculum progress and record explicit review milestones."""

import argparse
from collections import Counter
from datetime import datetime, timezone
from fcntl import LOCK_EX, flock
import json
import re
from pathlib import Path
import tempfile
from urllib.parse import urlsplit

from episode import EPISODES, load_episode, spec_digest
from motion import preflight
from reel import package_hashes, write_json

ROADMAP = Path(__file__).with_name("curriculum") / "roadmap.json"
MILESTONES = ("reviewed", "approved", "published")
ID = re.compile(r"[a-z][a-z0-9-]{0,47}")


def read_roadmap(path):
    roadmap = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(roadmap, list) or not roadmap:
        raise ValueError("Roadmap must be a nonempty list")
    seen = set()
    for row in roadmap:
        keys = ("id", "topic", "module")
        if not isinstance(row, dict) or any(
            not isinstance(row.get(key), str) or not row[key].strip() for key in keys
        ):
            raise ValueError("Each roadmap item needs an ID, topic and module")
        if not ID.fullmatch(row["id"]) or row["id"] in seen:
            raise ValueError(f"Invalid or duplicate roadmap ID: {row['id']}")
        seen.add(row["id"])
    return roadmap


def read_reviews(path):
    try:
        reviews = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    if not isinstance(reviews, dict):
        raise ValueError("Review records must be a JSON object")
    return reviews


def verified_package(output, episode):
    slug = episode["id"]
    folder = output / slug
    report = json.loads((folder / "quality.json").read_text(encoding="utf-8"))
    if not isinstance(report, dict) or report.get("media_pass") is not True:
        raise ValueError("Package has no passing media report")
    provenance = report.get("provenance")
    if not isinstance(provenance, dict) or provenance.get("spec_sha256") != spec_digest(episode):
        raise ValueError("Render is older than the current spec or lacks provenance")
    if provenance.get("artifacts_sha256") != package_hashes(folder, slug):
        raise ValueError("Package files differ from the verified render")
    return spec_digest(provenance)


def current_milestones(reviews, slug, digest):
    packages = reviews.get(slug, {})
    if not isinstance(packages, dict):
        raise ValueError(f"{slug}: invalid package review history")
    records = packages.get(digest, [])
    if not isinstance(records, list) or any(not isinstance(record, dict) for record in records):
        raise ValueError(f"{slug}: invalid review records")
    if [record.get("stage") for record in records] != list(MILESTONES[:len(records)]):
        raise ValueError(f"{slug}: invalid review order")
    return records


def package_status(output, episode, reviews):
    digest = verified_package(output, episode)
    records = current_milestones(reviews, episode["id"], digest)
    return {"status": records[-1]["stage"] if records else "rendered",
            "package_sha256": digest, "milestones": records}


def lesson_status(row, output, reviews):
    slug = row["id"]
    path = EPISODES / f"{slug}.json"
    result = {**row, "status": "planned"}
    if not path.is_file():
        return result
    try:
        episode = load_episode(path)
        if episode["id"] != slug:
            raise ValueError(f"Spec ID {episode['id']} does not match the roadmap")
        preflight(episode)
    except (OSError, ValueError) as exc:
        return {**result, "status": "blocked", "detail": str(exc)}

    result.update(status="spec validated", number=episode["number"])
    try:
        return {**result, **package_status(output, episode, reviews)}
    except FileNotFoundError:
        return {**result, "detail": "Verified package is missing or incomplete"}
    except (OSError, ValueError) as exc:
        return {**result, "detail": str(exc)}

def report(roadmap, output, reviews):
    lessons = [lesson_status(row, output, reviews) for row in roadmap]
    counts = Counter(row["status"] for row in lessons)
    return {"total": len(lessons), "counts": dict(counts), "lessons": lessons}


def record_milestone(lesson, output, stage, note, url, *, episode=None, expected_digest=None):
    if not note.strip():
        raise ValueError("Provide a review note with --note")
    if stage == "published":
        parsed = urlsplit(url or "")
        if parsed.scheme != "https" or not parsed.hostname:
            raise ValueError("Provide the manually published URL with --url")
    elif url:
        raise ValueError("--url is for a published milestone")

    if episode is not None and episode["id"] != lesson["id"]:
        raise ValueError("Episode does not match the lesson")
    output.mkdir(parents=True, exist_ok=True)
    path = output / "curriculum-reviews.json"
    with (output / ".curriculum-reviews.lock").open("a") as lock:
        flock(lock, LOCK_EX)
        reviews = read_reviews(path)
        current = (package_status(output, episode, reviews) if episode is not None
                   else lesson_status(lesson, output, reviews))
        if "package_sha256" not in current:
            raise ValueError("A verified render is required before recording review")
        if expected_digest is not None and current["package_sha256"] != expected_digest:
            raise ValueError("The package changed. Open the current render before recording a milestone")
        records = current["milestones"]
        if len(records) == len(MILESTONES) or stage != MILESTONES[len(records)]:
            raise ValueError(f"Cannot mark {stage} from {current['status']}; follow milestone order")
        record = {"stage": stage, "note": note.strip(),
                  "recorded_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        if url:
            record["url"] = url
        digest = current["package_sha256"]
        reviews.setdefault(lesson["id"], {})[digest] = [*records, record]
        with tempfile.TemporaryDirectory(prefix=".progress-", dir=output) as directory:
            pending = Path(directory) / path.name
            write_json(pending, reviews)
            pending.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("drafts"))
    parser.add_argument("--roadmap", type=Path, default=ROADMAP)
    parser.add_argument("--json", action="store_true", help="print the progress report as JSON")
    commands = parser.add_subparsers(dest="command")
    mark = commands.add_parser("mark", help="record a manual review, approval or publication")
    mark.add_argument("id")
    mark.add_argument("stage", choices=MILESTONES)
    mark.add_argument("--note", required=True)
    mark.add_argument("--url")
    args = parser.parse_args()
    try:
        roadmap = read_roadmap(args.roadmap)
        if args.command == "mark":
            lesson = next((row for row in roadmap if row["id"] == args.id), None)
            if lesson is None:
                raise ValueError(f"Unknown roadmap ID: {args.id}")
            record_milestone(lesson, args.output, args.stage, args.note, args.url)
            print(f"{args.id}: {args.stage}")
            return
        progress = report(roadmap, args.output, read_reviews(args.output / "curriculum-reviews.json"))
        if args.json:
            print(json.dumps(progress, indent=2, ensure_ascii=False))
            return
        for row in progress["lessons"]:
            number = f"{row['number']:03d}" if "number" in row else "   "
            detail = f" · {row['detail']}" if "detail" in row else ""
            print(f"{number}  {row['status']:<15} {row['topic']} ({row['module']}){detail}")
        counts = ", ".join(f"{count} {status}" for status, count in progress["counts"].items())
        print(f"Total {progress['total']} · {counts}")
    except (OSError, ValueError) as exc:
        parser.exit(1, f"curriculum: {exc}\n")


if __name__ == "__main__":
    main()
