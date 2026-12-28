from PIL import Image, ImageDraw

from scene_checker.book.fitting import Fit
from scene_checker.book.store import FIXED, Page, picture
from scene_checker.boxes import Box
from scene_checker.eyes.looks import Look
from scene_checker.pictures import cut

EDGE = 34
GAP = 24
HEAD = 20
TICK = 8
LABEL_GAP = 44
PAPER = (20, 20, 24)
INK = (240, 240, 245)
SPOT = (255, 61, 139)
CLEAR = (120, 120, 128)
EXAMPLE_ZOOM = 3


def enlarged(image: Image.Image, zoom: int) -> Image.Image:
    solid = Image.new("RGBA", image.size, CLEAR)
    solid.alpha_composite(image.convert("RGBA"))

    return solid.convert("RGB").resize((image.width * zoom, image.height * zoom), Image.NEAREST)


# The rulers show places in the world, so the agent reads off what goes into marks.json.
def with_rulers(image: Image.Image, box: Box, zoom: int) -> Image.Image:
    big = enlarged(image, zoom)
    canvas = Image.new("RGB", (big.width + 2 * EDGE, big.height + 2 * EDGE), PAPER)
    canvas.paste(big, (EDGE, EDGE))
    draw = ImageDraw.Draw(canvas)
    label = next(step for step in (8, 16, 32, 64, 128) if step * zoom >= LABEL_GAP)
    for x in range(-(-box.x // TICK) * TICK, box.right, TICK):
        at, long = EDGE + (x - box.x) * zoom, 9 if x % label == 0 else 4
        draw.line((at, EDGE - long, at, EDGE - 1), INK)
        draw.line((at, canvas.height - EDGE, at, canvas.height - EDGE + long), INK)
        if x % label == 0:
            draw.text((at - 8, 6), str(x), INK)
            draw.text((at - 8, canvas.height - 16), str(x), INK)

    for y in range(-(-box.y // TICK) * TICK, box.bottom, TICK):
        at, long = EDGE + (y - box.y) * zoom, 9 if y % label == 0 else 4
        draw.line((EDGE - long, at, EDGE - 1, at), INK)
        draw.line((canvas.width - EDGE, at, canvas.width - EDGE + long, at), INK)
        if y % label == 0:
            draw.text((2, at - 5), str(y), INK)
            draw.text((canvas.width - 24, at - 5), str(y), INK)

    return canvas


def side_by_side(pictures: list[tuple[str, Image.Image]]) -> Image.Image:
    width = sum(image.width for _, image in pictures) + GAP * (len(pictures) - 1)
    canvas = Image.new("RGB", (width, HEAD + max(image.height for _, image in pictures)), PAPER)
    draw = ImageDraw.Draw(canvas)
    left = 0
    for title, image in pictures:
        draw.text((left + 4, 4), title, INK)
        canvas.paste(image, (left, HEAD))
        left += image.width + GAP

    return canvas


# Side by side would be wider than an agent's tool shows without making it smaller.
def one_over_another(pictures: list[tuple[str, Image.Image]]) -> Image.Image:
    parts = [side_by_side([one]) for one in pictures]
    height = sum(part.height for part in parts) + GAP * (len(parts) - 1)
    canvas = Image.new("RGB", (max(part.width for part in parts), height), PAPER)
    top = 0
    for part in parts:
        canvas.paste(part, (0, top))
        top += part.height + GAP

    return canvas


def look_sheet(look: Look, good: Fit | None) -> Image.Image:
    scene = with_rulers(cut(look.shot, look.box), look.box, look.zoom)
    if good is None:
        return side_by_side([("THE SCENE. LOOK HERE.", scene)])

    shown = picture("good", good.page).crop((good.box.x, good.box.y, good.box.right, good.box.bottom))
    zoom = max(1, min(look.box.width * look.zoom // shown.width, look.box.height * look.zoom // shown.height))

    return one_over_another([("THE SCENE. LOOK HERE.", scene),
                             ("A GOOD PICTURE, only to compare. Do not mark it.", enlarged(shown, zoom))])


def example_sheet(page: Page) -> Image.Image:
    bad = enlarged(picture("bad", page), EXAMPLE_ZOOM)
    if page.spot:
        x, y, width, height = (value * EXAMPLE_ZOOM for value in page.spot)
        ImageDraw.Draw(bad).rectangle((x - 2, y - 2, x + width + 1, y + height + 1), outline=SPOT, width=2)

    fixed = picture("bad", page, FIXED)
    shown = [("BAD. The fault is in the box.", bad)]

    return side_by_side([*shown, ("THE SAME PLACE, FIXED", enlarged(fixed, EXAMPLE_ZOOM))] if fixed else shown)
