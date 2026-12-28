from dataclasses import dataclass, replace
from functools import lru_cache
from pathlib import Path

from PIL import Image

from scene_checker.boxes import Box


# Each check reads the same few pictures, so the last ones stay open. The time tells a new one apart.
@lru_cache(maxsize=48)
def read_picture(path: Path, _written: int) -> Image.Image:
    with Image.open(path) as image:
        return image.convert("RGBA")


@dataclass(frozen=True)
class Shot:
    path: Path
    zone: str
    box: Box
    kind: str
    # None means the game did not say, which is not the same as 0.
    finer: int | None = None

    def picture(self) -> Image.Image:
        return read_picture(self.path, self.path.stat().st_mtime_ns)


@dataclass(frozen=True)
class Thing:
    id: str
    name: str
    picture: str | None
    box: Box
    layer: str | None
    stands: str | None
    holds: str | None = None


# None means the game did not say, and an empty list means there are none.
@dataclass(frozen=True)
class Places:
    ground: list[tuple[Box, str]] | None = None
    walk: list[list[tuple[int, int]]] | None = None
    water: list[Box] | None = None
    things: list[Thing] | None = None


# A zone with places of its own (a ride in a lift) counts from its own corner, not the scene's.
@dataclass(frozen=True)
class Zone:
    id: str
    name: str
    box: Box
    own: Places | None = None


@dataclass
class Scan:
    folder: Path
    game: str
    scene: str
    zones: list[Zone]
    shots: list[Shot]
    view: str = "side"
    taken_at: str = ""
    tile: int | None = None
    ground: list[tuple[Box, str]] | None = None
    walk: list[list[tuple[int, int]]] | None = None
    water: list[Box] | None = None
    things: list[Thing] | None = None
    pictures: list[dict] | None = None
    # False when a game that gives pictures of only the ground has none here: a guess is not worth it.
    may_guess: bool = True

    # Zones can lie over one another (a ride in a lift), so a shot is known by its zone, not its place.
    def best_shots(self, *kinds: str, zone_id: str | None = None) -> list[Shot]:
        chosen = []
        for zone in self.zones:
            if zone_id not in (None, zone.id):
                continue

            of_zone = [shot for shot in self.shots if shot.zone == zone.id]
            kind = next((kind for kind in kinds if any(shot.kind == kind for shot in of_zone)), None)
            chosen += [shot for shot in of_zone if shot.kind == kind]

        return chosen

    def part(self, zones: list[Zone], **more) -> "Scan":
        ids = {zone.id for zone in zones}

        return replace(self, zones=zones, shots=[shot for shot in self.shots if shot.zone in ids], **more)

    # The scene first, then each zone with places of its own: no place of one means a thing in another.
    def spaces(self) -> list["Scan"]:
        shared = [zone for zone in self.zones if zone.own is None]
        told = None if self.pictures is None else []
        may_guess = all(shot.kind != "ground" for shot in self.shots)
        rides = [self.part([zone], pictures=told, may_guess=may_guess, **vars(zone.own))
                 for zone in self.zones if zone.own]

        return [*([self.part(shared)] if shared else []), *rides]

    # None is the scene's own space, so a zone that is gone leaves its marks with the scene.
    def own_space(self, zone_id: str) -> str | None:
        return next((zone.id for zone in self.zones if zone.own and zone.id == zone_id), None)

    def space_of(self, zone_id: str) -> "Scan":
        own = self.own_space(zone_id)
        spaces = self.spaces()

        return next((space for space in spaces if own in [zone.id for zone in space.zones]), spaces[0])

    def zone_at(self, box: Box) -> str:
        middle = Box(box.x + box.width // 2, box.y + box.height // 2, 1, 1)

        def away(zone: Zone) -> int:
            across = max(zone.box.x - middle.x, 0, middle.x - zone.box.right)
            down = max(zone.box.y - middle.y, 0, middle.y - zone.box.bottom)

            return across + down

        return min([zone for zone in self.zones if zone.own is None] or self.zones, key=away).id
