import time

from pixelize.app.agents import LONGEST_NOTE, words
from pixelize.app.api import Refused
from pixelize.app.asker import Asker
from pixelize.tiles.board import Board
from pixelize.tiles.owners import own_set
from pixelize.tiles.records import ROOM, STEPS, Note, TileSet


def read_box(value: object) -> tuple[int, int, int, int]:
    if not isinstance(value, list) or len(value) != 4 or not all(isinstance(edge, int) for edge in value):
        raise Refused("Say where: [left, top, right, bottom] in the picture's pixels.")

    return tuple(value)


# Which step and which of its pictures a note is about; the room, unless it says so.
def read_place(board: Board, tiles: TileSet, given: dict) -> tuple[str, str]:
    step, picture = given.get("step", ROOM), given.get("picture", ROOM)
    if step not in STEPS or picture not in board.shelf.names(tiles.number, ""):
        raise Refused("That step has no such picture.")

    return step, picture


def add_note(board: Board, given: dict, asker: Asker) -> dict:
    tiles, text = own_set(board, given, asker), words(given.get("words"), LONGEST_NOTE)
    note = Note(tiles.next_note(), text or "Look here", read_box(given.get("box")), time.time())
    note.step, note.picture = read_place(board, tiles, given)
    board.show(tiles, notes=[*tiles.notes, note])

    return tiles.summary()


def answer_note(board: Board, given: dict, asker: Asker) -> dict:
    tiles = own_set(board, given, asker)
    note = next((note for note in tiles.notes if note.number == given.get("note")), None)
    if note is None:
        raise Refused("There is no such note.")

    if given.get("remove"):
        if not asker.is_user:
            raise Refused("Only the user takes a note away. Answer it.")

        board.show(tiles, notes=[other for other in tiles.notes if other is not note])
    else:
        note.answer, note.is_done = words(given.get("answer"), LONGEST_NOTE), bool(given.get("done", True))
        board.show(tiles)

    return tiles.summary()
