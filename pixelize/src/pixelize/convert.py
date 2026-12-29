from dataclasses import dataclass, field

from PIL import Image

from pixelize.background import CLEAR, clear_background
from pixelize.colour_sets import missing_colours
from pixelize.cuts import even_cuts, flexible_grid, read_cells
from pixelize.merge import merged_palette
from pixelize.native import is_finished
from pixelize.palettes import NO_PALETTE, PALETTES, SHADES, Colours, limit_colours, palette_image, rgb
from pixelize.repeat import pixel_size

# A picture with no pixels of its own (a photo, a painting) is made this many pixels wide unless asked.
DEFAULT_WIDTH = 128
DEFAULT_COLOURS = 64


@dataclass(frozen=True)
class Options:
    width: int | None = None
    colours: Colours = field(default_factory=lambda: Colours(NO_PALETTE, DEFAULT_COLOURS))
    clear_background: bool = False


@dataclass(frozen=True)
class Pixelized:
    image: Image.Image
    # The size of the picture's own pixels, in its pixels, or None when it had none to find.
    pixel: float | None


def grey(image: Image.Image) -> Image.Image:
    # Shade palettes are one colour's lightness, so the picture goes onto them by lightness.
    rgba = image.convert("RGBA")
    flat = rgba.convert("L").convert("RGBA")
    flat.putalpha(rgba.getchannel("A"))

    return flat


def cuts_for(image: Image.Image, width: int | None) -> tuple[list[int], list[int], float | None]:
    if width is None and is_finished(image):
        return even_cuts(image.width, image.width), even_cuts(image.height, image.height), 1.0

    sizes = None if width else pixel_size(image)
    if sizes is None:
        across = width or DEFAULT_WIDTH
        down = max(1, round(across * image.height / image.width))

        return even_cuts(image.width, across), even_cuts(image.height, down), None

    columns, rows = flexible_grid(image, sizes)
    cells = len(columns) - 1 + len(rows) - 1

    return columns, rows, (columns[-1] - columns[0] + rows[-1] - rows[0]) / cells


def palette_for(small: Image.Image, colours: Colours) -> Image.Image | None:
    if colours.own:
        return palette_image([*map(rgb, colours.own), *missing_colours(small, colours.own, colours.free)])

    if colours.palette != NO_PALETTE:
        return palette_image([rgb(code) for code in PALETTES[colours.palette]])

    opaque = [pixel[:3] for pixel in small.get_flattened_data() if pixel[3]]
    if not opaque:
        return None

    strip = Image.new("RGB", (len(opaque), 1))
    strip.putdata(opaque)

    return merged_palette(strip, colours.most)


# Pillow looks up a near colour a little coarsely, so one that is in the set already could turn into its neighbour.
def with_exact(snapped: Image.Image, small: Image.Image, own: tuple[str, ...]) -> Image.Image:
    known = {rgb(code) for code in own}
    pixels = zip(snapped.get_flattened_data(), small.get_flattened_data(), strict=True)
    exact = snapped.copy()
    exact.putdata([(*old[:3], new[3]) if old[:3] in known else new for new, old in pixels])

    return exact


def limited(small: Image.Image, colours: Colours) -> Image.Image:
    palette = palette_for(small, colours)
    if palette is None:
        return small

    snapped = small.convert("RGB").quantize(palette=palette, dither=Image.Dither.NONE).convert("RGBA")
    # Transparent cells keep no colour of their own, so they do not count as one.
    snapped = Image.composite(snapped, Image.new("RGBA", small.size, CLEAR), small.getchannel("A"))

    if colours.own:
        return with_exact(snapped, small, colours.own)

    # A palette's colours stay as they are, so its most used ones are kept up to the limit.
    return limit_colours(snapped, colours) if colours.palette != NO_PALETTE else snapped


def pixelize(image: Image.Image, options: Options = Options()) -> Pixelized:
    if options.colours.palette in SHADES:
        image = grey(image)

    columns, rows, pixel = cuts_for(image, options.width)
    small = limited(read_cells(image, columns, rows), options.colours)
    if options.clear_background:
        small = clear_background(small)

    return Pixelized(small, pixel)
