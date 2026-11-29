"""Reusable visual components for portrait lessons."""

import math
from bisect import bisect_right
from functools import lru_cache

from PIL import Image, ImageColor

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


class Route:
    def __init__(self, points):
        # Rounded corners keep the arrowhead clear as it turns into a node.
        self.points = [points[0]]
        for before, corner, after in zip(points, points[1:], points[2:]):
            entry = point_between(corner, before, 18 / math.dist(corner, before))
            exit = point_between(corner, after, 18 / math.dist(corner, after))
            for step in range(7):
                t = step / 6
                self.points.append(point_between(point_between(entry, corner, t),
                                                 point_between(corner, exit, t), t))
        self.points.append(points[-1])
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
        bend_y = 564 if outgoing else 596
        points = [(top_x + outward, 525), (top_x + outward, bend_y),
                  (lower_x + outward, bend_y), (lower_x + outward, 635)]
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
    for x in range(68, 594, 18):
        for y in range(398, 775, 18):
            canvas.circle(x, y, 1, "#22324A")
    directions = dict.fromkeys((event["from"], event["to"]) for event in visual.get("events", []))
    for start, end in directions:
        track = route(start, end)
        canvas.line(track.points, LINE, 2)
    for slot, node in nodes.items():
        canvas.node(node, SLOTS[slot])
    for start, end in directions:
        track = route(start, end)
        for port in (track.points[0], track.points[-1]):
            canvas.circle(*port, 5, LINE)
            canvas.circle(*port, 2, MUTED)


def packet(canvas, event, progress, phase):
    track = route(event["from"], event["to"])
    dropped = event.get("drop", False)
    lost = dropped and progress >= 1
    color = TONES["info" if dropped and not lost else event["tone"]]
    distance = (.53 if dropped else 1) * ease(progress)
    x, y = track.position(distance)[0]
    route_ahead = track.segment(0, .53 if lost else 1)
    canvas.line(route_ahead, tint(color, PANEL, .36), 3)
    if lost:
        # A dashed connection beyond the break shows where the reply should have gone.
        for offset in (0.63, .73, .83, .93):
            canvas.line(track.segment(offset, offset + .045), tint(color, PANEL, .56), 2)
    canvas.line(track.segment(0, distance), tint(color, PANEL, .65), 4)
    canvas.circle(*track.points[0], 6, color)
    if progress >= 1:
        pulse = 1 - ease((phase - event["end"]) / .09)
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


def flow_status(canvas, visual, event, amount):
    color = TONES[event["tone"]] if event else MUTED
    if event is None:
        status = "READY" if visual.get("events") else "STATE"
        label = visual["signal"]
    else:
        if amount < 1:
            status = "IN TRANSIT"
            label = event.get("pending", "Sending message" if event.get("drop") else event["label"])
            if event.get("drop"):
                color = TONES["info"]
        else:
            status = "DROPPED" if event.get("drop") else "DELIVERED"
            label = event["label"]
    canvas.rect(72, 781, 510, 50, BG, r=10)
    canvas.rect(82, 791, 106, 29, tint(color, BG, .13), r=7)
    canvas.fit(status, 91, 798, 89, 16, 14, color=color)
    canvas.fit(label, 199, 793, 367, 22, 16, lines=2, color=INK)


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
                packet(canvas, event, amount, phase)
            flow_status(canvas, visual, event, amount)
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
