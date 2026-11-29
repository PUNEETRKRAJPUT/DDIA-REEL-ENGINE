"""Reusable visual components for portrait lessons."""

import math
import re
from bisect import bisect_right
from functools import lru_cache

from PIL import Image, ImageColor

from canvas import Canvas, H, W, pt
from design import COMPOSITION, MOTION, PALETTE, typeface

BG = PALETTE["background"]
PANEL = PALETTE["panel"]
CARD = PALETTE["card"]
LINE = PALETTE["line"]
INK = PALETTE["text"]
MUTED = PALETTE["secondary"]
MINT = PALETTE["success"]
TONES = {
    "neutral": MUTED, "info": PALETTE["information"], "good": MINT,
    "warn": PALETTE["pending"], "error": PALETTE["failure"],
}
STAGE = tuple(COMPOSITION["stage"])
CAPTION = tuple(COMPOSITION["caption"])
STAGE_BOX = (pt(STAGE[0]), pt(STAGE[1]), pt(STAGE[0] + STAGE[2]) + 1, pt(STAGE[1] + STAGE[3]) + 1)
SLOTS = {
    "top": (106, 393, 444, 132),
    "bottom": (106, 635, 444, 130),
    "left": (66, 635, 218, 130),
    "right": (370, 635, 218, 130),
}


