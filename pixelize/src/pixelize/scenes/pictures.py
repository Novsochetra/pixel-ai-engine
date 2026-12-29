import base64
import binascii
import hashlib
import io
from collections.abc import Callable
from dataclasses import dataclass
from functools import reduce

from PIL import Image, ImageChops

from pixelize.app.api import Refused, read_picture

# Finished pixel art holds a small palette. A picture with more is most likely a painting nobody pixelized yet.
MOST_COLOURS = 256


@dataclass(frozen=True)
class Drawn:
    look: str
    width: int
    height: int
    # None when it has more than pixel art holds.
    colours: int | None

    def row(self) -> dict:
        return {"look": self.look, "width": self.width, "height": self.height, "colours": self.colours}


Keep = Callable[[str, bytes], None]


def as_png(image: Image.Image) -> bytes:
    body = io.BytesIO()
    image.save(body, "PNG")

    return body.getvalue()


# A picture is kept under the name of its own pixels, so the same art is kept once and a kept file never changes.
def keep_drawn(image: Image.Image, keep: Keep) -> Drawn:
    image = image.convert("RGBA")
    look = hashlib.sha256(f"{image.size}".encode() + image.tobytes()).hexdigest()[:32]
    keep(look, as_png(image))
    used = image.getcolors(MOST_COLOURS + 1)

    return Drawn(look, *image.size, sum(1 for _, colour in used if colour[3]) if used else None)


def read_png(text: object) -> Image.Image:
    try:
        body = base64.b64decode(text, validate=True)
    except (TypeError, binascii.Error):
        raise Refused("Send the picture in base64.") from None

    return read_picture(body)


# The picture with one change taken back, or made again, wherever nobody drew over it since.
def with_pixels(now: Image.Image, old: Image.Image, new: Image.Image) -> Image.Image:
    if not now.size == old.size == new.size:
        return now

    other = ImageChops.difference(now, old).split()
    differs = reduce(ImageChops.lighter, other)

    return Image.composite(new, now, differs.point(lambda value: 0 if value else 255))
