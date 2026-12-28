from PIL import Image, ImageChops

from scene_checker.boxes import Box

# The eight places round a pixel.
AROUND = [(x, y) for x in (-1, 0, 1) for y in (-1, 0, 1) if (x, y) != (0, 0)]


# The largest change of any colour channel, from each pixel to the next one across.
def steps_across(picture: Image.Image) -> Image.Image:
    rgb = picture.convert("RGB")
    width, height = rgb.size
    here, after = rgb.crop((0, 0, width - 1, height)), rgb.crop((1, 0, width, height))
    red, green, blue = ImageChops.difference(here, after).split()

    return ImageChops.lighter(ImageChops.lighter(red, green), blue)


def turned(picture: Image.Image) -> Image.Image:
    return picture.transpose(Image.Transpose.TRANSPOSE)


def cells(size: tuple[int, int], side: int) -> list[tuple[int, int, Box]]:
    width, height = size

    return [(column, row, Box(column * side, row * side, side, side))
            for row in range(max(1, height // side)) for column in range(max(1, width // side))]


def part(picture: Image.Image, box: Box) -> Image.Image:
    return picture.crop((box.x, box.y, min(box.right, picture.width), min(box.bottom, picture.height)))


def share_drawn(picture: Image.Image) -> float:
    return sum(picture.getchannel("A").histogram()[1:]) / (picture.width * picture.height)
