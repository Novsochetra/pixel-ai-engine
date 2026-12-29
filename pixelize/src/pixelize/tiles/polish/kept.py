import json
from zlib import crc32

from pixelize.tiles.board import Board
from pixelize.tiles.polish.polisher import Polisher
from pixelize.tiles.records import TileSet

FILE = "polish.json"


# The same sheet, cut in the same way: only then a place of its own is still the same place.
def key_of(polisher: Polisher) -> str:
    return f"{crc32(polisher.sheet.tobytes() + repr(polisher.cut).encode()):08x}"


def read_kept(board: Board, tiles: TileSet) -> dict:
    path = board.shelf.path(tiles.number, FILE)

    return json.loads(path.read_bytes()) if path.is_file() else {"last": "", "sheets": {}}


# Each touch-up with what was there before it. Those of a sheet from before stay, for settings that come back.
def keep(board: Board, tiles: TileSet, polisher: Polisher) -> None:
    kept, key = read_kept(board, tiles), key_of(polisher)
    touched = [[number, polisher.raw[number], word] for number, word in polisher.touched().items()]
    kept["sheets"][key] = {"size": polisher.size, "touched": touched}
    kept["last"] = key
    board.shelf.save_file(tiles.number, FILE, json.dumps(kept).encode())


# Puts the kept touch-ups back on, and says how many no longer fit. On another sheet one fits where the very pixel
# it changed is still there.
def put_back(board: Board, tiles: TileSet, polisher: Polisher) -> int:
    kept, key = read_kept(board, tiles), key_of(polisher)
    known = kept["sheets"].get(key)
    last = known or kept["sheets"].get(kept["last"])
    if not last:
        return 0

    touched = last["touched"]
    if not known:
        end = len(polisher.sheet) if tuple(last["size"]) == polisher.size else 0
        touched = [touch for touch in touched if touch[0] <= end and polisher.raw[touch[0]] == touch[1]]

    polisher.touch({number: word for number, _, word in touched})

    return len(last["touched"]) - len(touched)
