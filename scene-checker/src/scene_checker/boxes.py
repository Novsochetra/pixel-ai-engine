from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True)
class Box:
    x: int
    y: int
    width: int
    height: int

    @property
    def right(self) -> int:
        return self.x + self.width

    @property
    def bottom(self) -> int:
        return self.y + self.height

    @property
    def area(self) -> int:
        return self.width * self.height

    def moved(self, x: int, y: int) -> "Box":
        return Box(self.x + x, self.y + y, self.width, self.height)

    def grown(self, by: int) -> "Box":
        return Box(self.x - by, self.y - by, self.width + 2 * by, self.height + 2 * by)


def from_edges(left: float, top: float, right: float, bottom: float) -> Box:
    return Box(round(left), round(top), round(right) - round(left), round(bottom) - round(top))


def shared_area(one: Box, other: Box) -> int:
    across = min(one.right, other.right) - max(one.x, other.x)
    down = min(one.bottom, other.bottom) - max(one.y, other.y)

    return max(0, across) * max(0, down)


def alike(one: Box, other: Box) -> float:
    shared = shared_area(one, other)

    return shared / ((one.area + other.area - shared) or 1)


def share_inside(inner: Box, outer: Box) -> float:
    return shared_area(inner, outer) / (inner.area or 1)


def around(boxes: Iterable[Box]) -> Box:
    boxes = list(boxes)

    return from_edges(min(box.x for box in boxes), min(box.y for box in boxes),
                      max(box.right for box in boxes), max(box.bottom for box in boxes))


def clusters(points: Iterable[tuple[int, int]], reach: int = 1) -> list[list[tuple[int, int]]]:
    left = set(points)
    near = [(x, y) for x in range(-reach, reach + 1) for y in range(-reach, reach + 1) if (x, y) != (0, 0)]
    found = []
    while left:
        group = [left.pop()]
        for x, y in group:
            touching = {(x + right, y + down) for right, down in near} & left
            left -= touching
            group.extend(touching)
        found.append(group)

    return found


def cell_boxes(cells: Iterable[tuple[int, int]], side: int) -> list[Box]:
    return [around(Box(column * side, row * side, side, side) for column, row in group) for group in clusters(cells)]


def joined(boxes: Iterable[Box], reach: int) -> list[Box]:
    waiting = list(boxes)
    done: list[Box] = []
    while waiting:
        box = waiting.pop()
        touching = [other for other in waiting if shared_area(box.grown(reach), other)]
        if not touching:
            done.append(box)
            continue

        waiting = [other for other in waiting if other not in touching]
        waiting.append(around([box, *touching]))

    return sorted(done, key=lambda box: (box.x, box.y))
