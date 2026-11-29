"""A single local worker that invokes only ReelEngine's validation and rendering CLI."""

from collections import deque
from datetime import datetime, timezone
from fcntl import LOCK_EX, LOCK_NB, flock
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
from tempfile import NamedTemporaryFile
from threading import Condition, Thread
from time import monotonic
from uuid import uuid4

ACTIVE = ("Queued", "Running", "Cancelling")
ESCAPES = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]|[\x00-\x08\x0b-\x1f\x7f]")
SECRET = re.compile(r"(?i)\b(?:sk-[\w-]{8,}|bearer\s+[\w.-]{8,}|(?:api[_ -]?key|token)\s*[=:]\s*\S+)")
STAGES = {"Valid episode": "Validating layout", "Producing": "Preparing episode",
          "Synthesizing": "Synthesizing narration", "Aligning captions": "Aligning subtitles",
          "Rendering": "Rendering video", "Verified package": "Verifying package"}


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def stop_group(process, timeout=2):
    try:
        os.killpg(process.pid, signal.SIGTERM)
    except ProcessLookupError:
        return
    try:
        process.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        pass
    # The parent can exit first while a render child is still alive.
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


class Jobs:
    def __init__(self, catalog):
        self.catalog = catalog
        self.root = catalog.fixed("drafts/studio-runtime")
        self.history = catalog.fixed("drafts/studio-runtime/jobs.json")
        self.output = catalog.fixed("drafts/studio-production")
        self.records = {}
        self.queue = deque()
        self.ready = Condition()
        self.closing = False
        self.process = None
        self.running = None
        self.lock_file = None

    def start(self):
        self.root.mkdir(parents=True, exist_ok=True)
        self.lock_file = self.catalog.fixed("drafts/studio-runtime/studio.lock").open("a")
        try:
            flock(self.lock_file, LOCK_EX | LOCK_NB)
        except BlockingIOError:
            self.lock_file.close()
            raise RuntimeError("Another ReelEngine Studio instance is already running") from None
        try:
            self.records = json.loads(self.history.read_text(encoding="utf-8"))
        except FileNotFoundError:
            self.records = {}
        except (OSError, ValueError):
            self.lock_file.close()
            raise RuntimeError("Studio job history is unreadable") from None
        for job in self.records.values():
            if job["state"] in ACTIVE:
                job.update(state="Failed", stage="Interrupted", finished=now(),
                           error="Studio stopped before this job finished.")
        self.save()
        self.thread = Thread(target=self.work, name="local-render-worker", daemon=True)
        self.thread.start()

    def close(self):
        with self.ready:
            self.closing = True
            for job in self.records.values():
                if job["state"] in ACTIVE:
                    job.update(state="Cancelled", stage="Studio closed", finished=now())
            process = self.process
            self.save()
            self.ready.notify_all()
        if process:
            stop_group(process)
        self.thread.join(timeout=5)
        self.lock_file.close()

    def save(self):
        # Avoid growing the local history indefinitely. Active jobs are always retained.
        finished = [key for key, job in self.records.items() if job["state"] not in ACTIVE]
        for key in finished[:-60]:
            del self.records[key]
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.root, delete=False) as pending:
            json.dump(self.records, pending)
        Path(pending.name).replace(self.history)

    def list(self):
        with self.ready:
            return [{**job, "elapsed": round(monotonic() - self.running[1], 1)
                     if self.running and self.running[0] == job["id"] else job["elapsed"]}
                    for job in reversed(tuple(self.records.values()))]

    def submit(self, action, slugs):
        if action not in ("validate", "render") or not slugs or len(slugs) != len(set(slugs)):
            raise ValueError("Select distinct production episodes and a supported action")
        allowed = {row["id"] for row in self.catalog.roadmap()}
        paths = [self.catalog.spec_path(slug) for slug in slugs if slug in allowed]
        if len(paths) != len(slugs) or not all(path.is_file() for path in paths):
            raise ValueError("Only existing production specs can be queued")
        key = uuid4().hex
        job = {"id": key, "action": action, "episodes": slugs, "state": "Queued", "stage": "Waiting for worker",
               "created": now(), "finished": None, "elapsed": 0, "logs": [], "error": None}
        with self.ready:
            if len(self.queue) >= 8 or self.closing:
                raise ValueError("The local production queue is full or shutting down")
            if any(record["state"] in ACTIVE and record["action"] == action
                   and set(record["episodes"]).intersection(slugs) for record in self.records.values()):
                raise ValueError("An episode is already queued for this action")
            self.records[key] = job
            self.queue.append((key, action, paths))
            self.save()
            self.ready.notify()
        return job.copy()

    def cancel(self, key):
        with self.ready:
            job = self.records.get(key)
            if job is None or job["state"] not in ("Queued", "Running"):
                raise ValueError("This job is no longer cancellable")
            process = self.process if self.running and self.running[0] == key else None
            if job["state"] == "Queued":
                job.update(state="Cancelled", stage="Cancelled", finished=now())
                self.queue = deque(item for item in self.queue if item[0] != key)
            else:
                job.update(state="Cancelling", stage="Stopping local process")
            self.save()
        if process:
            stop_group(process)

    def work(self):
        while True:
            with self.ready:
                self.ready.wait_for(lambda: self.closing or self.queue)
                if self.closing:
                    return
                key, action, paths = self.queue.popleft()
                job = self.records[key]
                started = monotonic()
                self.running = key, started
                job.update(state="Running", stage="Validating layout")
                self.save()
            try:
                code = self.run(job, action, paths)
                error = None if code == 0 else f"Engine exited with code {code}. See the job log."
            except (OSError, ValueError, subprocess.SubprocessError):
                error = "Studio could not start or read the local engine."
            with self.ready:
                self.process = self.running = None
                if job["state"] in ("Cancelling", "Cancelled"):
                    job.update(state="Cancelled", stage="Cancelled", error=None)
                elif error:
                    job.update(state="Failed", stage="Failed", error=error)
                else:
                    job.update(state="Completed", stage="Finished")
                job.update(elapsed=round(monotonic() - started, 2), finished=now())
                self.save()

    def run(self, job, action, paths):
        entry = self.catalog.fixed("reel.py")
        out = self.catalog.fixed(self.output.relative_to(self.catalog.root))
        # Paths are recalculated before spawn so a queued spec cannot turn into a symlink.
        paths = [self.catalog.fixed(path.relative_to(self.catalog.root)) for path in paths]
        for path in paths:
            self.catalog.package_path("studio", path.stem)
        args = [sys.executable, "-u", str(entry), *map(str, paths), "--output", str(out)]
        if action == "validate":
            args.append("--validate")
        env = {key: os.environ[key] for key in ("HOME", "PATH", "TMPDIR", "LANG") if key in os.environ}
        with self.ready:
            if job["state"] != "Running":
                return 0
            process = subprocess.Popen(args, cwd=self.catalog.root, env=env, start_new_session=True,
                                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                       encoding="utf-8", errors="replace")
            self.process = process
        with process:
            for line in process.stdout:
                line = ESCAPES.sub("", line).strip().replace(str(self.catalog.root) + "/", "")
                home = env.get("HOME")
                if home:
                    line = line.replace(home + "/", "~/")
                line = SECRET.sub("[redacted]", line)[:500]
                if not line:
                    continue
                with self.ready:
                    job["logs"] = [*job["logs"][-79:], line]
                    if job["state"] == "Running":
                        job["stage"] = next((stage for prefix, stage in STAGES.items()
                                             if line.startswith(prefix)), job["stage"])
                    self.save()
            return process.wait()
