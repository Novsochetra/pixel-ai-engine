from collections.abc import Iterator
from dataclasses import dataclass

from PIL import Image

from scene_checker.boxes import Box
from scene_checker.checks.pixel_grid import first_edge, sizes, usual
from scene_checker.checks.pixels import turned
from scene_checker.scan import Scan


# A shot at the size its art was drawn in: many games show each drawn pixel as 2x2 on the screen,
# and a check for single pixels or thin lines must count the drawn ones.
@dataclass(frozen=True)
class Art:
    picture: Image.Image
    kind: str
    zone: str
    size: int
    left: int
    top: int

    def world(self, box: Box) -> Box:
        return Box(self.left + box.x * self.size, self.top + box.y * self.size,
                   box.width * self.size, box.height * self.size)


def at_own_size(picture: Image.Image) -> tuple[Image.Image, int, int, int]:
    normal = usual(sizes(picture))
    size = int(normal)
    if size == 1 or size != normal:
        return picture, 1, 0, 0

    left, top = first_edge(picture, size), first_edge(turned(picture), size)
    wide, high = (picture.width - left) // size, (picture.height - top) // size
    whole = picture.crop((left, top, left + wide * size, top + high * size))

    return whole.resize((wide, high), Image.NEAREST), size, left, top


def art_in(scan: Scan, *kinds: str) -> Iterator[Art]:
    for shot in scan.best_shots(*kinds):
        picture, size, left, top = at_own_size(shot.picture())
        yield Art(picture, shot.kind, shot.zone, size, shot.box.x + left, shot.box.y + top)
