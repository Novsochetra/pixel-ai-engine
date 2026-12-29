from pixelize.app.api import Refused
from pixelize.app.asker import Asker
from pixelize.tiles.board import Board
from pixelize.tiles.records import YOU, TileSet


# An agent changes its own sets and the user's; the user changes any.
def own_set(board: Board, given: dict, asker: Asker) -> TileSet:
    tiles = board.find(given.get("set"))
    if not asker.is_user and tiles.agent not in (YOU, asker.agent):
        raise Refused(f"{tiles.name} belongs to {tiles.agent}. Make a set of your own.")

    return tiles
