from dataclasses import dataclass, field

from PIL import Image
from pixelize.background import clear_background
from pixelize.grid import find_grid
from pixelize.palettes import NO_PALETTE, SHADES, Colours, limit_colours, palette_image

from pixel_training.regrid import PALETTE_SIZE, regrid

# Outlines are one pixel wide, so a block often holds only part of one and the most common colour
# is what is next to it: the outline breaks. A clearly darker colour that covers this share of a
# block wins instead.
OUTLINE_SHARE = 0.25
OUTLINE_GAP = 40


def palette_of(sprite: Image.Image, background: tuple = (255, 255, 255)) -> Image.Image:
    """The colours of a sprite on its background, to snap other pictures of it to the same colours."""
    flat = Image.new("RGBA", sprite.size, background + (255,))
    flat.alpha_composite(sprite.convert("RGBA"))

    return flat.convert("RGB").quantize(colors=PALETTE_SIZE, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)


def block_mode(image: Image.Image, size: int, palette: Image.Image | None = None) -> Image.Image:
    # The most common colour of each block, not the average: averaging is what blurs pixel art.
    # With a palette (from palette_of), only its colours are used.
    if palette is None:
        paletted = image.convert("RGB").quantize(colors=PALETTE_SIZE, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    else:
        paletted = image.convert("RGB").quantize(palette=palette, dither=Image.Dither.NONE)
    block_width, block_height = image.width / size, image.height / size

    small = Image.new("P", (size, size))
    small.putpalette(paletted.getpalette())
    flat = paletted.getpalette()
    colors = [tuple(flat[index:index + 3]) for index in range(0, len(flat), 3)]

    for y in range(size):
        for x in range(size):
            box = (round(x * block_width), round(y * block_height), round((x + 1) * block_width), round((y + 1) * block_height))
            counts = paletted.crop(box).getcolors(maxcolors=256)
            small.putpixel((x, y), pick(counts, colors))

    return small.convert("RGBA")


def lightness(color: tuple) -> float:
    return 0.299 * color[0] + 0.587 * color[1] + 0.114 * color[2]


def pick(counts: list[tuple[int, int]], colors: list[tuple]) -> int:
    """The colour for one block: the most common one, unless a clearly darker one (an outline) has its share."""
    main = max(counts)[1]
    total = sum(count for count, _ in counts)
    # A block of many colours, none with its share, keeps the most common one.
    shares = [index for count, index in counts if count >= OUTLINE_SHARE * total] or [main]
    darkest = min(shares, key=lambda index: lightness(colors[index]))

    return darkest if lightness(colors[darkest]) <= lightness(colors[main]) - OUTLINE_GAP else main


def snap_palette(image: Image.Image, colours: Colours) -> Image.Image | None:
    if colours.palette != NO_PALETTE:
        return palette_image(colours.palette)

    if colours.most <= PALETTE_SIZE:
        return None

    # One more than asked: the background takes a colour too, and it is cleared afterwards.
    return image.convert("RGB").quantize(colors=colours.most + 1, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)


def pixelate(image: Image.Image, size: int, colours: Colours = Colours()) -> Image.Image:
    if colours.palette in SHADES:
        image = image.convert("L").convert("RGB")

    # A picture with a pixel grid is read cell by cell on that grid; one without falls back to
    # blocks of the size asked, which smear when the model's pixels are not that size.
    grid = find_grid(image, size)
    if grid is None:
        sprite = block_mode(image, size, snap_palette(image, colours))
    else:
        sprite = regrid(image, grid, size, colours)

    return limit_colours(clear_background(sprite), colours)


@dataclass(frozen=True)
class Snap:
    size: int = 64
    colours: Colours = field(default_factory=Colours)

    def __call__(self, image: Image.Image) -> Image.Image:
        return pixelate(image, self.size, self.colours)


def blow_up(image: Image.Image, size: int, background: tuple = (255, 255, 255)) -> Image.Image:
    flat = Image.new("RGBA", image.size, background + (255,))
    flat.alpha_composite(image.convert("RGBA"))

    return flat.convert("RGB").resize((size, size), Image.NEAREST)
