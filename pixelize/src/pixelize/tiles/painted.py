from array import array
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass

from PIL import Image

NUMBER, SOLID = 0xFFFFFF, 0xFF000000


# While tiles are traced a picture's colours are numbers, each for one pixel of the paint. `paint` has the colour
# of each number as Pixelize made it, `now` as it is with its touch-ups. Number 0 is no pixel at all.
@dataclass
class Tracing:
    paint: array
    now: array

    def new_place(self) -> int:
        number = len(self.paint)
        self.paint.append(0)

        return number | (SOLID if number < len(self.now) and self.now[number] >> 24 else 0)


TRACING: ContextVar[Tracing | None] = ContextVar("tracing", default=None)


def words_of(picture: Image.Image) -> array:
    return array("I", picture.tobytes())


def picture_from(words: array, size: tuple[int, int]) -> Image.Image:
    return Image.frombytes("RGBA", size, words.tobytes())


@contextmanager
def traced(tracing: Tracing) -> Iterator[None]:
    before = TRACING.set(tracing)
    try:
        yield
    finally:
        TRACING.reset(before)


# Whatever chooses where to cut looks at the paint, never at a touch-up: one pixel drawn by hand would move the
# cuts, and with them tiles nobody touched.
def as_painted(picture: Image.Image) -> Image.Image:
    tracing = TRACING.get()
    if tracing is None:
        return picture

    paint = tracing.paint

    return picture_from(array("I", [paint[word & NUMBER] for word in words_of(picture)]), picture.size)


# The clear places of a part get numbers too, so a blade of grass drawn above the painted ones grows in every tile
# that part goes into.
def with_places(picture: Image.Image) -> Image.Image:
    tracing = TRACING.get()
    if tracing is None:
        return picture

    return picture_from(array("I", [word or tracing.new_place() for word in words_of(picture)]), picture.size)
