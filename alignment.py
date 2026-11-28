"""Align authored caption breaks using local Whisper token offsets."""

import json
import re
import subprocess
from difflib import SequenceMatcher

WORD = re.compile(r"[^\W_]+(?:['’][^\W_]+)*", re.UNICODE)


def normalized(word):
    return word.casefold().replace("’", "'")


def transcript_words(result):
    observed = []
    for segment in result["transcription"]:
        parts = []
        times = []
        for token in segment["tokens"]:
            text = token["text"]
            if text.startswith("[_") or token["offsets"]["from"] < 0:
                continue
            parts.append(text)
            times.extend([token["offsets"]["from"] / 1000] * len(text))
        text = "".join(parts)
        observed.extend((normalized(match[0]), times[match.start()])
                        for match in WORD.finditer(text))
    return observed


def align(beats, observed, fps):
    """Keep script text and snap its boundaries to the video frame clock."""
    expected, groups = [], []
    for beat in beats:
        cuts = []
        for cue in beat["cues"]:
            cuts.append(len(expected))
            expected.extend(normalized(match[0]) for match in WORD.finditer(cue))
        groups.append((cuts, len(expected)))
    matcher = SequenceMatcher(None, expected, [word for word, _ in observed], autojunk=False)
    anchors = {i + offset: observed[j + offset][1]
               for i, j, size in matcher.get_matching_blocks() for offset in range(size)}
    if len(anchors) < len(expected) * .85:
        raise ValueError(f"Whisper matched only {len(anchors)}/{len(expected)} script words")

    spans = []
    shifted = 0
    for beat_index, (beat, (cuts, stop)) in enumerate(zip(beats, groups), 1):
        start, end = beat["start"], beat["end"]
        starts = [start]
        for cut in cuts[1:]:
            # If the first word differs, a nearby following match is usable.
            following = next((i for i in range(cut, min(cut + 3, stop)) if i in anchors), None)
            if following is None:
                raise ValueError(f"Beat {beat_index}: caption break has no nearby speech anchor")
            time = anchors[following]
            if following != cut:
                before = next((i for i in range(cut - 1, max(cut - 4, cuts[0] - 1), -1)
                               if i in anchors), None)
                if before is None:
                    raise ValueError(f"Beat {beat_index}: cannot interpolate caption break")
                proportion = (cut - before) / (following - before)
                time = anchors[before] + proportion * (time - anchors[before])
                shifted += 1
            boundary = round(time * fps)
            if not starts[-1] < boundary < end:
                raise ValueError(f"Beat {beat_index}: caption break is outside the narration clip")
            starts.append(boundary)
        spans.extend(zip(starts, starts[1:] + [end], beat["cues"]))
    return spans, {
        "method": "whisper.cpp token offsets matched to the authored script",
        "matched_words": len(anchors),
        "script_words": len(expected),
        "internal_boundaries": len(spans) - len(beats),
        "interpolated_boundaries": shifted,
        "clip_boundaries": len(beats),
    }


def transcribe(audio, directory, model):
    target = directory / "speech"
    args = ["whisper-cli", "-m", str(model), "-f", str(audio), "-ojf",
            "-of", str(target), "-np", "-nf"]
    result = subprocess.run(args, capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or "whisper-cli failed")
    return transcript_words(json.loads(target.with_suffix(".json").read_text(encoding="utf-8")))
