from collections.abc import Iterator

from PIL import Image

from scene_checker.boxes import Box, around
from scene_checker.checks.reason import CannotCheck
from scene_checker.marks import Mark, mark_on
from scene_checker.pictures import cut, shot_over
from scene_checker.scan import Scan

STEP = 16
PATH = (0, 8)
BEHIND = (-32, -6)
UNDER = (16, 40)
STANDS_OUT = 26
# A thin light edge shows the way too, but it must be clearer than a broad one.
EDGES = ((0, 2), (2, 4), (4, 6))
EDGE_STANDS_OUT = 40
SHORTEST = 96
BOTH = "The path has the same colours as what is behind it and under it. One cannot see where to walk."
ONLY_BEHIND = "The path has the same colours as what is behind it. One cannot see where to walk."


def points(line: list[tuple[int, int]]) -> Iterator[tuple[int, int]]:
    for (left, start), (right, end) in zip(line, line[1:], strict=False):
        if right < left:
            left, start, right, end = right, end, left, start

        for x in range(left, right - STEP + 1, STEP):
            yield x, round(start + (end - start) * (x - left) / (right - left))


def mean(picture: Image.Image, left: int, rows: tuple[int, int]) -> tuple[int, ...]:
    strip = picture.crop((left, rows[0], left + STEP, rows[1]))

    return strip.resize((1, 1), Image.BOX).getpixel((0, 0))


def distance(one: tuple[int, ...], other: tuple[int, ...]) -> float:
    return sum((first - second) ** 2 for first, second in zip(one, other, strict=True)) ** 0.5


def unclear(scan: Scan, x: int, y: int) -> str | None:
    height = UNDER[1] - BEHIND[0]
    box = Box(x, y + BEHIND[0], STEP, height)
    shot = shot_over(scan, box, scan.zone_at(box), ("plain", "full"))
    if shot is None:
        return None

    strip = cut(shot, box).convert("RGB")
    path, behind, under = (mean(strip, 0, (rows[0] - BEHIND[0], rows[1] - BEHIND[0]))
                           for rows in (PATH, BEHIND, UNDER))
    edges = [mean(strip, 0, (rows[0] - BEHIND[0], rows[1] - BEHIND[0])) for rows in EDGES]
    if distance(path, behind) >= STANDS_OUT or max(distance(edge, behind) for edge in edges) >= EDGE_STANDS_OUT:
        return None

    return BOTH if distance(path, under) < STANDS_OUT else ONLY_BEHIND


def find(scan: Scan) -> list[Mark]:
    if not scan.walk:
        raise CannotCheck("This needs the lines the hero walks on.")

    marks = []
    for line in scan.walk:
        run: list[tuple[Box, str]] = []
        for x, y in [*points(line), (None, None)]:
            words = None if x is None else unclear(scan, x, y)
            if words:
                run.append((Box(x, y - 8, STEP, 20), words))
                continue

            if len(run) * STEP >= SHORTEST:
                both = sum(said == BOTH for _, said in run) * 2 >= len(run)
                marks.append(mark_on(around(box for box, _ in run), "walk-line", BOTH if both else ONLY_BEHIND))
            run = []

    return marks
