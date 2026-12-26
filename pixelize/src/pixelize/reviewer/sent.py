from dataclasses import dataclass
from math import ceil

from PIL import Image

from pixelize.app.api import Refused

# Claude reads a picture in squares of this many pixels, and shrinks one past these limits, which
# would blur its pixels and move the places it names.
SQUARE = 28
MOST_SQUARES = 4784
LONGEST_SIDE = 2576
# Small art is read poorly, and more than this costs more without showing more.
GOOD_SIDE = 1400
LARGEST_ZOOM = 16
PAPER = (110, 110, 118)


@dataclass(frozen=True)
class Sent:
    image: Image.Image
    zoom: int


def fits(width: int, height: int) -> bool:
    return max(width, height) <= LONGEST_SIDE and ceil(width / SQUARE) * ceil(height / SQUARE) <= MOST_SQUARES


def enlarged(art: Image.Image) -> Sent:
    if not fits(*art.size):
        raise Refused(f"{art.width} x {art.height} is too big to review at once. Select a part of it first, at most "
                      "about 1800 pixels a side.")

    drawn = art.convert("RGBA")
    if drawn.getchannel("A").getbbox() is None:
        raise Refused("There is nothing drawn here to review.")

    zoom = max(1, min(LARGEST_ZOOM, GOOD_SIDE // max(art.size)))
    big = drawn.resize((art.width * zoom, art.height * zoom), Image.NEAREST)
    canvas = Image.new("RGB", big.size, PAPER)
    canvas.paste(big, (0, 0), big)

    return Sent(canvas, zoom)
