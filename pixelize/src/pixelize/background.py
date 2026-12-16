from collections import Counter, deque

from PIL import Image

CLEAR = (0, 0, 0, 0)
# How far, in RGB, a colour may be from the border colour and still count as background:
# generated backgrounds are never one flat colour, they drift and carry noise.
BACKGROUND_DISTANCE = 48


def border_color(image: Image.Image) -> tuple:
    width, height = image.size
    edge = [(x, 0) for x in range(width)] + [(x, height - 1) for x in range(width)]
    edge += [(0, y) for y in range(height)] + [(width - 1, y) for y in range(height)]

    return Counter(image.getpixel(point) for point in edge).most_common(1)[0][0]


def near(color: tuple, background: tuple) -> bool:
    return sum((a - b) ** 2 for a, b in zip(color[:3], background[:3], strict=True)) <= BACKGROUND_DISTANCE**2


def clear_background(image: Image.Image) -> Image.Image:
    # Only background that reaches the border goes: the same colour inside the character
    # (a white shirt on a white background) stays.
    image = image.copy()
    background = border_color(image)
    width, height = image.size

    queue = deque((x, y) for x in range(width) for y in (0, height - 1))
    queue.extend((x, y) for x in (0, width - 1) for y in range(height))
    seen = set()

    while queue:
        point = queue.popleft()
        if point in seen or not (0 <= point[0] < width and 0 <= point[1] < height):
            continue

        seen.add(point)
        if not near(image.getpixel(point), background):
            continue

        image.putpixel(point, CLEAR)
        x, y = point
        queue.extend(((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))

    return image
