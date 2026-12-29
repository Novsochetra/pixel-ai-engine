from PIL import Image

from pixelize.convert import Options, pixelize
from pixelize.palettes import NO_PALETTE, Colours
from pixelize.tiles.art import empty

# A painted outline is under half a game pixel wide, and Pixelize reads only the middle of a pixel, so it
# would keep the line in scraps: each painting first comes down to two spots for each game pixel.
SPOTS = 2
# Near square, so all pieces show large on the page.
WIDEST = 440
GAP = 2


Size = tuple[int, int]


def places(sizes: list[Size]) -> tuple[list[Size], Size]:
    found, across, down, tall = [], 0, 0, 0
    for width, height in sizes:
        if across and across + width > WIDEST:
            across, down, tall = 0, down + tall + GAP, 0

        found.append((across, down))
        across, tall = across + width + GAP, max(tall, height)

    return found, (max(x + width for (x, _), (width, _) in zip(found, sizes, strict=True)), down + tall)


# All pieces on one sheet, so one run of Pixelize gives them one small set of colours.
def one_sheet(pieces: dict[str, Image.Image], shrink: int) -> tuple[Image.Image, dict[str, tuple[int, int, int, int]]]:
    sizes = [(round(piece.width / shrink), round(piece.height / shrink)) for piece in pieces.values()]
    spots, (width, height) = places(sizes)
    sheet = empty(width * SPOTS, height * SPOTS)
    for piece, (x, y), (across, down) in zip(pieces.values(), spots, sizes, strict=True):
        sheet.paste(piece.resize((across * SPOTS, down * SPOTS), Image.Resampling.BOX), (x * SPOTS, y * SPOTS))

    boxes = [(x, y, x + across, y + down) for (x, y), (across, down) in zip(spots, sizes, strict=True)]

    return sheet, dict(zip(pieces, boxes, strict=True))


def pixel_sheet(sheet: Image.Image, colours: int) -> Image.Image:
    return pixelize(sheet, Options(sheet.width // SPOTS, Colours(NO_PALETTE, colours))).image
