import math
from collections import Counter
from collections.abc import Iterable

from PIL import Image

from pixelize.merge import merged_palette, oklab
from pixelize.own_palettes import MOST, Codes
from pixelize.palettes import rgb

# How unlike every colour of the set one must look to get a colour of its own, in OKLab: moss on brown stone is
# about twice as far.
FAR = 0.05
STRIP = 200_000

Counts = Counter[tuple[int, int, int]]


def few_colours(image: Image.Image) -> Counts:
    rgba = image.convert("RGBA")
    if rgba.getcolors(MOST + 1) is None:
        few = rgba.convert("RGB").quantize(MOST, Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert("RGBA")
        few.putalpha(rgba.getchannel("A"))
        rgba = few

    counts: Counts = Counter()
    for count, colour in rgba.getcolors(rgba.width * rgba.height):
        if colour[3]:
            counts[colour[:3]] += count

    return counts


# The few colours that stand for all of these, rare ones such as eyes among them.
def merged_colours(counts: Counts, most: int) -> list[tuple[int, int, int]]:
    if len(counts) <= most:
        return list(counts)

    share = min(1, STRIP / counts.total())
    pixels = [colour for colour, count in counts.items() for _ in range(max(1, round(count * share)))]
    strip = Image.new("RGB", (len(pixels), 1))
    strip.putdata(pixels)
    flat = merged_palette(strip, most).getpalette()

    return list(dict.fromkeys(tuple(flat[i:i + 3]) for i in range(0, most * 3, 3)))


# One set of colours for all these pictures, from dark to light.
def set_of(pictures: Iterable[Counts], most: int) -> Codes:
    counts: Counts = sum(pictures, Counter())
    colours = sorted(merged_colours(counts, most), key=lambda colour: oklab(colour)[0])

    return tuple("{:02x}{:02x}{:02x}".format(*colour) for colour in colours)


# Greens of a plant, say, in a set made from stone: colours no colour of the set comes near.
def missing_colours(image: Image.Image, codes: Codes, most: int) -> list[tuple[int, int, int]]:
    if not most:
        return []

    known = [oklab(rgb(code)) for code in codes]
    far = {colour: count for colour, count in few_colours(image).items()
           if min(math.dist(oklab(colour), each) for each in known) > FAR}

    return merged_colours(Counter(far), most)
