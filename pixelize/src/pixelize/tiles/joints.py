from collections.abc import Callable

from PIL import Image

from pixelize.tiles.art import columns, light_of
from pixelize.tiles.painted import as_painted
from pixelize.tiles.seams import joined

# A joint is a line at least this deep, against the deepest one of the top.
DEEP_ENOUGH = 0.4
WHOLE = 6


# How much darker each column of a painted top is than the ones beside it: a joint between two slabs is a
# thin dark line down through the stone.
def joint_depths(top: Image.Image, walk: int, tall: int) -> list[float]:
    pixels = as_painted(top).load()
    lights = [sum(light_of(pixels[x, y]) for y in range(walk, walk + tall)) / tall for x in range(top.width)]

    return [min(lights[max(x - 2, 0)], lights[min(x + 2, top.width - 1)]) - light for x, light in enumerate(lights)]


def darkest_column(run: Image.Image, first: int) -> int:
    pixels = as_painted(run).load()
    lights = {x: sum(light_of(pixels[x, y]) for y in range(run.height) if pixels[x, y][3])
              for x in range(first, run.width)}

    return min(lights, key=lights.get)


# A left corner that ends in a dark joint of the run beside it. Cut straight, it showed half a stone there.
def met(end: Image.Image, run: Image.Image, first: int) -> Image.Image:
    wide = end.width - first
    last = darkest_column(run, wide)

    return joined(end, columns(run, last + 1 - wide, last + 1), wide, WHOLE)


# How much grows over the walk line there: a slab cut through a plant would leave half of it.
def growth(top: Image.Image, walk: int, left: int, right: int) -> int:
    alpha = as_painted(top).getchannel("A").crop((left, 0, right, walk))

    return sum(1 for value in alpha.get_flattened_data() if value)


# Where a slab for the left end and one for the right end begin: the left one right after a joint, the right
# one so that it stops right before a joint, both as bare as can be.
def slab_ends(top: Image.Image, walk: int, cell: int) -> tuple[int, int]:
    depths = joint_depths(top, walk + cell // 8, cell // 2)
    inside = range(cell, top.width - cell)
    deepest = max(depths[x] for x in inside)
    joints = [x for x in inside if depths[x] >= deepest * DEEP_ENOUGH]

    def barest(start_of: Callable[[int], int]) -> int:
        best = min(joints, key=lambda x: (growth(top, walk, start_of(x), start_of(x) + cell), -depths[x]))

        return start_of(best)

    return barest(lambda x: x + 1), barest(lambda x: x - cell)
