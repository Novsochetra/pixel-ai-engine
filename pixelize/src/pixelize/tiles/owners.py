from dataclasses import dataclass

from pixelize.app.api import Refused
from pixelize.tiles.board import Board
from pixelize.tiles.records import YOU, TileSet


# Who asks: the user at the page, or an agent by its name.
@dataclass(frozen=True)
class Asker:
    agent: str
    is_user: bool


# An agent changes its own sets and the user's; the user changes any.
def own_set(board: Board, given: dict, asker: Asker) -> TileSet:
    tiles = board.find(given.get("set"))
    if not asker.is_user and tiles.agent not in (YOU, asker.agent):
        raise Refused(f"{tiles.name} belongs to {tiles.agent}. Make a set of your own.")

    return tiles
