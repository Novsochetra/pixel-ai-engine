from dataclasses import dataclass

from pixelize.tiles.records import Box, Mark
from pixelize.tiles.room.draw import Room
from pixelize.tiles.room.grid import Grid
from pixelize.tiles.room.wear import Laid, Wear
from pixelize.tiles.settings import Settings

# A ring close around a fault would cover it.
MARGIN = 3


@dataclass(frozen=True)
class Scene:
    wear: Wear
    room: Room
    grid: Grid
    settings: Settings

    @property
    def unit(self) -> int:
        return self.settings.unit

    @property
    def tile(self) -> int:
        return self.settings.tile

    # A dark middle is calm on purpose, so what counts as lively there is less.
    @property
    def liveliness(self) -> float:
        return 1 - self.settings.middle_dark

    def mark(self, check: str, words: str, box: Box) -> Mark:
        margin, (width, height) = MARGIN * self.unit, self.room.image.size
        left, top, right, bottom = box

        return Mark(check, words, (max(left - margin, 0), max(top - margin, 0), min(right + margin, width),
                                   min(bottom + margin, height)))

    # Marks a fault of one of the set's pictures where the room shows it, or nowhere when no block wears it.
    def mark_of(self, check: str, words: str, picture: str, box: Box) -> Mark:
        middle = (box[0] + box[2]) // 2, (box[1] + box[3]) // 2
        laid = next((part for part in self.room.laid if part.picture == picture and holds(part, *middle)), None)
        if laid is None:
            return Mark(check, words)

        across, down = laid.x - laid.source[0], laid.y - laid.source[1]

        return self.mark(check, words, (box[0] + across, box[1] + down, box[2] + across, box[3] + down))


def holds(part: Laid, x: int, y: int) -> bool:
    left, top, right, bottom = part.source

    return left <= x < right and top <= y < bottom
