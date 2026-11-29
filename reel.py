#!/usr/bin/env python3
"""Validate and render a complete local video package from an episode JSON file."""

import argparse
from bisect import bisect_right
from collections import Counter
from hashlib import file_digest
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import wave

from alignment import align, transcribe
from canvas import FPS, H, SR, W
from design import MOTION
from episode import EPISODES, load_episode, spec_digest
from motion import STAGE_BOX, ScenePainter, preflight, thumbnail
from qa import audit
from voice import KokoroVoice, checked_pronunciations, load_pronunciations

CACHE = Path.home() / ".cache/reelengine"
PRODUCTION_VOICE = Path(__file__).with_name("production-voice.json")
SAMPLES_PER_FRAME = SR // FPS


def load_production_voice():
    profile = json.loads(PRODUCTION_VOICE.read_text(encoding="utf-8"))
    if (not isinstance(profile, dict) or not isinstance(profile.get("voice_id"), str)
            or not profile["voice_id"] or type(profile.get("speed")) not in (int, float)
            or not 0.8 <= profile["speed"] <= 1.3
            or type(profile.get("beat_gap_seconds")) not in (int, float)
            or not 0 <= profile["beat_gap_seconds"] <= 1):
        raise ValueError("Invalid production narration profile")
    checked_pronunciations(profile.get("pronunciations"))
    return profile


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
                    encoding="utf-8")


def package_hashes(package, slug):
    names = (f"{slug}.mp4", f"{slug}.srt", "thumbnail.png", "instagram-caption.txt",
             "learning-objectives.json", "sources.json", "api-cost.json")
    hashes = {}
    for name in names:
        with (package / name).open("rb") as source:
            hashes[name] = file_digest(source, "sha256").hexdigest()
    return hashes


def stamp(frame):
    millis = round(frame * 1000 / FPS)
    minutes, millis = divmod(millis, 60_000)
    hours, minutes = divmod(minutes, 60)
    seconds, millis = divmod(millis, 1000)
    return f"{hours:02}:{minutes:02}:{seconds:02},{millis:03}"


def make_audio(episode, speaker, directory, beat_gap_seconds):
    timeline = []
    frame = 0
    audio = directory / "narration.wav"
    normalized = directory / "normalized.wav"
    with wave.open(str(audio), "wb") as combined:
        combined.setparams((1, 2, SR, 0, "NONE", "not compressed"))
        for scene_index, scene in enumerate(episode["scenes"], 1):
            print(f"Synthesizing {scene_index}/{len(episode['scenes'])} · {scene['label']}", flush=True)
            for index, beat in enumerate(scene["beats"]):
                source = speaker.synthesize(" ".join(beat["cues"]), directory / "voice.wav")
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(source),
                                "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", str(normalized)],
                               check=True)
                with wave.open(str(normalized), "rb") as clip:
                    samples = clip.getnframes()
                    duration = samples / SR
                    if not .3 <= duration <= 30:
                        raise ValueError(f"Unexpected narration duration in {scene['label']}: {duration:.2f}s")
                    combined.writeframes(clip.readframes(samples))
                count = math.ceil((duration + beat_gap_seconds + beat.get("hold", 0)) * FPS)
                combined.writeframes(b"\0" * (count * SAMPLES_PER_FRAME - samples) * 2)
                timeline.append({"scene": scene, "index": index, "start": frame, "end": frame + count,
                                 "speech_frames": math.ceil(samples / SAMPLES_PER_FRAME), "cues": beat["cues"]})
                frame += count
    if not 60 <= frame / FPS <= 180:
        raise ValueError(f"Episode lasts {frame / FPS:.2f}s. Target 60–180 seconds.")
    return audio, timeline


def prepare_soundtrack(audio, directory):
    soundtrack = directory / "soundtrack.m4a"
    recognition_audio = directory / "recognition.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(audio),
                    "-af", "loudnorm=I=-17:TP=-3:LRA=11",
                    "-c:a", "aac", "-b:a", "128k", "-ar", "48000", str(soundtrack)],
                   check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(soundtrack),
                    "-ar", "16000", "-ac", "1", str(recognition_audio)], check=True)
    return soundtrack, recognition_audio


