from collections.abc import Callable

import pytest
from PIL import Image, ImageChops, ImageFilter

WHITE = (255, 255, 255)
OUTLINE = (30, 30, 40)
EYE = (40, 200, 60)
EYES = ((13, 9), (13, 10), (18, 9), (18, 10))
PARTS = [
    ((11, 4, 20, 6), (110, 60, 30)),
    ((11, 7, 20, 13), (240, 190, 150)),
    ((10, 14, 21, 27), (40, 80, 200)),
    ((17, 14, 21, 27), (30, 60, 150)),
    ((11, 28, 20, 29), (90, 50, 30)),
]


def outline(image: Image.Image) -> None:
    filled = {(x, y) for x in range(image.width) for y in range(image.height) if image.getpixel((x, y)) != WHITE}
    for x, y in filled:
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if (nx, ny) not in filled and 0 <= nx < image.width and 0 <= ny < image.height:
                image.putpixel((nx, ny), OUTLINE)


@pytest.fixture
def character() -> Image.Image:
    image = Image.new("RGB", (32, 32), WHITE)
    for box, colour in PARTS:
        image.paste(colour, (box[0], box[1], box[2] + 1, box[3] + 1))
    for point in EYES:
        image.putpixel(point, EYE)
    outline(image)

    return image


@pytest.fixture
def paint() -> Callable[[Image.Image, float, tuple[int, int]], Image.Image]:
    # Draws a sprite the way an image model does: pixels of no whole size, a grid that does not
    # start at the corner, soft edges and grain.
    def painted(sprite: Image.Image, scale: float = 15.37, offset: tuple[int, int] = (13, 21)) -> Image.Image:
        side = round(sprite.width * scale)
        canvas = Image.new("RGB", (side + 48, side + 48), WHITE)
        canvas.paste(sprite.resize((side, side), Image.NEAREST), offset)
        canvas = canvas.filter(ImageFilter.GaussianBlur(1.6))
        grain = Image.effect_noise(canvas.size, 7).convert("RGB")

        return ImageChops.add(canvas, grain, offset=-128)

    return painted

