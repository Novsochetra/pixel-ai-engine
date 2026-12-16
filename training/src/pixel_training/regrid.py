from collections import Counter

from PIL import Image, ImageChops

from pixel_training.cuts import axis_cuts, read_cells
from pixel_training.grid import Grid
from pixel_training.merge import merge_colours
from pixel_training.palettes import NO_PALETTE, Colours, palette_image

# How far, in RGB, a colour may be from the border colour and still count as background:
# generated backgrounds are never one flat colour, they drift and carry noise.
BACKGROUND_DISTANCE = 48
# Colours kept before the background is cleared and the sprite's own limit applies.
PALETTE_SIZE = 32


def border_color(image: Image.Image) -> tuple:
    width, height = image.size
    edge = [(x, 0) for x in range(width)] + [(x, height - 1) for x in range(width)]
    edge += [(0, y) for y in range(height)] + [(width - 1, y) for y in range(height)]

    return Counter(image.getpixel(point) for point in edge).most_common(1)[0][0]


def cell_colours(image: Image.Image, grid: Grid) -> Image.Image:
    columns, rows = axis_cuts(grid.x, image.width), axis_cuts(grid.y, image.height)

    return read_cells(image, columns, rows).convert("RGB")


def content_box(small: Image.Image, background: tuple) -> tuple[int, int, int, int]:
    difference = ImageChops.difference(small, Image.new("RGB", small.size, background)).convert("L")

    return difference.point(lambda value: 255 if value > BACKGROUND_DISTANCE else 0).getbbox() or (0, 0, 1, 1)


def fit(small: Image.Image, size: int) -> Image.Image:
    # The model's grid seldom has exactly the cells asked for: the character is cut out of its
    # background and put in the middle, scaled down only when it is bigger than the sprite.
    if small.size == (size, size):
        return small

    background = border_color(small)
    if small.width > size or small.height > size:
        small = small.crop(content_box(small, background))

    if small.width > size or small.height > size:
        scale = size / max(small.size)
        small = small.resize((max(1, round(small.width * scale)), max(1, round(small.height * scale))), Image.NEAREST)

    sprite = Image.new("RGB", (size, size), background)
    sprite.paste(small, ((size - small.width) // 2, (size - small.height) // 2))

    return sprite


def coarser(small: Image.Image, image: Image.Image, grid: Grid, size: int) -> Image.Image:
    # A model asked for 128 pixels that draws 64 makes cells twice the size asked: doubling them
    # back keeps the character as big in the sprite as it was in the picture.
    factor = round(grid.x.size / (image.width / size))

    return small.resize((small.width * factor, small.height * factor), Image.NEAREST) if factor > 1 else small


def regrid(image: Image.Image, grid: Grid, size: int, colours: Colours) -> Image.Image:
    sprite = fit(coarser(cell_colours(image, grid), image, grid, size), size)
    if colours.palette != NO_PALETTE:
        sprite = sprite.quantize(palette=palette_image(colours.palette), dither=Image.Dither.NONE)
    else:
        # One more than asked: the background takes a colour too, and it is cleared afterwards.
        sprite = merge_colours(sprite, max(PALETTE_SIZE, colours.most + 1))

    return sprite.convert("RGBA")
