from statistics import median

from PIL import Image, ImageChops, ImageFilter

from pixelize.app.api import Refused
from pixelize.tiles.art import LIGHT, light_of

RIM = 6
# How far, in painted pixels, clean paint is looked for.
BESIDE = 2
SAMPLE = 4
SMALLEST = 9000
FEWEST_PINK = 400
# How far down a wall's sorted colours its dark one is found, and how much darker still its middle gets.
DARK, DARKER = 0.12, 0.8
ORDER = ("top", "underside", "left", "right")


def backdrop_colour(picture: Image.Image) -> tuple[float, ...]:
    width, height = picture.size
    edges = [(0, 0, width, RIM), (0, height - RIM, width, height), (0, 0, RIM, height), (width - RIM, 0, width, height)]
    border = [pixel for edge in edges for pixel in picture.crop(edge).get_flattened_data()]
    pink = [(red, green, blue) for red, green, blue in border if red > green + 60 and blue > green + 30]

    return tuple(median(channel) for channel in zip(*(pink if len(pink) > FEWEST_PINK else border), strict=True))


def above(one: Image.Image, other: Image.Image, by: int) -> Image.Image:
    return ImageChops.subtract(one, other).point(lambda value: 255 if value > by else 0)


def distance(picture: Image.Image, colour: tuple[float, ...]) -> Image.Image:
    flat = Image.new("RGB", picture.size, tuple(round(channel) for channel in colour))
    red, green, blue = ImageChops.difference(picture, flat).split()

    return ImageChops.add(ImageChops.add(red, green), blue)


# The paint next to the rim, spread out over it.
def paint_beside(picture: Image.Image, unclean: Image.Image) -> Image.Image:
    paint = picture.convert("RGBA")
    paint.putalpha(ImageChops.invert(unclean))
    spread = paint.convert("RGBa").filter(ImageFilter.BoxBlur(BESIDE)).convert("RGBA")

    return spread.convert("RGB")


# The magenta goes before Pixelize, or it eats colours and leaves a purple rim. A rim made grey is no better: of
# the few colours of a set, a cold one from a plant can be the nearest to it.
def cleared(painting: Image.Image) -> Image.Image:
    picture = painting.convert("RGB")
    red, green, blue = picture.split()
    near = distance(picture, backdrop_colour(picture)).point(lambda value: 255 if value < 90 else 0)
    pink = ImageChops.multiply(above(red, green, 60), above(blue, green, 45))
    clear = ImageChops.lighter(near, pink)

    rim = ImageChops.multiply(above(red, green, 14), above(blue, green, 22))
    clean = paint_beside(picture, ImageChops.lighter(rim, clear))
    out = Image.composite(clean, picture, rim).convert("RGBA")
    out.putalpha(ImageChops.invert(clear))
    out.paste((0, 0, 0, 0), mask=clear)

    return out


def flood(solid: set, start: tuple[int, int]) -> list[tuple[int, int]]:
    solid.discard(start)
    found, waiting = [], [start]
    while waiting:
        x, y = waiting.pop()
        found.append((x, y))
        near = {(x + across, y + down) for across in (-1, 0, 1) for down in (-1, 0, 1)} & solid
        solid -= near
        waiting += near

    return found


def groups(part: Image.Image, step: int = 1) -> list[list[tuple[int, int]]]:
    alpha = part.getchannel("A").load()
    solid = {(x // step, y // step)
             for y in range(0, part.height, step) for x in range(0, part.width, step) if alpha[x, y]}

    return [flood(solid, next(iter(solid))) for _ in iter(lambda: bool(solid), False)]


def box_of(points: list[tuple[int, int]], step: int = 1) -> tuple[int, int, int, int]:
    across, down = zip(*points, strict=True)

    return min(across) * step, min(down) * step, (max(across) + 1) * step, (max(down) + 1) * step


# The groups are found on every fourth pixel, so a thin outline between two of those lies outside their box.
def whole_box(picture: Image.Image, group: list[tuple[int, int]]) -> tuple[int, int, int, int]:
    left, top, right, bottom = box_of(group, SAMPLE)
    left, top = max(left - SAMPLE, 0), max(top - SAMPLE, 0)
    near = left, top, min(right + SAMPLE, picture.width), min(bottom + SAMPLE, picture.height)
    inside = picture.getchannel("A").crop(near).getbbox()

    return left + inside[0], top + inside[1], left + inside[2], top + inside[3]


def is_wide(box: tuple[int, int, int, int]) -> bool:
    return box[2] - box[0] > 2 * (box[3] - box[1])


def edge_boxes(picture: Image.Image) -> dict[str, tuple[int, int, int, int]]:
    boxes = [whole_box(picture, group) for group in groups(picture, SAMPLE) if len(group) * SAMPLE**2 >= SMALLEST]
    wide = sorted(filter(is_wide, boxes), key=lambda box: box[1])
    tall = sorted((box for box in boxes if not is_wide(box)), key=lambda box: box[0])
    if (len(wide), len(tall)) != (2, 2):
        raise Refused(f"The edges painting must show four pieces on flat magenta: a long top, a long underside under "
                      f"it, a left end and a right end. I see {len(wide)} long and {len(tall)} tall ones.")

    return dict(zip(ORDER, (*wide, *tall), strict=True))


# Ground stands back behind the fighters: less strong and darker, before Pixelize picks the colours.
def toned(picture: Image.Image, grey: float, light: float) -> Image.Image:
    # Pillow rounds to the nearest whole, and half a shade less makes it cut down.
    lines = [[((channel == own) * (1 - grey) + LIGHT[channel] * grey) * light for channel in range(3)] + [-0.5]
             for own in range(3)]
    out = picture.convert("RGB").convert("RGB", tuple(value for line in lines for value in line)).convert("RGBA")
    out.putalpha(picture.getchannel("A"))

    return out


# A wall sunk so far into its own dark colour: its stones stay, but only just.
def sunk(wall: Image.Image, share: float) -> Image.Image:
    small = sorted(wall.convert("RGB").resize((SAMPLE * 16, SAMPLE * 16)).get_flattened_data(), key=light_of)
    dark = tuple(int(channel * DARKER) for channel in small[int(len(small) * DARK)])

    return Image.blend(wall, Image.new("RGBA", wall.size, (*dark, 255)), share)
