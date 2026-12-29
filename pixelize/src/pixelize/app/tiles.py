import io
import zipfile
from urllib.parse import parse_qs

from pixelize.app.agents import number_in
from pixelize.app.api import Refused, read_object
from pixelize.app.asker import asker_of
from pixelize.tiles.actions import ACTIONS
from pixelize.tiles.asking import painting_words
from pixelize.tiles.board import Board
from pixelize.tiles.export import exported
from pixelize.tiles.records import TileSet

TILES = "/api/tiles"


def tiles_request(board: Board, action: str, body: bytes, site: str | None) -> dict:
    given = read_object(body)
    asker = asker_of(given, site)
    action = action.removeprefix("/")
    if action not in ACTIONS:
        raise Refused("Unknown request.")

    return ACTIONS[action](board, given, asker)


def zipped(board: Board, tiles: TileSet) -> bytes:
    body = io.BytesIO()
    with zipfile.ZipFile(body, "w") as folder:
        for name, file in exported(board, tiles).items():
            folder.writestr(name, file)

    return body.getvalue()


def text_in(query: str, name: str) -> str:
    return parse_qs(query).get(name, [""])[-1]


# The list of sets, the words to ask a painter with, one picture of a set, or its files in a zip.
def tiles_answer(board: Board, action: str, query: str) -> tuple[dict | bytes, str] | None:
    if not action:
        return board.wait(number_in(query, "seen")), "application/json"

    if action == "/words":
        return painting_words(text_in(query, "material"), text_in(query, "cover")), "application/json"

    tiles = board.sets.get(number_in(query, "set"))
    if tiles is None:
        return None

    if action == "/zip":
        return zipped(board, tiles), "application/zip"

    name = text_in(query, "name")
    png = board.shelf.png(tiles.number, name) if action == "/picture" and name.replace("-", "").isalpha() else None

    return (png, "image/png") if png else None
