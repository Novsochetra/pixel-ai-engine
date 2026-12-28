from PIL import Image, ImageChops, ImageFilter

from scene_checker.boxes import Box, around, clusters, share_inside
from scene_checker.checks.reason import CannotCheck
from scene_checker.marks import Mark, mark_on
from scene_checker.scan import Scan, Shot

# Art may stop a little short of the edge of its block: rough rock, blades of grass.
ROUGH_EDGE = 4
CLEAR = 16
SMALLEST = 12
WAYS = ((1, 0), (-1, 0), (0, 1), (0, -1))
WORDS = "One can see through the ground here. The pieces of the wall do not meet."


# How far it is from here to the ground's art, or None when the solid block ends first.
def art_from(place: tuple[int, int], way: tuple[int, int], blocks: Image.Image, clear: Image.Image) -> int | None:
    (x, y), steps = place, 0
    while 0 <= x < clear.width and 0 <= y < clear.height and blocks.getpixel((x, y)):
        if not clear.getpixel((x, y)):
            return steps

        x, y, steps = x + way[0], y + way[1], steps + 1

    return None


# The middle of a bent hole can lie on the art, so this takes the clear place nearest to it.
def middle_of(places: list[tuple[int, int]], hole: Box) -> tuple[int, int]:
    x, y = hole.x + hole.width // 2, hole.y + hole.height // 2

    return min(places, key=lambda place: abs(place[0] - x) + abs(place[1] - y))


# A ragged rim beside an opening has dents too. A hole has art all round it, and a slot is deeper
# than its mouth is wide.
def is_hole(middle: tuple[int, int], hole: Box, blocks: Image.Image, clear: Image.Image) -> bool:
    right, left, down, up = (art_from(middle, way, blocks, clear) for way in WAYS)
    across = None not in (left, right) and left + right <= hole.height
    along = None not in (up, down) and up + down <= hole.width

    return across or along or None not in (left, right, up, down)


def block_mask(scan: Scan, shot: Shot, margin: int = 0) -> Image.Image:
    mask = Image.new("L", (shot.box.width + 2 * margin, shot.box.height + 2 * margin))
    for block, _ in scan.ground or []:
        x, y = block.x - shot.box.x + margin, block.y - shot.box.y + margin
        mask.paste(255, (x, y, x + block.width, y + block.height))

    return mask


def inner_mask(scan: Scan, shot: Shot) -> Image.Image:
    # The margin shows if a block ends at the edge of the picture or goes on past it.
    margin = 2 * ROUGH_EDGE
    inner = block_mask(scan, shot, margin).filter(ImageFilter.MinFilter(2 * ROUGH_EDGE + 1))
    inner = inner.crop((margin, margin, margin + shot.box.width, margin + shot.box.height))
    for pool in scan.water or []:
        x, y = pool.x - shot.box.x, pool.y - shot.box.y
        inner.paste(0, (x, y, x + pool.width, y + pool.height))

    return inner


def holes(scan: Scan, shot: Shot) -> list[Box]:
    blocks = block_mask(scan, shot)
    clear = shot.picture().getchannel("A").point(lambda value: 255 if value < CLEAR else 0)
    see_through = ImageChops.darker(inner_mask(scan, shot), clear)
    width = see_through.width
    places = [(at % width, at // width) for at, value in enumerate(see_through.tobytes()) if value]

    groups = [group for group in map(list, clusters(places)) if len(group) >= SMALLEST]
    found = [(group, around(Box(x, y, 1, 1) for x, y in group)) for group in groups]

    return [hole for group, hole in found if is_hole(middle_of(group, hole), hole, blocks, clear)]


def is_hidden(scan: Scan, box: Box) -> bool:
    return any(thing.layer in ("middle", "front") and share_inside(box, thing.box) == 1 for thing in scan.things or [])


def find(scan: Scan) -> list[Mark]:
    shots = scan.best_shots("ground")
    if not scan.ground or not shots:
        raise CannotCheck("This needs the solid blocks and a picture of only the ground.")

    found = [(box.moved(shot.box.x, shot.box.y), shot.zone) for shot in shots
             for box in holes(scan, shot)]

    return [mark_on(box.grown(2), "gap", WORDS, sure="high", zone=zone) for box, zone in found
            if not is_hidden(scan, box)]
