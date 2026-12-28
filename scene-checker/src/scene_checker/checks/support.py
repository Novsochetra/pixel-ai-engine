from scene_checker.boxes import Box, shared_area
from scene_checker.scan import Scan, Thing

# A picture often has a clear row or two under the feet, and feet sink a little into grass.
REACH = 6


def spans_share(box: Box, others: list[Box]) -> float:
    spans = sorted((max(box.x, one.x), min(box.right, one.right)) for one in others if shared_area(box, one))
    covered, at = 0, box.x
    for left, right in spans:
        covered += max(0, right - max(left, at))
        at = max(at, right)

    return covered / (box.width or 1)


def line_boxes(scan: Scan) -> list[Box]:
    return [Box(min(x, next_x), min(y, next_y), max(1, abs(next_x - x)), max(1, abs(next_y - y)))
            for line in scan.walk or [] for (x, y), (next_x, next_y) in zip(line, line[1:], strict=False)]


def blocks(scan: Scan) -> list[Box]:
    return [block for block, _ in scan.ground or []]


def others(scan: Scan, thing: Thing) -> list[Box]:
    return [one.box for one in scan.things or [] if one.id != thing.id and one.layer != "far"]


def under(box: Box) -> Box:
    return Box(box.x, box.bottom - REACH, box.width, 2 * REACH)


def over(box: Box) -> Box:
    return Box(box.x, box.y - REACH, box.width, 2 * REACH)
