from dataclasses import dataclass, field

from PIL import Image

from pixelize.tiles.room.pieces import CELLS
from pixelize.tiles.settings import GAME_TILE
from pixelize.tiles.shades import Colour

# The long runs of `mat-`: which row each piece is in, and where its side pieces begin.
RUNS = {"lip": 0, "t": 1, "b": 2, "capM": 3, "halfM": 4}
SIDES = {"l": 0, "r": 8}
SIDE_ROW, SIDE_CELLS = 5, 8
UPRIGHT = {"l", "r", "riserL", "riserR"}

Box = tuple[int, int, int, int]


# What one set looks like in the room: its four pictures and how the game shades it.
@dataclass(frozen=True)
class Wear:
    kit: Image.Image
    mat: Image.Image
    fill: Image.Image
    fringe: Image.Image
    shade: Colour
    back: Colour
    # As the game's kits have it: how dark deep ground gets, how pale a back wall, how deep a side is hollow.
    depth_most: float = 0.3
    back_share: float = 0.42
    hollow: int = 4
    # Grass or such, painted by itself: then `kit` and `mat` are bare, and `dressed` is the `mat` that wears it.
    cover: Image.Image | None = None
    dressed: Image.Image | None = None
    # Whole stones over the inner corners, which the game does not lay yet.
    corner: Image.Image | None = None

    @property
    def tile(self) -> int:
        return self.kit.width // 8

    @property
    def unit(self) -> int:
        return self.tile // GAME_TILE

    # Where in the cover's picture the piece is for ground that goes on to the left and to the right, or ends there.
    def cover_cell(self, goes_on: tuple[bool, bool], column: int) -> tuple[int, int]:
        ends = {(False, True): 0, (True, False): 1, (False, False): 2}
        if goes_on in ends:
            return ends[goes_on] * self.tile, 2 * self.tile

        return column % (self.cover.width // self.tile) * self.tile, 0

    # A piece's picture and its cell in it, by its place in the room: neighbours come from one painted run.
    def cell_of(self, piece: str, column: int, top: int) -> tuple[str, int, int]:
        if piece in RUNS:
            return "mat", column % (self.mat.width // self.tile), RUNS[piece]

        if piece in SIDES:
            return "mat", SIDES[piece] + (top // 2) % SIDE_CELLS, SIDE_ROW

        row, first, count = CELLS[piece]

        return "kit", first + (top // 2 if piece in UPRIGHT else column) % count, row


# Where a part of a picture was laid, so a fault in the picture can be shown in the room.
@dataclass(frozen=True)
class Laid:
    picture: str
    source: Box
    x: int
    y: int


@dataclass
class Sheet:
    wear: Wear
    image: Image.Image
    laid: list[Laid] = field(default_factory=list)

    def lay(self, picture: str, source: Box, x: int, y: int) -> None:
        part = getattr(self.wear, picture)
        # Pillow takes no place left of the sheet, so what falls outside is cut off first.
        cut = max(0, -x)
        source = (source[0] + cut, *source[1:])
        if source[0] < source[2] and source[1] < source[3] and x + cut < self.image.width and y < self.image.height:
            self.image.alpha_composite(part, (x + cut, y), source)
            self.laid.append(Laid(picture, source, x + cut, y))
