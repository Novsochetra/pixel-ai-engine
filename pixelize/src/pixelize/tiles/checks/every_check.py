from pixelize.tiles.checks.broken import broken
from pixelize.tiles.checks.gaps import gaps
from pixelize.tiles.checks.pixels import pixels
from pixelize.tiles.checks.plastic import plastic
from pixelize.tiles.checks.repeats import repeats
from pixelize.tiles.checks.rulers import rulers
from pixelize.tiles.checks.scene import Scene
from pixelize.tiles.checks.slants import slants
from pixelize.tiles.checks.walk import walk
from pixelize.tiles.records import Mark
from pixelize.tiles.room.draw import Room
from pixelize.tiles.room.grid import Grid
from pixelize.tiles.room.wear import Wear
from pixelize.tiles.settings import Settings

CHECKS = (gaps, slants, broken, repeats, rulers, plastic, pixels, walk)


# What looks wrong, each at its spot. No score: the user looks at the spot and has the last word.
def marks_of(wear: Wear, room: Room, lines: list[str], settings: Settings) -> list[Mark]:
    scene = Scene(wear, room, Grid(lines), settings)

    return [mark for check in CHECKS for mark in check(scene)]
