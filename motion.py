"""Reusable visual components for portrait lessons."""

import math
from functools import lru_cache

from PIL import Image

from canvas import Canvas, H, W, font, pt

BG = "#0C1422"
PANEL = "#121F32"
CARD = "#18283D"
LINE = "#2C3F58"
INK = "#F3F7FC"
MUTED = "#ACBED3"
MINT = "#70F0CE"
TONES = {
    "neutral": MUTED, "info": "#91BDFF", "good": MINT,
    "warn": "#FFD285", "error": "#FF9DA5",
}
STAGE = (48, 370, 560, 476)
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


def paths(start, end):
    def edge(name, toward):
        x, y, width, height = SLOTS[name]
        if (name, toward) in (("left", "right"), ("right", "left")):
            return (x + width if name == "left" else x, y + height / 2)
        if name == "top":
            offset = {"left": .27, "right": .73}.get(toward, .5)
            return x + width * offset, y + height
        return x + width / 2, y
    return edge(start, end), edge(end, start)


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

    def fit(self, text, x, y, width, size, minimum, *, lines=1, color=INK, bold=True):
        words = text.split("\n")
        for candidate in range(size, minimum - 1, -1):
            face = font(candidate, bold)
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
                    self.d.text((pt(x), pt(y + index * candidate * 1.10)), row,
                                font=face, fill=color, anchor="lt")
                return
        raise ValueError(f"Text does not fit ({width} wide, {lines} lines): {text!r}")

    def node(self, item, box):
        x, y, width, height = box
        color = TONES[item["tone"]]
        self.rect(x, y, width, height, CARD, LINE, 18)
        self.circle(x + 21, y + 24, 4, color)
        self.fit(item["label"].upper(), x + 33, y + 16, width - 49, 17, 14, color=color)
        self.fit(item["value"], x + 16, y + 43, width - 32, 40, 29)
        self.fit(item["detail"], x + 16, y + 93, width - 32, 20, 16,
                 color=MUTED, bold=False)

    def list_card(self, item, x, y, width, height):
        color = TONES[item["tone"]]
        self.rect(x, y, width, height, CARD, LINE, 19)
        self.rect(x + 13, y + 16, 4, height - 32, color, r=2)
        self.fit(item["label"].upper(), x + 31, y + 15, width - 54, 17, 14, color=color)
        self.fit(item["value"], x + 31, y + 43, width - 54, 43, 27)
        self.fit(item["detail"], x + 31, y + 94, width - 54, 22, 17, color=MUTED, bold=False)


def masthead(canvas, episode):
    canvas.rect(49, 134, 31, 4, MINT, r=2)
    canvas.fit("BEYOND / CRUD", 92, 123, 245, 22, 20)
    canvas.fit(f"{episode['number']:02d} / {episode['topic'].upper()}", 49, 154, 548, 18, 14,
               color=MUTED)


def scene_base(episode, scene):
    canvas = ReelCanvas()
    masthead(canvas, episode)
    canvas.fit(scene["label"].upper(), 49, 205, 540, 20, 16, color=MINT)
    canvas.fit(scene["title"], 47, 242, 565, 62, 46, lines=2)
    canvas.rect(*STAGE, PANEL, LINE, 25)
    canvas.rect(49, 883, 4, 40, MINT, r=2)
    canvas.fit(scene["takeaway"], 67, 882, 530, 24, 20, lines=2, color=MUTED)
    return canvas.im


def routes(canvas, visual, nodes):
    pairs = dict.fromkeys(tuple(sorted((event["from"], event["to"])))
                          for event in visual.get("events", []))
    for start, end in pairs:
        a, b = paths(start, end)
        canvas.line([a, b], LINE, 2)
    for slot, node in nodes.items():
        canvas.node(node, SLOTS[slot])


def packet(canvas, event, progress):
    start, target = paths(event["from"], event["to"])
    color = TONES[event["tone"]]
    if event.get("drop"):
        target = point_between(start, target, .58)
    end = point_between(start, target, ease(progress))
    canvas.line([start, end], color, 3)
    if event.get("drop") and progress >= 1:
        x, y = end
        canvas.circle(x, y, 15, PANEL)
        canvas.line([(x - 7, y - 7), (x + 7, y + 7)], color, 4)
        canvas.line([(x - 7, y + 7), (x + 7, y - 7)], color, 4)
    else:
        if progress >= 1:
            x, y = target
            length = math.dist(start, target)
            ux, uy = (x - start[0]) / length, (y - start[1]) / length
            canvas.line([(x - ux * 12 - uy * 7, y - uy * 12 + ux * 7), target,
                         (x - ux * 12 + uy * 7, y - uy * 12 - ux * 7)], color, 3)
        else:
            canvas.circle(*end, 10, color)
            canvas.circle(*end, 4, INK)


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


class ScenePainter:
    def __init__(self, episode, scene, beat_index):
        self.scene = scene
        self.base = scene_base(episode, scene)
        self.visual = scene["beats"][beat_index]["visual"]
        self.beat_index = beat_index

    @lru_cache(maxsize=10)
    def background(self, ended):
        canvas = ReelCanvas(self.base.copy())
        if self.visual["type"] == "flow":
            nodes = self.visual["nodes"].copy()
            for event in self.visual.get("events", [])[:ended]:
                nodes.update(event.get("updates", {}))
            routes(canvas, self.visual, nodes)
        return canvas.im

    def frame(self, phase, seconds, progress, cue):
        visual = self.visual
        if visual["type"] == "flow":
            events = visual.get("events", [])
            ended = sum(event["end"] <= phase for event in events)
            canvas = ReelCanvas(self.background(ended).copy())
            _, event, amount = flow_state(visual, phase)
            if event:
                packet(canvas, event, amount)
            label = event["label"] if event else visual["signal"]
            color = TONES[event["tone"]] if event else MUTED
            canvas.rect(72, 786, 510, 42, BG, r=11)
            canvas.fit(label, 85, 797, 477, 21, 16, color=color)
        else:
            canvas = ReelCanvas(self.base.copy())
            if visual["type"] == "cards":
                items = visual["cards"]
                for index, item in enumerate(items):
                    y = (438 if len(items) == 2 else 401) + index * (174 if len(items) == 2 else 141)
                    offset = 15 * (1 - ease((seconds - index * .07) / .26))
                    canvas.list_card(item, 73, y + offset, 510, 131)
            else:
                draw_quiz(canvas, visual, phase)

        if self.beat_index == 0 and seconds < .22:
            # A short section-marker sweep marks a cut without overlapping text.
            canvas.rect(49, 350, max(1, 560 * ease(seconds / .22)), 3, TONES["info"], r=1)
        canvas.rect(49, 1091, 560, 4, LINE, r=2)
        canvas.rect(49, 1091, max(1, 560 * progress), 4, MINT, r=2)
        canvas.rect(49, 956, 560, 112, "#070D17", LINE, 18)
        canvas.fit(cue, 70, 977, 518, 33, 29, lines=2)
        return canvas.im


def thumbnail(episode):
    canvas = ReelCanvas()
    masthead(canvas, episode)
    canvas.rect(48, 368, 560, 477, PANEL, LINE, 28)
    canvas.fit(episode["topic"].upper(), 78, 441, 498, 24, 18, color=MINT)
    canvas.fit(episode["cover"], 76, 507, 503, 72, 45, lines=2)
    canvas.rect(79, 733, 110, 6, MINT, r=3)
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
                for cue in beat["cues"]:
                    painter.frame(phase, 1, .5, cue)
