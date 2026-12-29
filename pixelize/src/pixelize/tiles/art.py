from itertools import accumulate

from PIL import Image

CLEAR = (0, 0, 0, 0)
LIGHT = (0.3, 0.59, 0.11)
Flip = Image.Transpose


def empty(width: int, height: int) -> Image.Image:
    return Image.new("RGBA", (width, height), CLEAR)


def light_of(pixel: tuple) -> float:
    return pixel[0] * LIGHT[0] + pixel[1] * LIGHT[1] + pixel[2] * LIGHT[2]


def columns(part: Image.Image, first: int, last: int) -> Image.Image:
    return part.crop((first, 0, last, part.height))


def rows(part: Image.Image, first: int, last: int) -> Image.Image:
    return part.crop((0, first, part.width, last))


def side_by_side(*parts: Image.Image) -> Image.Image:
    out = empty(sum(part.width for part in parts), max(part.height for part in parts))
    for part, x in zip(parts, accumulate((part.width for part in parts), initial=0), strict=False):
        out.paste(part, (x, 0))

    return out


def one_over_other(*parts: Image.Image) -> Image.Image:
    return turned(side_by_side(*map(turned, parts)))


def turned(part: Image.Image) -> Image.Image:
    return part.transpose(Flip.TRANSPOSE)


def mirrored(part: Image.Image) -> Image.Image:
    return part.transpose(Flip.FLIP_LEFT_RIGHT)


def upside_down(part: Image.Image) -> Image.Image:
    return part.transpose(Flip.FLIP_TOP_BOTTOM)


def laid(under: Image.Image, over: Image.Image) -> Image.Image:
    return Image.alpha_composite(under, over)


def left_and_right(left: Image.Image, right: Image.Image) -> Image.Image:
    half = left.width // 2

    return side_by_side(columns(left, 0, half), columns(right, half, right.width))


def upper_and_lower(upper: Image.Image, lower: Image.Image) -> Image.Image:
    half = upper.height // 2

    return one_over_other(rows(upper, 0, half), rows(lower, half, lower.height))


def split(strip: Image.Image, cell: int) -> list[Image.Image]:
    return [columns(strip, x, x + cell) for x in range(0, strip.width, cell)]


def split_down(strip: Image.Image, cell: int) -> list[Image.Image]:
    return [rows(strip, y, y + cell) for y in range(0, strip.height, cell)]


def solid(part: Image.Image, x: int, y: int) -> bool:
    return part.getpixel((x, y))[3] > 0


# How many clear pixels come before the first solid one, in each row; a row with none has 0.
def first_solid(part: Image.Image) -> list[int]:
    alpha = part.getchannel("A")
    found = (row_box(alpha, y) for y in range(part.height))

    return [box[0] if box else 0 for box in found]


def row_box(alpha: Image.Image, y: int) -> tuple | None:
    return alpha.crop((0, y, alpha.width, y + 1)).getbbox()
