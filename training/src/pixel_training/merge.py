import math
from dataclasses import dataclass

from PIL import Image

# Median cut first brings the sprite down to this many colours, so the merge has few pairs to compare.
# Many more than are kept, or median cut has already folded the small colours away.
ROUGH_COLOURS = 96
MOST_ROUGH = 256


@dataclass
class Group:
    colour: tuple[float, float, float]
    count: int

    def lab(self) -> tuple[float, float, float]:
        return oklab(self.colour)


def linear(channel: float) -> float:
    value = channel / 255

    return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4


def oklab(colour: tuple) -> tuple[float, float, float]:
    # OKLab, where equal distances look equally different: RGB calls a dark green and a dark blue close.
    red, green, blue = (linear(channel) for channel in colour[:3])
    long = math.cbrt(0.4122 * red + 0.5363 * green + 0.0514 * blue)
    medium = math.cbrt(0.2119 * red + 0.6807 * green + 0.1074 * blue)
    short = math.cbrt(0.0883 * red + 0.2817 * green + 0.6300 * blue)

    return (0.2105 * long + 0.7936 * medium - 0.0041 * short,
            1.9780 * long - 2.4286 * medium + 0.4506 * short,
            0.0259 * long + 0.7828 * medium - 0.8087 * short)


def closest_pair(labs: list[tuple]) -> tuple[int, int]:
    pairs = ((first, second) for first in range(len(labs)) for second in range(first + 1, len(labs)))

    return min(pairs, key=lambda pair: math.dist(labs[pair[0]], labs[pair[1]]))


def merged(groups: list[Group], most: int) -> list[Group]:
    groups = list(groups)
    labs = [group.lab() for group in groups]
    while len(groups) > most:
        first, second = closest_pair(labs)
        one, other = groups[first], groups[second]
        count = one.count + other.count
        mix = tuple((a * one.count + b * other.count) / count for a, b in zip(one.colour, other.colour, strict=True))
        groups[first] = Group(mix, count)
        labs[first] = groups[first].lab()
        del groups[second], labs[second]

    return groups


def merged_palette(image: Image.Image, most: int) -> Image.Image:
    # The most alike colours merge first, so a 2-pixel eye unlike anything near it is kept, where
    # median cut alone folds it into a big area of the same lightness.
    rough_count = min(MOST_ROUGH, max(ROUGH_COLOURS, 2 * most))
    rough = image.convert("RGB").quantize(colors=rough_count, method=Image.Quantize.MEDIANCUT,
                                          dither=Image.Dither.NONE)
    flat = rough.getpalette()
    groups = [Group(tuple(flat[index * 3:index * 3 + 3]), count) for count, index in rough.getcolors()]
    colours = [tuple(round(channel) for channel in group.colour) for group in merged(groups, most)]

    palette = Image.new("P", (1, 1))
    channels = [channel for colour in colours for channel in colour]
    # Pillow fills a short palette with black, which would join in as a colour nobody chose.
    palette.putpalette(channels + channels[:3] * (256 - len(colours)))

    return palette


def merge_colours(sprite: Image.Image, most: int) -> Image.Image:
    palette = merged_palette(sprite, most)

    return sprite.convert("RGB").quantize(palette=palette, dither=Image.Dither.NONE).convert("RGB")
