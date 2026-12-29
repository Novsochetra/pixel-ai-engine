import io
import zipfile
from urllib.parse import parse_qs

from pixelize.app.agents import LONGEST_NAME, number_in, words
from pixelize.app.api import Refused, read_object
from pixelize.tiles.actions import ACTIONS, Asker
from pixelize.tiles.asking import painting_words
from pixelize.tiles.board import Board
from pixelize.tiles.export import exported
from pixelize.tiles.records import TileSet

TILES = "/api/tiles"
FROM_PAGE = "same-origin"


def tiles_request(board: Board, action: str, body: bytes, site: str | None) -> dict:
    given = read_object(body)
    # A browser says itself where a request comes from; a script on the page cannot, and an agent's tools do not.
    asker = Asker(words(given.get("agent"), LONGEST_NAME), site == FROM_PAGE)
    action = action.removeprefix("/")
    if action not in ACTIONS:
        raise Refused("Unknown request.")

    if not asker.is_user and not asker.agent:
        raise Refused("Say which agent it is.")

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
