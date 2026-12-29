import random
from functools import cache

from PIL import Image, ImageDraw

from pixelize.tiles.cutting import settings_for
from pixelize.tiles.making import Pictures, make_steps
from pixelize.tiles.settings import Settings

MAGENTA = (255, 0, 255)
DARK = (34, 18, 14)
STONES = ((150, 112, 82), (128, 94, 70), (112, 80, 60), (170, 130, 96))
GRASS = ((150, 160, 50), (176, 184, 60), (120, 132, 40))
# The paintings are drawn small and made bigger, as painted pixels are four picture pixels wide.
PIXEL = 4
OUTLINE = 2


def stone(draw: ImageDraw.ImageDraw, chance: random.Random, x: float, y: float) -> None:
    wide, tall, colour = chance.uniform(5, 8), chance.uniform(4, 7), chance.choice(STONES)
    draw.ellipse((x - wide, y - tall, x + wide, y + tall), tuple(value // 3 for value in colour))
    draw.ellipse((x - wide + OUTLINE, y - tall + OUTLINE, x + wide - OUTLINE, y + tall - OUTLINE), colour)
    for _ in range(9):
        spot = x + chance.uniform(-0.6, 0.6) * wide, y + chance.uniform(-0.6, 0.6) * tall
        draw.point(spot, tuple(round(value * chance.uniform(0.7, 1.15)) for value in colour))


def rim(draw: ImageDraw.ImageDraw, chance: random.Random, box: tuple[int, int, int, int]) -> None:
    left, top, right, bottom = box
    for x in range(left, right + 1, 7):
        stone(draw, chance, x, top + chance.uniform(-2, 2))
        stone(draw, chance, x, bottom + chance.uniform(-2, 2))

    for y in range(top + 7, bottom, 7):
        stone(draw, chance, left + chance.uniform(-2, 2), y)
        stone(draw, chance, right + chance.uniform(-2, 2), y)


def bigger(picture: Image.Image) -> Image.Image:
    return picture.resize((picture.width * PIXEL, picture.height * PIXEL), Image.Resampling.NEAREST)


def grass(draw: ImageDraw.ImageDraw, chance: random.Random, left: int, right: int) -> None:
    for x in range(left, right):
        end = min(x - left, right - 1 - x, 4)
        for y in range(40 - end // 2, 44 + end + chance.randint(0, 3)):
            draw.point((x, y), chance.choice(GRASS))


# A block painted whole, a window in the same rim, and a strip of grass, as the painting words ask for them.
def pattern(seed: int = 4) -> Image.Image:
    chance, picture = random.Random(seed), Image.new("RGB", (384, 256), MAGENTA)
    draw = ImageDraw.Draw(picture)
    draw.rectangle((16, 36, 200, 220), DARK)
    rim(draw, chance, (16, 36, 200, 220))
    draw.rectangle((236, 100, 348, 212), DARK)
    rim(draw, chance, (262, 126, 322, 186))
    draw.rectangle((268, 132, 316, 180), MAGENTA)
    grass(draw, chance, 220, 372)

    return bigger(picture)


def wall(seed: int = 5, wide: int = 540) -> Image.Image:
    chance, picture = random.Random(seed), Image.new("RGB", (wide, 224), DARK)
    draw = ImageDraw.Draw(picture)
    for y in range(0, 232, 9):
        for x in range(0, wide + 8, 11):
            stone(draw, chance, x + chance.uniform(-3, 3), y + chance.uniform(-3, 3))

    return bigger(picture)


def slab(size: tuple[int, int], chance: random.Random) -> Image.Image:
    picture = Image.new("RGB", (size[0] + 20, size[1] + 20), MAGENTA)
    draw = ImageDraw.Draw(picture)
    draw.rectangle((13, 13, size[0] + 4, size[1] + 4), DARK)
    for y in range(12, size[1] + 8, 8):
        for x in range(12, size[0] + 8, 9):
            stone(draw, chance, x + chance.uniform(-2, 2), y + chance.uniform(-2, 2))

    return picture


# A long top, a long underside under it, a left end and a right end.
def edges(seed: int = 6) -> Image.Image:
    chance, picture = random.Random(seed), Image.new("RGB", (384, 256), MAGENTA)
    for size, at in (((330, 26), (10, 4)), ((330, 16), (10, 60)), ((46, 130), (30, 106)), ((46, 130), (220, 106))):
        picture.paste(slab(size, chance), at)

    return bigger(picture)


# Two plants and a stone, apart from each other.
def decor(seed: int = 7) -> Image.Image:
    chance, picture = random.Random(seed), Image.new("RGB", (384, 256), MAGENTA)
    draw = ImageDraw.Draw(picture)
    for left in (30, 150):
        for _ in range(12):
            tip = left + chance.randint(0, 40), 60 + chance.randint(0, 20)
            draw.line((left + 20, 100, *tip), chance.choice(GRASS), 3)

    draw.ellipse((280, 70, 320, 100), STONES[0])

    return bigger(picture)


# The tiles of a good set of each kind of painting, made once for all tests.
@cache
def tiles_from(*names: str) -> tuple[Pictures, Settings]:
    draw = {"pattern": pattern, "wall": wall, "edges": edges, "decor": decor}
    paintings, made = {name: draw[name]() for name in names}, {}
    settings = settings_for(set(paintings), Settings())
    for step in make_steps(paintings, settings):
        made |= step.pictures

    return made, settings
