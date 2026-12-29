import base64
import binascii
import time

from pixelize.app.agents import LONGEST_NAME, LONGEST_NOTE, words
from pixelize.app.api import Refused, read_picture
from pixelize.app.asker import Asker
from pixelize.tiles.board import Board
from pixelize.tiles.cutting import PAINTINGS, is_enough
from pixelize.tiles.decor_actions import change_decor
from pixelize.tiles.notes import add_note, answer_note
from pixelize.tiles.owners import own_set
from pixelize.tiles.polish.actions import polish
from pixelize.tiles.read_settings import changed_settings
from pixelize.tiles.records import YOU
from pixelize.tiles.room.edit import edited_room
from pixelize.tiles.settings import Settings
from pixelize.tiles.work import lay_room, make


def read_paintings(given: object) -> dict[str, tuple[str, bytes]]:
    if not isinstance(given, dict) or any(name not in PAINTINGS for name in given):
        raise Refused(f"The paintings are: {', '.join(PAINTINGS)}.")

    found = {}
    for name, painting in given.items():
        try:
            body = base64.b64decode(painting["png"], validate=True)
        except (TypeError, KeyError, binascii.Error):
            raise Refused("Send each painting in base64.") from None

        read_picture(body)
        found[name] = (words(painting.get("source"), LONGEST_NOTE), body)

    return found


def new_set(board: Board, given: dict, asker: Asker) -> dict:
    name, paintings = words(given.get("name"), LONGEST_NAME), read_paintings(given.get("paintings", {}))
    settings = changed_settings(Settings(), given.get("settings", {}))
    if not name or not is_enough(set(paintings)):
        raise Refused("A new set needs a name, and a pattern painting or both a wall and an edges painting.")

    tiles = board.add(name, YOU if asker.is_user else asker.agent)
    make(board, tiles, settings, paintings)

    return tiles.summary()


def change(board: Board, given: dict, asker: Asker) -> dict:
    tiles = own_set(board, given, asker)
    settings, paintings = changed_settings(tiles.settings, given.get("settings", {})), given.get("paintings", {})
    make(board, tiles, settings, read_paintings(paintings))

    return tiles.summary()


def change_room(board: Board, given: dict, asker: Asker) -> dict:
    tiles = own_set(board, given, asker)
    with board.work_on(tiles.number):
        tiles.room = edited_room(tiles.room, given)
        tiles.as_game = bool(given.get("as_game", tiles.as_game))
        lay_room(board, tiles)

    return tiles.summary()


def say_yes(board: Board, given: dict, asker: Asker) -> dict:
    if not asker.is_user:
        raise Refused("Only the user says yes, on the Tiles page.")

    tiles = board.find(given.get("set"))
    if given.get("drawn") != tiles.drawn:
        raise Refused("The tiles changed since you looked. Look again.")

    board.show(tiles, yes_at=time.time() if given.get("yes") else None)

    return tiles.summary()


def remove(board: Board, given: dict, asker: Asker) -> dict:
    board.remove(own_set(board, given, asker))

    return {}


ACTIONS = {"new": new_set, "change": change, "room": change_room, "decor": change_decor, "note": add_note,
           "answer": answer_note, "polish": polish, "yes": say_yes, "remove": remove}
