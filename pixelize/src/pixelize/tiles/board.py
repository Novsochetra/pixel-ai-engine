import time
from collections.abc import Callable
from threading import Condition, RLock

from pixelize.app.api import Refused
from pixelize.own_palettes import OwnPalettes
from pixelize.tiles.records import TileSet
from pixelize.tiles.shelf import Shelf

PAGE_WAIT = 25.0


# Every set, as it is now. The page waits here for the next change, so it shows each step as it happens.
class Board:
    def __init__(self, shelf: Shelf, tell: Callable[[TileSet], None], own: OwnPalettes) -> None:
        self.changed = Condition()
        self.shelf, self.tell, self.own = shelf, tell, own
        self.sets = {tiles.number: tiles for tiles in shelf.load()}
        self.works: dict[int, RLock] = {}
        # What polishing knows about a set, kept as it takes a moment to work out.
        self.polishers: dict[int, object] = {}
        # A page open since before a restart must not meet the number it already has.
        self.version = round(time.time() * 1000)

    def add(self, name: str, agent: str) -> TileSet:
        with self.changed:
            tiles = TileSet(max(self.sets, default=0) + 1, name, agent)
            self.sets[tiles.number] = tiles

            return tiles

    def find(self, number: object) -> TileSet:
        if number not in self.sets:
            raise Refused("There is no such tile set. List them first.")

        return self.sets[number]

    # One change at a time for each set.
    def work_on(self, number: int) -> RLock:
        with self.changed:
            return self.works.setdefault(number, RLock())

    def show(self, tiles: TileSet, **news: object) -> None:
        with self.changed:
            for name, value in news.items():
                setattr(tiles, name, value)

            tiles.changed = time.time()
            self.shelf.save(tiles)
            self.version += 1
            self.changed.notify_all()

        self.tell(tiles)

    def remove(self, tiles: TileSet) -> None:
        with self.changed:
            self.sets.pop(tiles.number, None)
            self.polishers.pop(tiles.number, None)
            self.shelf.remove(tiles.number)
            self.version += 1
            self.changed.notify_all()

    def wait(self, seen: int, wait: float = PAGE_WAIT) -> dict:
        with self.changed:
            self.changed.wait_for(lambda: self.version != seen, wait)

            return {"version": self.version, "sets": [tiles.summary() for tiles in self.sets.values()]}
