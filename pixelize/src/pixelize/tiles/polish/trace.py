from array import array
from dataclasses import dataclass
from itertools import accumulate

from PIL import Image

from pixelize.tiles.making import Cut, tiles_from_pixels
from pixelize.tiles.painted import NUMBER, SOLID, Tracing, picture_from, traced, words_of

BARE = "bare-"


# The tiles with and without their cover are laid out alike, so a place in one is the same place in the other.
def sort_of(name: str) -> str:
    return name.removeprefix(BARE)


# Which pixel each place of a tile picture shows. The sheet's own pixels are numbered first, from 1, and then the
# clear places round its parts. A place that shows none of those has a number of its own after them.
@dataclass(frozen=True)
class Trace:
    sizes: dict[str, tuple[int, int]]
    numbers: dict[str, array]
    # The last number that can show at more than one place.
    last: int
    # What places of their own show before anybody touches them, such as the soft shade of a corner.
    own: dict[int, int]


def numbered(count: int, now: array, size: tuple[int, int]) -> Image.Image:
    return picture_from(array("I", [i | (SOLID if now[i] >> 24 else 0) for i in range(1, count + 1)]), size)


def shows_paint(word: int) -> bool:
    return word >> 24 in (0, 255) and word & NUMBER > 0


# Cuts the tiles from numbers in place of colours: `sheet` is as Pixelize made it, `now` has each number's colour.
def trace(sheet: array, now: array, size: tuple[int, int], cut: Cut) -> Trace:
    tracing = Tracing(array("I", [0, *sheet]), now)
    with traced(tracing):
        pictures = tiles_from_pixels(numbered(len(sheet), now, size), cut)

    sizes = {name: picture.size for name, picture in pictures.items()}
    sorts = {sort_of(name): width * height for name, (width, height) in sizes.items()}
    last = len(tracing.paint) - 1
    starts = dict(zip(sorts, accumulate(sorts.values(), initial=last), strict=False))

    numbers, own = {}, {}
    for name, picture in pictures.items():
        words, start = words_of(picture), starts[sort_of(name)] + 1
        own |= {start + i: word for i, word in enumerate(words) if 0 < word >> 24 < 255}
        numbers[name] = array("I", [word & NUMBER if shows_paint(word) else start + i for i, word in enumerate(words)])

    return Trace(sizes, numbers, last, own)
