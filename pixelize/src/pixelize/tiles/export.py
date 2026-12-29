import json
from dataclasses import asdict

from pixelize.app.api import Refused
from pixelize.tiles.board import Board
from pixelize.tiles.making import FILES
from pixelize.tiles.records import READY, TileSet


def file_name(name: str) -> str:
    return "-".join("".join(letter if letter.isalnum() else " " for letter in name.lower()).split()) or "tiles"


# The files under the names the game gives them, and where the decor's pieces are and lie.
def exported(board: Board, tiles: TileSet) -> dict[str, bytes]:
    if tiles.state != READY:
        raise Refused(f"{tiles.name} is not ready yet.")

    name = file_name(tiles.name)
    found = {f"{part}-{name}.png": board.shelf.png(tiles.number, part) or b"" for part in tiles.made or FILES}
    if tiles.decor:
        facts = {"pieces": tiles.decor, "placed": [asdict(item) for item in tiles.placed]}
        found[f"decor-{name}.json"] = json.dumps(facts, indent=2).encode()

    return found
