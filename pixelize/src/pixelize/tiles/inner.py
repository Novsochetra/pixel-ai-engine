from PIL import Image

from pixelize.tiles.art import empty, first_solid, laid, light_of, mirrored, rows, upside_down
from pixelize.tiles.painted import as_painted
from pixelize.tiles.parts import Parts
from pixelize.tiles.shades import Colour, nook

# How far lower ground and a ceiling's rock run into a wall, row by row: round, as painted ends are.
RUN_IN, FOOT_IN = (6, 6, 6, 5, 5, 4, 3, 2), (1, 2, 2, 4, 3, 5, 6, 7)


# Lower ground beside a wall of earth goes on into the wall's foot, and stops there with its own painted end: a
# plain cut through lit grass looks broken off.
def run_in(left_end: Image.Image, cell: int, unit: int) -> Image.Image:
    out = empty(cell, cell)
    for y in range(cell // 2):
        wide, first = RUN_IN[y // unit] * unit, first_solid(rows(left_end, y, y + 1))[0]
        out.paste(mirrored(left_end.crop((first, y, first + wide, y + 1))), (0, y))

    return out


# The rock under a ceiling goes on into the wall it runs into, less and less.
def foot_in(foot: Image.Image, cell: int, unit: int) -> Image.Image:
    out = empty(cell, cell)
    for y in range(cell // 2, cell):
        wide = FOOT_IN[(y - cell // 2) // unit] * unit
        out.paste(foot.crop((foot.width - wide, y, foot.width, y + 1)), (0, y))

    return out


# The same with a painted lower corner, turned round: its outline then ends the rock inside the wall.
def corner_in(left_foot: Image.Image, unit: int) -> Image.Image:
    cell = left_foot.height
    upper = run_in(upside_down(left_foot), cell, unit)

    return upside_down(upper)


# An end that is painted lit does not look finished against a wall, so the darker one of the two runs in.
def outline_light(left_end: Image.Image) -> float:
    firsts, paint = first_solid(rows(left_end, 0, left_end.height // 2)), as_painted(left_end).load()

    return sum(light_of(paint[x, y]) for y, x in enumerate(firsts))


# The inner corners in the order of the atlas, made from the painted ends.
def made_corners(walk: dict[str, Image.Image], parts: Parts, unit: int) -> list[Image.Image]:
    cell = parts.feet.height
    run = run_in(min(walk["l"], mirrored(walk["r"]), key=outline_light), cell, unit)
    if parts.foot_ends:
        low = [corner_in(mirrored(parts.foot_ends["r"]), unit), mirrored(corner_in(parts.foot_ends["l"], unit))]
    else:
        low = [foot_in(parts.feet, cell, unit), mirrored(foot_in(mirrored(parts.feet), cell, unit))]

    return [run, mirrored(run), *low]


# The game lays a little soft shade where a ceiling meets a wall; stone covers it where there is some.
def with_shade(corners: list[Image.Image], shade: Colour, unit: int) -> list[Image.Image]:
    soft = nook(shade, unit)

    return [*corners[:2], laid(soft, corners[2]), laid(mirrored(soft), corners[3])]
