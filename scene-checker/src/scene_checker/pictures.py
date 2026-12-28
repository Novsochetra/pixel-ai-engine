from PIL import Image

from scene_checker.boxes import Box, shared_area
from scene_checker.scan import Scan, Shot

SEEN = ("full", "plain", "ground")
WIDEST = 192
HIGHEST = 144
AROUND = 24


# Far layers move slower than the camera, so two shots of one place differ. One shot is whole; a
# picture put together from two would show a seam that the game does not have.
def shot_over(scan: Scan, box: Box, zone: str, kinds: tuple[str, ...] = SEEN) -> Shot | None:
    shots = scan.best_shots(*kinds, zone_id=zone)
    best = max(shots, key=lambda shot: shared_area(shot.box, box), default=None)

    return best if best and shared_area(best.box, box) else None


def cut(shot: Shot, box: Box) -> Image.Image:
    left, top = box.x - shot.box.x, box.y - shot.box.y

    return shot.picture().crop((left, top, left + box.width, top + box.height))


def inside(box: Box, limit: Box) -> Box:
    width, height = min(box.width, limit.width), min(box.height, limit.height)

    return Box(max(limit.x, min(box.x, limit.right - width)), max(limit.y, min(box.y, limit.bottom - height)),
               width, height)


# The mark in the middle, with enough around it to see what it is.
def view_around(shot: Shot, box: Box) -> Box:
    width, height = max(WIDEST, box.width + 2 * AROUND), max(HIGHEST, box.height + 2 * AROUND)

    return inside(Box(box.x + (box.width - width) // 2, box.y + (box.height - height) // 2, width, height), shot.box)
