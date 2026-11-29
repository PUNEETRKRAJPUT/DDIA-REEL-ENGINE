"""Production design tokens and bundled portrait typography."""

from functools import lru_cache
import json
from pathlib import Path

from PIL import ImageFont

from canvas import pt

ROOT = Path(__file__).resolve().parent
DESIGN = json.loads((ROOT / "design-system.json").read_text(encoding="utf-8"))
PALETTE = DESIGN["palette"]
COMPOSITION = DESIGN["composition"]
MOTION = DESIGN["motion"]


@lru_cache(maxsize=96)
def typeface(role, size):
    filename, weight = DESIGN["typography"][role]
    face = ImageFont.truetype(str(ROOT / "assets" / "fonts" / filename), pt(size))
    face.set_variation_by_name(weight)
    return face
