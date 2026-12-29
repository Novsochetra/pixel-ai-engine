from pixelize.app.api import Refused
from pixelize.tiles.board import Board
from pixelize.tiles.cutting import settings_for
from pixelize.tiles.making import sheet_of
from pixelize.tiles.painted import words_of
from pixelize.tiles.polish.kept import FILE, put_back
from pixelize.tiles.polish.polisher import SHEET, Polisher, plain
from pixelize.tiles.records import TileSet

# The sheet as Pixelize made it, with no touch-up on it.
UNTOUCHED = "plain-pixels"


def save_polished(board: Board, tiles: TileSet, polisher: Polisher) -> None:
    for name in polisher.names():
        board.shelf.save_picture(tiles.number, name, polisher.picture(name))


def new_polisher(board: Board, tiles: TileSet, paintings: dict) -> Polisher:
    if board.shelf.png(tiles.number, UNTOUCHED) is None:
        board.shelf.save_picture(tiles.number, UNTOUCHED, board.shelf.picture(tiles.number, SHEET))

    _, cut = sheet_of(paintings, settings_for(set(paintings), tiles.settings))

    return Polisher(board.shelf.picture(tiles.number, UNTOUCHED), cut)


# The tiles were just made: their sheet is a new one, and what was touched up goes back on it where it fits.
def polish_again(board: Board, tiles: TileSet, paintings: dict) -> None:
    board.polishers.pop(tiles.number, None)
    board.shelf.save_picture(tiles.number, UNTOUCHED, board.shelf.picture(tiles.number, SHEET))
    tiles.edition += 1
    tiles.polished = tiles.unfit = 0
    if not board.shelf.path(tiles.number, FILE).is_file():
        return

    polisher = new_polisher(board, tiles, paintings)
    tiles.unfit = put_back(board, tiles, polisher)
    tiles.polished = len(polisher.touched())
    save_polished(board, tiles, polisher)
    board.polishers[tiles.number] = polisher


def is_as_saved(board: Board, tiles: TileSet, polisher: Polisher) -> bool:
    return all(plain(words_of(board.shelf.picture(tiles.number, name))) == plain(words_of(polisher.picture(name)))
               for name in polisher.names())


def polisher_of(board: Board, tiles: TileSet, paintings: dict) -> Polisher:
    if tiles.number not in board.polishers:
        polisher = new_polisher(board, tiles, paintings)
        put_back(board, tiles, polisher)
        if not is_as_saved(board, tiles, polisher):
            raise Refused(f"{tiles.name} was made by an older Pixelize. Make it again in More, Settings and paintings: "
                          "then its pixels can be changed.")

        board.polishers[tiles.number] = polisher

    return board.polishers[tiles.number]
