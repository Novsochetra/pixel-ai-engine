from statistics import quantiles

from PIL import Image

from pixelize.tiles.art import empty, first_solid, rows
from pixelize.tiles.painted import as_painted

# In pixels of a 16 pixel tile. How deep a stone at an end may lie behind the ground's own edge, and how far out
# earth wobbles; this many solid pixels side by side are ground, not a blade of grass.
SUNK, OUT, FIRM = 3, 1, 5
# The ground's edge is where about a third of its rows have begun.
EDGE = 34


def ground_start(alpha: Image.Image, y: int, firm: int) -> int:
    solids = [value > 0 for value in rows(alpha, y, y + 1).get_flattened_data()]

    return next((x for x in range(len(solids) - firm) if all(solids[x:x + firm])), 0)


# What stands out is cut at the ground's edge, what lies deep moves out to it.
def straight_columns(face: Image.Image, cell: int, unit: int) -> Image.Image:
    first = first_solid(face)
    edge = int(quantiles(first, n=100, method="inclusive")[EDGE])
    out = empty(cell, face.height)
    for y, at in enumerate(first):
        left = edge + max(at - edge - SUNK * unit, 0)
        out.paste(face.crop((left, y, left + cell, y + 1)), (0, y))

    return out


# The same for earth: each row begins with its own painted outline, a little in or out, so no stone and no
# blade of grass is cut flat. Blades that would be cut are left out.
def rough_columns(face: Image.Image, cell: int, unit: int) -> Image.Image:
    alpha = as_painted(face).getchannel("A")
    starts = [ground_start(alpha, y, FIRM * unit) for y in range(face.height)]
    edge = int(quantiles(starts, n=100, method="inclusive")[EDGE])
    out = empty(cell, face.height)
    for y, at in enumerate(starts):
        shown = min(max(at - edge + OUT * unit, 0), SUNK * unit)
        out.paste(face.crop((at, y, at + cell - shown, y + 1)), (shown, y))

    return out