def encode(episode, timeline, spans, audio, video):
    total = timeline[-1]["end"]
    cue_ends = [end for _, end, _ in spans]
    command = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", str(audio),
               "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-threads", "4",
               "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", str(video)]
    proc = subprocess.Popen(command, stdin=subprocess.PIPE)
    try:
        first_cue = 0
        previous_stage = None
        previous_type = None
        for beat in timeline:
            scene = beat["scene"]
            if beat["index"] == 0:
                print(f"Rendering · {scene['label']}", flush=True)
            end_cue = first_cue + len(beat["cues"])
            speech_end = max(1, beat["speech_frames"] - 1)
            windows = [(max(0, start - beat["start"]) / speech_end,
                        min(1, (end - beat["start"]) / speech_end))
                       for start, end, _ in spans[first_cue:end_cue]]
            painter = ScenePainter(episode, scene, beat["index"], windows)
            timing_frames = (beat["end"] - beat["start"] if painter.visual["type"] == "quiz"
                             else beat["speech_frames"])
            current_type = painter.visual["type"]
            code_to_flow = previous_type == "code" and current_type == "flow"
            same_layout_cut = (beat["index"] == 0 and current_type == previous_type
                               and current_type in ("flow", "cards"))
            transition = previous_stage if code_to_flow or same_layout_cut else None
            blend_seconds = MOTION["code_to_flow_seconds" if code_to_flow else "scene_transition_seconds"]
            for frame in range(beat["start"], beat["end"]):
                elapsed = frame - beat["start"]
                phase = min(1, elapsed / max(1, timing_frames - 1))
                cue_index = bisect_right(cue_ends, frame)
                image = painter.frame(phase, elapsed / FPS, frame / (total - 1), spans[cue_index][2],
                                      cue_index - first_cue, transition, blend_seconds)
                proc.stdin.write(image.tobytes())
            previous_type = painter.visual["type"]
            previous_stage = image.crop(STAGE_BOX)
            first_cue = end_cue
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("FFmpeg encoding failed")
    finally:
        if not proc.stdin.closed:
            proc.stdin.close()
        if proc.poll() is None:
            proc.kill()
            proc.wait()


def write_package(package, video, episode, spans, stats, speaker, beat_gap_seconds):
    subtitles = [f"{i}\n{stamp(start)} --> {stamp(end)}\n{cue}"
                 for i, (start, end, cue) in enumerate(spans, 1)]
    video.with_suffix(".srt").write_text("\n\n".join(subtitles) + "\n", encoding="utf-8")
    thumbnail(episode).save(package / "thumbnail.png")
    (package / "instagram-caption.txt").write_text(episode["caption"] + "\n", encoding="utf-8")
    write_json(package / "learning-objectives.json", {
        key: episode[key] for key in ("topic", "objectives", "prerequisites", "tradeoffs", "assumptions")
    })
    write_json(package / "sources.json", {
        "sources": episode["sources"], "claims": episode["claims"],
        "scenes": [{"label": scene["label"], "claims": scene["claims"]} for scene in episode["scenes"]],
    })
    write_json(package / "api-cost.json", {"api_calls": 0, "api_cost_usd": 0})
    quality = audit(video)
    quality["subtitle_alignment"] = stats
    quality["narration"] = {"provider": "kokoro-onnx", "voice": speaker.voice_id,
                            "speed": speaker.speed, "beat_gap_seconds": beat_gap_seconds}
    quality["provenance"] = {
        "spec_sha256": spec_digest(episode),
        "artifacts_sha256": package_hashes(package, episode["id"]),
    }
    write_json(package / "quality.json", quality)
    if not quality["media_pass"]:
        failed = [name for name, ok in quality["automated_checks"].items() if not ok]
        raise RuntimeError(f"Media gate failed: {', '.join(failed)}")


