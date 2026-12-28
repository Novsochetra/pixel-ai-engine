from dataclasses import dataclass

from scene_checker.boxes import Box, shared_area
from scene_checker.scan import Scan, Shot

# A close-up shows a bit more than half the height of the screen.
SHARE = 0.6
# Wider close-ups are fewer and cost less, but agents then missed two of three known holes.
SHAPE = 4 / 3
STEP = 0.75
WIDEST_SHOWN = 768
LEAST_ZOOM = 3
# Shots of a moving camera lie over one another; a close-up mostly seen already is not cut again.
SEEN_ALREADY = 0.6
# A strip that is thinner than this still lies beside what other close-ups show.
COVERED = 0.95
GRID = 4


@dataclass(frozen=True)
class Look:
    name: str
    zone: str
    shot: Shot
    box: Box
    zoom: int


def places(start: int, length: int, size: int) -> list[int]:
    if size >= length:
        return [start]

    count = -(-(length - size) // round(size * STEP)) + 1

    return [start + round(at * (length - size) / (count - 1)) for at in range(count)]


def close_up_boxes(shot: Box) -> list[Box]:
    height = round(shot.height * SHARE)
    width = min(shot.width, round(height * SHAPE))

    return [Box(x, y, width, height) for y in places(shot.y, shot.height, height)
            for x in places(shot.x, shot.width, width)]


def share_seen(box: Box, seen: list[Box]) -> float:
    return max((shared_area(box, one) / box.area for one in seen), default=0)


# What all the others show together, or a strip between two of them is seen by nobody.
def share_covered(box: Box, seen: list[Box]) -> float:
    spots = [Box(x, y, 1, 1) for x in range(box.x, box.right, GRID) for y in range(box.y, box.bottom, GRID)]

    return sum(any(shared_area(spot, one) for one in seen) for spot in spots) / len(spots)


def close_ups(scan: Scan, zone: str) -> list[Look]:
    looks: list[Look] = []
    for shot in scan.best_shots("full", "plain", zone_id=zone):
        for box in close_up_boxes(shot.box):
            if share_covered(box, [look.box for look in looks]) >= COVERED:
                continue

            zoom = max(LEAST_ZOOM, WIDEST_SHOWN // box.width)
            looks.append(Look(f"{zone}-close-{len(looks) + 1:02}", zone, shot, box, zoom))

    return looks


def screens(scan: Scan, zone: str) -> list[Look]:
    looks: list[Look] = []
    for shot in scan.best_shots("full", "plain", zone_id=zone):
        width = min(shot.box.width, round(shot.box.height * 16 / 9))
        for x in places(shot.box.x, shot.box.width, width):
            box = Box(x, shot.box.y, width, shot.box.height)
            if share_seen(box, [look.box for look in looks]) < SEEN_ALREADY:
                zoom = max(1, 1152 // width)
                looks.append(Look(f"{zone}-screen-{len(looks) + 1:02}", zone, shot, box, zoom))

    return looks
