from collections.abc import Iterable

from pixelize.tiles.painted import SOLID
from pixelize.tiles.shades import Colour

# So near a colour of the tiles is that colour.
NEAR = 12


def split(word: int) -> Colour:
    return word & 255, word >> 8 & 255, word >> 16 & 255


def word_of(colour: Colour) -> int:
    return colour[0] | colour[1] << 8 | colour[2] << 16 | SOLID


# How much shade lies on a pixel, read from what it is with and without.
def share_of(ground: Colour, shown: Colour, shade: Colour) -> float:
    plain, seen, dark = max(zip(ground, shown, shade, strict=True), key=lambda each: abs(each[2] - each[0]))

    return (seen - plain) / (dark - plain) if dark != plain else 0


def lightened(colour: Colour, share: float, shade: Colour) -> Colour:
    return tuple(min(255, max(0, round((channel - dark * share) / (1 - share))))
                 for channel, dark in zip(colour, shade, strict=True))


# Deep ground is drawn darker than its tile. A colour picked and drawn there stands for the tile's own colour that
# looks like it under that shade, or it would get dark twice.
def unshaded(word: int, share: float, shade: Colour, own: Iterable[int]) -> int:
    if not 0 < share < 1 or not word >> 24:
        return word

    wanted = split(word)

    def far(other: int) -> float:
        return sum(abs(channel + (dark - channel) * share - goal)
                   for channel, dark, goal in zip(split(other), shade, wanted, strict=True))

    nearest = min(own, key=far)

    return nearest if far(nearest) <= NEAR else word_of(lightened(wanted, share, shade))
