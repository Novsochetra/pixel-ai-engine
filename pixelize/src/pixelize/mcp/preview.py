from PIL import Image, ImageChops, ImageDraw

Box = tuple[int, int, int, int]

LONGEST_SIDE = 768
LARGEST_ZOOM = 24
MARGIN = 28
GAP = 16
LABEL_GAP = 32
STEPS = (1, 2, 4, 8, 16, 32, 64, 128, 256, 512)
PAPER = (24, 24, 28)
INK = (235, 235, 240)
CHECKS = ((118, 118, 124), (132, 132, 138))
REPEATS = 3
AROUND_CHANGE = 6
# When a change covers this share of the picture, its close-up already shows the whole.
MOST_OF_IT = 0.6


def changed_pixels(before: Image.Image, after: Image.Image) -> tuple[int, Box | None]:
    # Every channel counts: a pixel made clear can keep its colour and change only its alpha.
    channels = ImageChops.difference(before, after).split()
    most = channels[0]
    for channel in channels[1:]:
        most = ImageChops.lighter(most, channel)

    return sum(most.histogram()[1:]), most.getbbox()


def around(box: Box, size: tuple[int, int]) -> Box:
    left, top, right, bottom = box

    return (max(0, left - AROUND_CHANGE), max(0, top - AROUND_CHANGE),
            min(size[0], right + AROUND_CHANGE), min(size[1], bottom + AROUND_CHANGE))


def zoom_for(box: Box, room: int = LONGEST_SIDE) -> int:
    return max(1, min(LARGEST_ZOOM, room // max(box[2] - box[0], box[3] - box[1])))


def checkerboard(size: tuple[int, int], zoom: int) -> Image.Image:
    # Never the size of a pixel, so a clear area does not look like a drawn pattern.
    side = max(8, zoom // 2)
    small = Image.new("RGB", (size[0] // side + 1, size[1] // side + 1))
    small.putdata([CHECKS[(x + y) % 2] for y in range(small.height) for x in range(small.width)])

    return small.resize((small.width * side, small.height * side), Image.NEAREST).crop((0, 0, *size))


def rulers(canvas: Image.Image, box: Box, zoom: int) -> None:
    draw = ImageDraw.Draw(canvas)
    step = next((step for step in STEPS if step * zoom >= LABEL_GAP), STEPS[-1])
    for x in range(-(-box[0] // step) * step, box[2], step):
        at = MARGIN + (x - box[0]) * zoom
        draw.line((at, MARGIN - 6, at, MARGIN - 1), INK)
        draw.text((at + 1, MARGIN - 20), str(x), INK)

    for y in range(-(-box[1] // step) * step, box[3], step):
        at = MARGIN + (y - box[1]) * zoom
        draw.line((MARGIN - 6, at, MARGIN - 1, at), INK)
        draw.text((2, at), str(y), INK)


# The rulers show where the part lies in the whole.
def with_rulers(part: Image.Image, box: Box, zoom: int) -> Image.Image:
    size = (part.width * zoom, part.height * zoom)
    big = part.resize(size, Image.NEAREST)
    shown = checkerboard(size, zoom)
    shown.paste(big, (0, 0), big)

    canvas = Image.new("RGB", (size[0] + MARGIN, size[1] + MARGIN), PAPER)
    canvas.paste(shown, (MARGIN, MARGIN))
    rulers(canvas, box, zoom)

    return canvas


def close_up(image: Image.Image, box: Box, zoom: int) -> Image.Image:
    return with_rulers(image.crop(box), box, zoom)


def beside(before: Image.Image, after: Image.Image) -> Image.Image:
    canvas = Image.new("RGB", (before.width + GAP + after.width, before.height + 18), PAPER)
    draw = ImageDraw.Draw(canvas)
    for left, title, picture in ((0, "BEFORE", before), (before.width + GAP, "AFTER", after)):
        draw.text((left + MARGIN, 3), title, INK)
        canvas.paste(picture, (left, 18))

    return canvas


def repeated(tile: Image.Image) -> Image.Image:
    canvas = Image.new("RGBA", (tile.width * REPEATS, tile.height * REPEATS))
    for y in range(0, canvas.height, tile.height):
        for x in range(0, canvas.width, tile.width):
            canvas.paste(tile, (x, y))

    return canvas


def whole_box(image: Image.Image) -> Box:
    return (0, 0, *image.size)


def previews(before: Image.Image, after: Image.Image) -> list[Image.Image]:
    whole = whole_box(after)
    if before.size != after.size:
        return [close_up(after, whole, zoom_for(whole))]

    _, box = changed_pixels(before, after)
    if box is None:
        return [close_up(after, whole, zoom_for(whole))]

    near = around(box, after.size)
    pair = beside(*(close_up(image, near, zoom_for(near)) for image in (before, after)))
    share = (near[2] - near[0]) * (near[3] - near[1]) / (after.width * after.height)

    return [pair] if share >= MOST_OF_IT else [pair, close_up(after, whole, zoom_for(whole))]
