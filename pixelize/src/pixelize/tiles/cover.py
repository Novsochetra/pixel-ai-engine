from PIL import Image

from pixelize.tiles.art import CLEAR, columns, empty, laid, left_and_right, rows
from pixelize.tiles.painted import as_painted
from pixelize.tiles.seams import Loop, looped

Tops = dict[str, Image.Image]
# The share of a row that is solid where a cover, such as grass, lies on the ground.
LYING = 0.85
# In pixels of a 16 pixel tile: the first rows of the stone, which its cover hides.
HIDDEN = 2
ENDS = ("l", "r", "one")


def lying_row(cover: Image.Image) -> int:
    alpha = as_painted(cover).getchannel("A")
    shares = (sum(1 for value in rows(alpha, y, y + 1).get_flattened_data() if value) / cover.width
              for y in range(cover.height))

    return next((y for y, share in enumerate(shares) if share >= LYING), 0)


# A cover cut like a top: a long run and its own painted ends, each a cell over the walk line and a cell under it.
def cover_tops(cover: Image.Image, wide: int, cell: int) -> Tops:
    line = lying_row(cover)
    level = rows(cover, line - cell, line + cell)
    left, right = columns(level, 0, cell), columns(level, level.width - cell, level.width)
    run = looped(columns(level, cell, level.width - cell), Loop(wide, cell, 5 * cell))

    return {"run": run, "l": left, "r": right, "one": left_and_right(left, right)}


# What stands up from the stone would show as dots in the grass, so only the stone under the walk line stays.
def covered(tops: Tops, cover: Tops) -> Tops:
    out = {}
    for name, top in tops.items():
        under = top.copy()
        under.paste(CLEAR, (0, 0, top.width, top.height // 2 + HIDDEN * top.height // 32))
        out[name] = laid(under, cover[name])

    return out


# The cover as a picture of its own: the run, and under it the left end, the right end and a lone one.
def cover_sheet(cover: Tops) -> Image.Image:
    run = cover["run"]
    out = empty(run.width, 2 * run.height)
    out.paste(run, (0, 0))
    for i, name in enumerate(ENDS):
        out.paste(cover[name], (i * run.height // 2, run.height))

    return out
