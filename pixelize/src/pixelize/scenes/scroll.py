import math
from collections.abc import Iterable
from dataclasses import dataclass

from pixelize.scenes.records import FARTHEST, LAYERS, SCROLL, Entity, Scene

Span = tuple[int, int]
EVERYWHERE = (-2 * FARTHEST, 2 * FARTHEST)


# Where the screen's left edge is while the scene scrolls, or None while it lies still.
@dataclass(frozen=True)
class Lay:
    starts: tuple[int, ...]
    width: int
    at: int | None = None


@dataclass(frozen=True)
class Place:
    x: int
    # Only this much of the scene, from left to right, shows the picture.
    span: Span


def has_own_way(row: Entity) -> bool:
    return row["speed"] != SCROLL["speed"] or bool(row["is_repeated"])


def starts_of(rows: Iterable[Entity]) -> tuple[int, ...]:
    return tuple(sorted({row["start"] for row in rows if has_own_way(row)}))


def lay_of(scene: Scene, at: int | None = None) -> Lay:
    return Lay(starts_of(scene.tables[LAYERS].values()), scene.facts["width"], at)


# A whole mission has a sky for each zone: one shows from its own start to the start of the next.
def stretch_of(row: Entity, starts: tuple[int, ...]) -> Span:
    at = starts.index(row["start"])

    return (starts[at] if at else EVERYWHERE[0]), (starts[at + 1] if at + 1 < len(starts) else EVERYWHERE[1])


# The game shifts a layer on the screen by the camera's way times its speed, and rounds that to whole pixels.
def scrolled(row: Entity, at: int) -> int:
    return at + math.floor(row["x"] - row["start"] - (at - row["start"]) * row["speed"] + 0.5)


def shown_place(row: Entity, lay: Lay) -> Place | None:
    if not has_own_way(row):
        return Place(row["x"], EVERYWHERE)

    low, high = stretch_of(row, lay.starts)
    if lay.at is not None and row["speed"] != SCROLL["speed"]:
        return Place(scrolled(row, lay.at), EVERYWHERE) if low <= lay.at < high else None

    return Place(row["x"], (max(low, 0), min(high, lay.width)) if row["is_repeated"] else EVERYWHERE)


# Every place a picture of this width shows at, in the scene's own pixels, as far as the span given reaches.
def places_of(row: Entity, width: int, span: Span, lay: Lay) -> list[Place]:
    place = shown_place(row, lay)
    if place is None:
        return []

    low, high = max(place.span[0], span[0]), min(place.span[1], span[1])
    if not row["is_repeated"]:
        return [Place(place.x, (low, high))] if max(place.x, low) < min(place.x + width, high) else []

    first = place.x + (low - place.x) // width * width

    return [Place(x, (low, high)) for x in range(first, high, width)]
