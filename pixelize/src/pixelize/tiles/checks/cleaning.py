from collections.abc import Callable

from PIL import Image, ImageChops, ImageFilter

from pixelize.tiles.painting import box_of, flood
from pixelize.tiles.records import Mark

MISSING = "{count} pixels are missing here, but the painting has them."
PINK = "{count} pixels here still have the pink of the painting's ground."
COLOUR = "The painted colour is lost here. Allow more colours, or paint fewer."
# How many pixels that touch each other are a fault, and not a rough edge or a fine line, for a
# tile of 16 pixels.
HOLE, STAIN, FADED = 3, 3, 60
# How far apart two colours are, red, green and blue together, that one would not call the same.
OFF = 60
PURPLE = 20


# Marks each group of pixels that is large enough, in the picture of the pixel pieces.
def spots(mask: Image.Image, check: str, words: str, least: int) -> list[Mark]:
    width = mask.width
    wrong = {(i % width, i // width) for i, value in enumerate(mask.get_flattened_data()) if value}
    found = []
    while wrong:
        group = flood(wrong, next(iter(wrong)))
        if len(group) >= least:
            found.append(Mark(check, words.format(count=len(group)), box_of(group), "pixels", "pixels"))

    return sorted(found, key=lambda mark: mark.box)


def over(low: int) -> Callable[[int], int]:
    return lambda value: 255 if value > low else 0


# Near each other colours mix in the eye, so it is the colour of a small patch that must stay.
def patch(picture: Image.Image) -> Image.Image:
    solid = Image.new("RGBA", picture.size)
    solid.paste(picture, mask=picture.getchannel("A").point(over(127)))

    return solid.convert("RGB").filter(ImageFilter.BoxBlur(1))


def pink_in(pixels: Image.Image) -> Image.Image:
    red, green, blue, shown = pixels.split()
    purple = (ImageChops.subtract(channel, green).point(over(PURPLE)) for channel in (red, blue))

    return ImageChops.multiply(ImageChops.multiply(*purple), shown)


# What the pixel pieces lost of the cut pieces. A pixel is missing only where the cut one was wholly filled.
def pixel_marks(sheet: Image.Image, pixels: Image.Image, unit: int) -> list[Mark]:
    cut = sheet.resize(pixels.size, Image.Resampling.BOX)
    missing = ImageChops.multiply(cut.getchannel("A").point(over(254)), ImageChops.invert(pixels.getchannel("A")))
    red, green, blue = ImageChops.difference(patch(cut), patch(pixels)).split()
    off = ImageChops.add(ImageChops.add(red, green), blue).point(over(OFF))

    return [*spots(missing, "missing", MISSING, HOLE * unit**2), *spots(pink_in(pixels), "pink", PINK, STAIN * unit**2),
            *spots(off, "colour", COLOUR, FADED * unit**2)]
