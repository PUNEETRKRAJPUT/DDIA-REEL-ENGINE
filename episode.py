"""Load data-only episodes and verify rules that depend on related fields."""

import json
import re
from hashlib import sha256
from pathlib import Path

from jsonschema import Draft202012Validator

SCHEMA = Path(__file__).with_name("episodes") / "episode.schema.json"
EPISODES = SCHEMA.parent


class EpisodeError(ValueError):
    """A spec cannot be rendered."""


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise EpisodeError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def nonfinite(value):
    raise EpisodeError(f"Invalid JSON number: {value}")


def spec_digest(data):
    canonical = json.dumps(data, sort_keys=True, ensure_ascii=False, allow_nan=False)
    return sha256(canonical.encode("utf-8")).hexdigest()


def load_episode(path):
    try:
        with Path(path).open(encoding="utf-8") as source:
            data = json.load(source, object_pairs_hook=unique_object, parse_constant=nonfinite)
    except json.JSONDecodeError as exc:
        raise EpisodeError(str(exc)) from exc
    return validate_episode(data)


def validate_episode(data):
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    error = next(Draft202012Validator(schema).iter_errors(data), None)
    if error:
        # Prefer the matching component's properties to a generic oneOf error.
        if error.context and isinstance(error.instance, dict):
            for suberror in error.context:
                branch = suberror.schema_path[0]
                if not any(
                    item.schema_path[0] == branch and list(item.path) == ["type"]
                    and item.validator == "const" for item in error.context
                ):
                    error = suberror
                    break
        raise EpisodeError(f"{error.json_path}: {error.message}")
    if not re.fullmatch(r"[a-z][a-z0-9-]{0,47}", data["id"]):
        raise EpisodeError("$.id: expected a lowercase slug")
    validate_references(data)
    return data


def validate_references(data):
    for claim_id, claim in data["claims"].items():
        unknown = set(claim["sources"]) - data["sources"].keys()
        if unknown:
            raise EpisodeError(f"Claim {claim_id}: unknown sources {sorted(unknown)}")

    quiz_pairs = 0
    for index, scene in enumerate(data["scenes"], 1):
        unknown = set(scene["claims"]) - data["claims"].keys()
        if unknown:
            raise EpisodeError(f"Scene {index}: unknown claims {sorted(unknown)}")
        pending = None
        for beat_index, beat in enumerate(scene["beats"], 1):
            where = f"Scene {index}, beat {beat_index}"
            if any(not cue.strip() or cue != cue.strip() for cue in beat["cues"]):
                raise EpisodeError(f"{where}: cues must be nonblank and trimmed")
            if any(not any(term.casefold() in cue.casefold() for cue in beat["cues"])
                   for term in beat.get("emphasis", [])):
                raise EpisodeError(f"{where}: caption emphasis must appear in a cue")
            visual = beat["visual"]
            if visual["type"] == "flow":
                validate_flow(visual, where, len(beat["cues"]))
            if visual["type"] == "code" and (
                    len(visual["highlights"]) != len(beat["cues"])
                    or any(line >= len(visual["lines"]) for group in visual["highlights"] for line in group)):
                raise EpisodeError(f"{where}: code highlights must map cues to available lines")
            if visual["type"] == "quiz":
                question = (visual["prompt"], visual["choices"])
                if "answer" in visual:
                    if pending != question or visual["answer"] >= len(visual["choices"]):
                        raise EpisodeError(f"{where}: reveal must answer the preceding quiz")
                    pending = None
                    quiz_pairs += 1
                else:
                    if pending or beat.get("hold", 0) < 1:
                        raise EpisodeError(f"{where}: give the viewer at least one second to predict")
                    pending = question
            elif pending:
                raise EpisodeError(f"{where}: expected quiz reveal")
        if pending:
            raise EpisodeError(f"Scene {index}: unanswered quiz")
    if not quiz_pairs:
        raise EpisodeError("An episode needs a prediction question and reveal")


def validate_flow(visual, where, cue_count):
    slots = set(visual["nodes"])
    if slots not in ({"top", "bottom"}, {"left", "right"}, {"top", "left", "right"}):
        raise EpisodeError(f"{where}: unsupported node arrangement")
    events = visual.get("events", [])
    if any("cue" in event for event in events) and not all("cue" in event for event in events):
        raise EpisodeError(f"{where}: use cue anchors on every event or none")
    last_end = (0, 0)
    for event in events:
        updates = event.get("updates", {})
        if (event["from"] not in slots or event["to"] not in slots
                or event["from"] == event["to"] or not set(updates) <= slots):
            raise EpisodeError(f"{where}: invalid event nodes")
        if event.get("status") == "waiting" and (event.get("drop") or set(updates) - {event["from"]}):
            raise EpisodeError(f"{where}: waiting can only update the requesting node")
        if event.get("status") == "released" and (event.get("drop") or not updates):
            raise EpisodeError(f"{where}: lock release must show a resulting state")
        cue = event.get("cue", 0)
        if cue >= cue_count:
            raise EpisodeError(f"{where}: event cue does not exist")
        if not last_end <= (cue, event["start"]) < (cue, event["end"]):
            raise EpisodeError(f"{where}: events must be chronological, without overlap")
        last_end = (cue, event["end"])
