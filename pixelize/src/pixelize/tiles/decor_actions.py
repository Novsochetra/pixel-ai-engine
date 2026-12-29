from pixelize.app.api import Refused
from pixelize.app.asker import Asker
from pixelize.tiles.board import Board
from pixelize.tiles.decor import Placed
from pixelize.tiles.owners import own_set
from pixelize.tiles.records import TileSet
from pixelize.tiles.work import lay_room


def read_placed(tiles: TileSet, given: object) -> Placed:
    values = [given.get(name) for name in ("piece", "x", "y")] if isinstance(given, dict) else [None]
    if not all(isinstance(value, int) and not isinstance(value, bool) for value in values):
        raise Refused("Say which decor piece, and where its upper left corner goes: piece, x and y in room pixels.")

    piece, x, y = values
    if not 1 <= piece <= len(tiles.decor):
        raise Refused(f"There are {len(tiles.decor)} decor pieces, counted from 1.")

    return Placed(tiles.next_placed(), piece, max(x, 0), max(y, 0), bool(given.get("mirrored")))


# Lays one decor piece over the tiles, or takes one away by its number, or all of them.
def change_decor(board: Board, given: dict, asker: Asker) -> dict:
    tiles = own_set(board, given, asker)
    with board.work_on(tiles.number):
        if given.get("clear"):
            tiles.placed = []
        elif "remove" in given:
            tiles.placed = [item for item in tiles.placed if item.number != given["remove"]]
        else:
            tiles.placed = [*tiles.placed, read_placed(tiles, given.get("add"))]

        lay_room(board, tiles)

    return tiles.summary()