def ease(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def point_between(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


class Route:
    def __init__(self, points):
        self.points = points
        self.lengths = [0]
        for a, b in zip(self.points, self.points[1:]):
            self.lengths.append(self.lengths[-1] + math.dist(a, b))

    def position(self, fraction):
        distance = min(1, max(0, fraction)) * self.lengths[-1]
        index = min(len(self.points) - 2, bisect_right(self.lengths, distance) - 1)
        offset = (distance - self.lengths[index]) / (self.lengths[index + 1] - self.lengths[index])
        return point_between(self.points[index], self.points[index + 1], offset), index

    def segment(self, start, end):
        a, first = self.position(start)
        b, last = self.position(end)
        return [a, *self.points[first + 1:last + 1], b]


@lru_cache(maxsize=12)
def route(start, end):
    if {start, end} == {"left", "right"}:
        y = 685 if start == "left" else 717
        a, b = (284, y), (370, y)
        return Route([a, b] if start == "left" else [b, a])

    lower = end if start == "top" else start
    outgoing = start == "top"
    if lower == "bottom":
        x = 256 if outgoing else 400
        points = [(x, 525), (x, 635)]
    else:
        top_x, lower_x = (245, 175) if lower == "left" else (411, 479)
        outward = 15 if (outgoing == (lower == "right")) else -15
        x1, x2 = top_x + outward, lower_x + outward
        # Cubic curve with vertical tangents at its ports. Opposite directions
        # have separate lanes, so both arrowheads and stopped packets stay legible.
        points = []
        for step in range(25):
            t = step / 24
            u = 1 - t
            points.append((x1 + (x2 - x1) * ease(t),
                           525 * u**3 + 3 * 574 * u**2 * t + 3 * 585 * u * t**2 + 635 * t**3))
    return Route(points if outgoing else points[::-1])


def tint(foreground, background, amount):
    return tuple(round(value) for value in point_between(ImageColor.getrgb(background),
                                                          ImageColor.getrgb(foreground), amount))


def flow_state(visual, position):
    """Resolve completed events before painting a packet or its resulting state."""
    nodes = visual["nodes"].copy()
    last = None
    for event in visual.get("events", []):
        if position < event["start"]:
            break
        if position < event["end"]:
            return nodes, event, (position - event["start"]) / (event["end"] - event["start"])
        nodes.update(event.get("updates", {}))
        last = event
    return nodes, last, 1


class ReelCanvas(Canvas):
    def __init__(self, im=None):
        super().__init__(im if im is not None else Image.new("RGB", (W, H), BG))

    def fit(self, text, x, y, width, size, minimum, *, lines=1, color=INK, bold=True,
            role=None, emphasis=()):
        words = text.split("\n")
        for candidate in range(size, minimum - 1, -1):
            face = typeface(role or ("heading" if bold else "body"), candidate)
            rows = []
            for paragraph in words:
                row = ""
                for word in paragraph.split():
                    trial = f"{row} {word}".strip()
                    if row and self.d.textlength(trial, font=face) > pt(width):
                        rows.append(row)
                        row = word
                    else:
                        row = trial
                rows.append(row)
            if len(rows) <= lines and all(self.d.textlength(row, font=face) <= pt(width) for row in rows):
                for index, row in enumerate(rows):
                    position = (pt(x), pt(y + index * candidate * 1.12))
                    self.d.text(position, row, font=face, fill=color, anchor="lt")
                    for term in emphasis:
                        for hit in re.finditer(re.escape(term), row, re.IGNORECASE):
                            offset = self.d.textlength(row[:hit.start()], font=face)
                            self.d.text((position[0] + offset, position[1]), hit[0], font=face,
                                        fill=PALETTE["accent"], anchor="lt")
                return
        raise ValueError(f"Text does not fit ({width} wide, {lines} lines): {text!r}")

    def node(self, item, box, active=None, lift=0):
        x, y, width, height = box
        color = TONES[item["tone"]]
        label = tint(color, CARD, .68) if active is False else color
        value = MUTED if active is False else INK
        self.rect(x, y, width, height, CARD, label if active else LINE, 18)
        self.circle(x + 21, y + 24, 4, label)
        self.fit(item["label"].upper(), x + 33, y + 16, width - 49, 17, 14, color=label)
        self.fit(item["value"], x + 16, y + 43 + lift, width - 32, 40, 26, color=value)
        self.fit(item["detail"], x + 16, y + 90, width - 32, 18, 16,
                 lines=2, color=MUTED, bold=False)

    def list_card(self, item, x, y, width, height):
        color = TONES[item["tone"]]
        self.rect(x, y, width, height, CARD, LINE, 19)
        self.rect(x + 13, y + 16, 4, height - 32, color, r=2)
        self.fit(item["label"].upper(), x + 31, y + 15, width - 54, 17, 14, color=color)
        self.fit(item["value"], x + 31, y + 43, width - 54, 43, 27)
        self.fit(item["detail"], x + 31, y + 94, width - 54, 22, 17, color=MUTED, bold=False)


def masthead(canvas, episode, top=123):
    canvas.rect(49, top + 11, 31, 4, MINT, r=2)
    canvas.fit("BEYOND / CRUD", 92, top, 245, 22, 20)
    canvas.fit(f"{episode['number']:02d} / {episode['topic'].upper()}", 49, top + 31, 548, 18, 14,
               color=MUTED)


def scene_base(episode, scene, show_takeaway=True):
    canvas = ReelCanvas()
    masthead(canvas, episode)
    canvas.fit(scene["label"].upper(), 49, 205, 540, 20, 16, color=MINT)
    canvas.fit(scene["title"], 47, 242, 565, 62, 46, lines=2)
    canvas.rect(*STAGE, PANEL, LINE, 25)
    if show_takeaway:
        canvas.rect(49, 883, 4, 40, MINT, r=2)
        canvas.fit(scene["takeaway"], 67, 882, 530, 24, 20, lines=2, color=MUTED)
    return canvas.im


def routes(canvas, visual, nodes, active=(), shown=None):
    for x in range(68, 594, 18):
        for y in range(398, 775, 18):
            canvas.circle(x, y, 1, PALETTE["grid"])
    shown = frozenset(nodes) if shown is None else shown
    directions = dict.fromkeys((event["from"], event["to"]) for event in visual.get("events", [])
                               if event["from"] in shown and event["to"] in shown)
    for start, end in directions:
        track = route(start, end)
        canvas.line(track.points, LINE, 2)
        tip, _ = track.position(.88)
        behind, _ = track.position(.81)
        dx, dy = tip[0] - behind[0], tip[1] - behind[1]
        length = math.hypot(dx, dy)
        dx, dy = dx / length, dy / length
        left = (tip[0] - dx * 8 - dy * 4, tip[1] - dy * 8 + dx * 4)
        right = (tip[0] - dx * 8 + dy * 4, tip[1] - dy * 8 - dx * 4)
        canvas.line((left, tip, right), PALETTE["track_arrow"], 2)
    for slot, node in nodes.items():
        if slot in shown:
            canvas.node(node, SLOTS[slot], slot in active if active else None)
    for start, end in directions:
        track = route(start, end)
        for port in (track.points[0], track.points[-1]):
            canvas.circle(*port, 5, LINE)
            canvas.circle(*port, 2, MUTED)


WAITING_DISTANCE = .77


def packet(canvas, event, progress, phase, *, resumed=False):
    track = route(event["from"], event["to"])
    dropped = event.get("drop", False)
    lost = dropped and progress >= 1
    waiting = event.get("status") == "waiting"
    color = TONES["info" if dropped and not lost else event["tone"]]
    stop = .53 if dropped else WAITING_DISTANCE if waiting else 1
    start = WAITING_DISTANCE if resumed else 0
    distance = start + (stop - start) * ease(progress)
    x, y = track.position(distance)[0]
    route_ahead = track.segment(0, stop if lost or waiting else 1)
    canvas.line(route_ahead, tint(color, PANEL, .36), 3)
    if lost:
        # A dashed connection beyond the break shows where the reply should have gone.
        for offset in (0.63, .73, .83, .93):
            canvas.line(track.segment(offset, offset + .045), tint(color, PANEL, .56), 2)
    canvas.line(track.segment(0, distance), tint(color, PANEL, .65), 4)
    canvas.circle(*track.points[0], 6, color)
    if waiting and progress >= 1:
        canvas.circle(x, y, 12, tint(color, PANEL, .5))
        canvas.circle(x, y, 9, PANEL)
        for offset in (-3, 3):
            canvas.line([(x + offset, y - 4), (x + offset, y + 4)], color, 2)
        return
    if progress >= 1:
        pulse = 1 - ease((phase - event["end"]) / MOTION["state_pulse_phase"])
        if pulse > 0:
            # Keep the pulse within the card's 16-unit text inset.
            canvas.circle(x, y, 9 + (1 - pulse) * 6, tint(color, PANEL, .42 * pulse))
    if lost:
        canvas.circle(x, y, 13, PANEL)
        canvas.line([(x - 6, y - 6), (x + 6, y + 6)], color, 4)
        canvas.line([(x - 6, y + 6), (x + 6, y - 6)], color, 4)
        return

    # The moving head follows the local tangent and stays readable at phone size.
    head_length = min(20, distance * track.lengths[-1])
    back_distance = max(0, distance - head_length / track.lengths[-1])
    bx, by = track.position(back_distance)[0]
    length = math.hypot(x - bx, y - by)
    if length < 1:
        return
    dx, dy = (x - bx) / length, (y - by) / length
    width = head_length * .47
    notch = head_length * .76
    head = [(x, y), (x - dx * head_length - dy * width, y - dy * head_length + dx * width),
            (x - dx * notch, y - dy * notch),
            (x - dx * head_length + dy * width, y - dy * head_length - dx * width)]
    canvas.d.polygon([(pt(px), pt(py)) for px, py in head], fill=color)


def flow_status(canvas, visual, event, amount, resumed=False):
    color = TONES[event["tone"]] if event else MUTED
    if event is None:
        status = "READY" if visual.get("events") else "STATE"
        label = visual["signal"]
    else:
        if amount < 1:
            status = "RELEASING" if event.get("status") == "released" else (
                "EXECUTING" if resumed else "IN TRANSIT")
            label = event.get("pending", "Sending message" if event.get("drop") else event["label"])
            if event.get("drop"):
                color = TONES["info"]
        else:
            status = "DROPPED" if event.get("drop") else event.get("status", "delivered").upper()
            label = event["label"]
    canvas.rect(72, 781, 510, 50, BG, r=10)
    canvas.rect(82, 791, 116, 29, tint(color, BG, .13), r=7)
    canvas.fit(status, 91, 798, 98, 16, 13, color=color)
    canvas.fit(label, 210, 793, 356, 22, 16, lines=2, color=INK)


def flow_timeline(canvas, events, phase):
    if len(events) < 2:
        return
    x, width = 82, 490
    canvas.rect(x, 774, width, 2, LINE, r=1)
    for event in events:
        color = TONES[event["tone"]] if phase >= event["end"] else LINE
        canvas.circle(x + width * event["end"], 775, 3, color)


def cue_synced_visual(visual, windows):
    events = visual.get("events", [])
    if not events or "cue" not in events[0]:
        return visual
    mapped = []
    for event in events:
        start, end = windows[event["cue"]]
        if start >= end:
            raise ValueError("An anchored event has no narration time")
        mapped.append({**event, "start": start + (end - start) * event["start"],
                       "end": start + (end - start) * event["end"]})
    return {**visual, "events": mapped}


def progressive_slots(visual, phase):
    events = visual.get("events", [])
    if not visual.get("progressive") or not events:
        return frozenset(visual["nodes"])
    shown = {events[0]["from"]}
    for event in events:
        if phase >= max(0, event["start"] - .12):
            shown.update((event["from"], event["to"]))
            if phase >= event["end"]:
                shown.update(event.get("updates", {}))
    return frozenset(shown)


def draw_quiz(canvas, visual, phase):
    canvas.fit(visual["prompt"], 75, 404, 506, 34, 27, lines=2)
    for index, choice in enumerate(visual["choices"]):
        y = 498 + 86 * index
        answered = "answer" in visual
        correct = visual.get("answer") == index
        color = MINT if correct else MUTED if answered else TONES["info"]
        canvas.rect(73, y, 508, 70, CARD, color if correct else LINE, 13)
        canvas.fit(chr(ord("A") + index), 91, y + 24, 30, 26, 23, color=color)
        canvas.fit(choice, 132, y + 22, 428, 27, 22, lines=2, color=INK if not answered or correct else MUTED)
    if "answer" in visual:
        canvas.fit(visual["explanation"], 75, 780, 500, 25, 20, lines=2, color=MINT)
    else:
        canvas.fit("Pick an answer", 76, 780, 440, 22, 20, color=MUTED)
        canvas.rect(76, 813, 501, 4, LINE, r=2)
        canvas.rect(76, 813, max(1, 501 * phase), 4, MINT, r=2)


def draw_cards(canvas, items, seconds):
    for index, item in enumerate(items):
        y = (438 if len(items) == 2 else 401) + index * (174 if len(items) == 2 else 141)
        offset = 15 * (1 - ease((seconds - index * .07) / MOTION["entry_seconds"]))
        canvas.list_card(item, 73, y + offset, 510, 131)


def draw_code(canvas, visual, cue_index):
    canvas.fit(visual["language"].upper(), 80, 412, 485, 19, 16, color=PALETTE["accent"], role="code")
    for index, line in enumerate(visual["lines"]):
        y = 465 + 62 * index
        active = index in visual["highlights"][cue_index]
        color = INK if active else MUTED
        if active:
            canvas.rect(70, y - 7, 515, 53, CARD, LINE, 9)
            canvas.rect(75, y + 2, 3, 32, PALETTE["accent"], r=1)
        canvas.fit(str(index + 1), 88, y + 5, 28, 19, 17, color=MUTED, role="code")
        indent = 12 if line.startswith(" ") else 0
        canvas.fit(line, 124 + indent, y, 448 - indent, 26, 19, color=color, role="code")


def focus_stage(canvas, scale):
    stage = canvas.im.crop(STAGE_BOX)
    width, height = stage.size
    inset = stage.resize((round(width * scale), round(height * scale)), Image.Resampling.BICUBIC)
    canvas.rect(*STAGE, PANEL, LINE, 25)
    canvas.im.paste(inset, (STAGE_BOX[0] + (width - inset.width) // 2,
                            STAGE_BOX[1] + (height - inset.height) // 2))


class ScenePainter:
    def __init__(self, episode, scene, beat_index, cue_windows=None):
        self.scene = scene
        self.beat = scene["beats"][beat_index]
        count = len(self.beat["cues"])
        windows = cue_windows if cue_windows is not None else [(i / count, (i + 1) / count) for i in range(count)]
        self.visual = cue_synced_visual(self.beat["visual"], windows)
        prediction = self.visual["type"] == "quiz" and "answer" not in self.visual
        self.base = scene_base(episode, scene, show_takeaway=not prediction)
        self.beat_index = beat_index

    @lru_cache(maxsize=24)
    def background(self, ended, active, shown):
        canvas = ReelCanvas(self.base.copy())
        if self.visual["type"] == "flow":
            nodes = self.visual["nodes"].copy()
            for event in self.visual.get("events", [])[:ended]:
                nodes.update(event.get("updates", {}))
            routes(canvas, self.visual, nodes, active, shown)
        return canvas.im

    def frame(self, phase, seconds, progress, cue, cue_index=0, previous_stage=None,
              transition_seconds=MOTION["scene_transition_seconds"]):
        visual = self.visual
        if visual["type"] == "flow":
            events = visual.get("events", [])
            ended = sum(event["end"] <= phase for event in events)
            nodes, event, amount = flow_state(visual, phase)
            active = (event["from"], event["to"]) if event else ()
            shown = progressive_slots(visual, phase)
            canvas = ReelCanvas(self.background(ended, active, shown).copy())
            resumed = False
            if event:
                status = event.get("status")
                if status == "waiting" or (status == "released" and amount < 1):
                    prior = events[:ended] if amount < 1 else events[:ended - 1]
                    for pending in reversed(prior):
                        if pending.get("status") != "waiting":
                            break
                        if (pending["from"], pending["to"]) != active:
                            packet(canvas, pending, 1, phase)
                if amount < 1:
                    previous = events[ended - 1] if ended else {}
                    if previous.get("status") == "released":
                        previous = events[ended - 2] if ended >= 2 else {}
                    resumed = (previous.get("status") == "waiting"
                               and previous["from"] == event["from"] and previous["to"] == event["to"]
                               and status not in ("waiting", "released") and not event.get("drop"))
                packet(canvas, event, amount, phase, resumed=resumed)
                age = (phase - event["end"]) / MOTION["state_pulse_phase"]
                if 0 <= age < 1:
                    for slot in event.get("updates", {}):
                        if re.fullmatch(r"\d[\d.,]*", nodes[slot]["value"]):
                            canvas.node(nodes[slot], SLOTS[slot], True, 7 * (1 - ease(age)))
            flow_timeline(canvas, events, phase)
            flow_status(canvas, visual, event, amount, resumed)
        else:
            canvas = ReelCanvas(self.base.copy())
            if visual["type"] == "cards":
                draw_cards(canvas, visual["cards"], seconds)
            elif visual["type"] == "code":
                draw_code(canvas, visual, cue_index)
            else:
                draw_quiz(canvas, visual, phase)

        if self.beat.get("focus") and seconds < MOTION["hook_focus_seconds"]:
            focus_stage(canvas, .95 + .05 * ease(seconds / MOTION["hook_focus_seconds"]))
        if previous_stage is not None and seconds < transition_seconds:
            part = ease(seconds / transition_seconds)
            canvas.im.paste(Image.blend(previous_stage, canvas.im.crop(STAGE_BOX), part), STAGE_BOX[:2])
        if self.beat_index == 0 and seconds < .22:
            # A short section-marker sweep marks a cut without overlapping text.
            canvas.rect(49, 350, max(1, 560 * ease(seconds / .22)), 3, TONES["info"], r=1)
        canvas.rect(49, 1091, 560, 4, LINE, r=2)
        canvas.rect(49, 1091, max(1, 560 * progress), 4, MINT, r=2)
        canvas.rect(*CAPTION, PALETTE["caption"], LINE, 18)
        canvas.fit(cue, CAPTION[0] + 21, CAPTION[1] + 21, CAPTION[2] - 42, 33, 27,
                   lines=2, role="caption", emphasis=self.beat.get("emphasis", ()))
        return canvas.im


def thumbnail(episode):
    canvas = ReelCanvas()
    masthead(canvas, episode, top=208)
    canvas.fit(episode["cover"], 47, 291, 565, 76, 46, lines=2)
    canvas.rect(49, 480, 83, 5, MINT, r=2)

    visuals = [beat["visual"] for scene in episode["scenes"] for beat in scene["beats"]]
    subject = next((part for part in visuals if part["type"] == "flow" and part.get("events")),
                   visuals[0])
    preview = ReelCanvas()
    preview.rect(*STAGE, PANEL, LINE, 25)
    if subject["type"] == "flow":
        routes(preview, subject, subject["nodes"])
        if subject.get("events"):
            first = subject["events"][0]
            phase = first["start"] + .67 * (first["end"] - first["start"])
            packet(preview, first, .67, phase)
        flow_status(preview, subject, None, 0)
    elif subject["type"] == "cards":
        draw_cards(preview, subject["cards"], 1)
    elif subject["type"] == "code":
        draw_code(preview, subject, 0)
    else:
        draw_quiz(preview, subject, .5)
    x, y, width, height = STAGE
    panel = preview.im.crop((pt(x), pt(y), pt(x + width) + 1, pt(y + height) + 1))
    canvas.im.paste(panel, (pt(x), pt(520)))
    return canvas.im


def preflight(episode):
    thumbnail(episode)
    for scene in episode["scenes"]:
        for i, beat in enumerate(scene["beats"]):
            painter = ScenePainter(episode, scene, i)
            checkpoints = [0, 1]
            for event in beat["visual"].get("events", []):
                checkpoints.extend(((event["start"] + event["end"]) / 2, event["end"]))
            for phase in checkpoints:
                for cue_index, cue in enumerate(beat["cues"]):
                    painter.frame(phase, 1, .5, cue, cue_index)