def local_speaker(args, profile):
    for exe in ("ffmpeg", "ffprobe", "whisper-cli"):
        if not shutil.which(exe):
            raise RuntimeError(f"Install {exe} before rendering")
    if not args.whisper_model.is_file():
        raise RuntimeError(f"Local Whisper model missing: {args.whisper_model}")
    speed = profile["speed"] if args.speed is None else args.speed
    pronunciations = {**profile["pronunciations"], **load_pronunciations(args.pronunciations)}
    return KokoroVoice(args.model, args.voices, voice_id=args.voice_id or profile["voice_id"],
                       speed=speed, pronunciations=pronunciations)


def render(episode, args, speaker, beat_gap_seconds):
    destination = args.output / episode["id"]
    args.output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".reel-", dir=args.output) as temp:
        directory = Path(temp)
        package = directory / "package"
        package.mkdir()
        audio, timeline = make_audio(episode, speaker, directory, beat_gap_seconds)
        soundtrack, recognition_audio = prepare_soundtrack(audio, directory)
        print("Aligning captions locally", flush=True)
        spans, stats = align(timeline, transcribe(recognition_audio, directory, args.whisper_model), FPS)
        for start, end, cue in spans:
            if len(cue) * FPS / (end - start) > 24:
                raise ValueError(f"Caption exceeds 24 characters per second at {stamp(start)}: {cue}")
        video = package / f"{episode['id']}.mp4"
        encode(episode, timeline, spans, soundtrack, video)
        write_package(package, video, episode, spans, stats, speaker, beat_gap_seconds)
        if not destination.exists():
            os.replace(package, destination)
        else:
            for file in sorted(package.iterdir(), key=lambda file: file == video):
                os.replace(file, destination / file.name)
    print(f"Verified package: {destination / video.name}", flush=True)


def run_batch(paths, args):
    loaded = []
    failed = 0
    for path in paths:
        try:
            loaded.append((path, load_episode(path)))
        except (ValueError, OSError) as exc:
            print(f"{path}: {exc}", file=sys.stderr)
            failed += 1

    occurrences = Counter(episode["id"] for _, episode in loaded)
    speaker = None
    profile = None
    for path, episode in sorted(loaded, key=lambda item: (item[1]["number"], item[1]["id"])):
        try:
            if occurrences[episode["id"]] > 1:
                raise ValueError(f"Duplicate episode ID in batch: {episode['id']}")
            preflight(episode)
            if args.validate:
                print(f"Valid episode and layout: {episode['id']}")
            else:
                if speaker is None:
                    profile = load_production_voice()
                    speaker = local_speaker(args, profile)
                print(f"Producing {episode['number']:03d} · {episode['topic']}", flush=True)
                render(episode, args, speaker, profile["beat_gap_seconds"])
        except (ValueError, OSError, RuntimeError, subprocess.CalledProcessError) as exc:
            print(f"{path}: {exc}", file=sys.stderr)
            failed += 1
    if len(paths) > 1:
        verb = "validated" if args.validate else "rendered"
        print(f"Batch: {len(paths) - failed}/{len(paths)} {verb}, {failed} failed", flush=True)
    return int(failed > 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("spec", type=Path, nargs="*", help="one or more episode specs")
    parser.add_argument("--all", action="store_true", help="produce every spec in the episode directory")
    parser.add_argument("--validate", action="store_true", help="check data and layout without audio")
    parser.add_argument("--output", type=Path, default=Path("drafts"))
    parser.add_argument("--model", type=Path, default=CACHE / "kokoro-v1.0.onnx")
    parser.add_argument("--voices", type=Path, default=CACHE / "voices-v1.0.bin")
    parser.add_argument("--whisper-model", type=Path, default=CACHE / "ggml-base.en.bin")
    parser.add_argument("--voice-id", help="override the local production narrator")
    parser.add_argument("--speed", type=float, help="override the local production speaking rate")
    parser.add_argument("--pronunciations", type=Path)
    args = parser.parse_args()
    if args.all and args.spec:
        parser.error("use explicit specs or --all")
    paths = args.spec
    if args.all:
        paths = sorted(path for path in EPISODES.glob("*.json")
                       if not path.name.endswith(".schema.json"))
    if not paths:
        parser.error("no episode specs selected")
    return run_batch(paths, args)


if __name__ == "__main__":
    raise SystemExit(main())
