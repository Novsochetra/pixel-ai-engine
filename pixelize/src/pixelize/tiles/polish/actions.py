import re

from pixelize.app.agents import LONGEST_NAME, words
from pixelize.app.api import Refused
from pixelize.tiles.board import Board
from pixelize.tiles.owners import Asker, own_set
from pixelize.tiles.polish.kept import keep
from pixelize.tiles.polish.polisher import Polisher
from pixelize.tiles.polish.room import RoomNumbers, own_colours
from pixelize.tiles.polish.shaded import word_of
from pixelize.tiles.polish.work import polisher_of, save_polished
from pixelize.tiles.records import READY, ROOM, TileSet
from pixelize.tiles.shades import colour_of
from pixelize.tiles.work import lay_palette, lay_room, paintings_of, wear_in, worn_files

COLOUR = re.compile("#[0-9a-f]{6}")
CLEAR = "clear"
Drawn = list[tuple[int, int, int]]


def read_pixel(pixel: object) -> tuple[int, int, int]:
    try:
        x, y, colour = pixel
        word = 0 if colour == CLEAR else word_of(colour_of(COLOUR.fullmatch(colour)[0]))
    except (TypeError, ValueError):
        raise Refused('Send each pixel as [x, y, "#rrggbb"], or "clear" for its colour.') from None

    if not isinstance(x, int) or not isinstance(y, int):
        raise Refused("x and y are whole numbers.")

    return x, y, word


def read_pixels(given: object, size: tuple[int, int]) -> Drawn:
    if not isinstance(given, list):
        raise Refused("Send the list of pixels.")

    pixels = [read_pixel(pixel) for pixel in given]
    if any(not (0 <= x < size[0] and 0 <= y < size[1]) for x, y, _ in pixels):
        raise Refused(f"A pixel is outside the picture of {size[0]}x{size[1]}.")

    return pixels


def drawn_on_room(polisher: Polisher, room: RoomNumbers, pixels: Drawn) -> dict[int, int]:
    wide, own, found = room.room.ground.width, own_colours(polisher), {}
    for x, y, word in pixels:
        at = y * wide + x
        found[room.number_at(at)] = room.colour_for(at, word, own)

    return found


def drawn_on(board: Board, tiles: TileSet, polisher: Polisher, given: dict) -> dict[int, int]:
    name = given.get("picture")
    if name == ROOM:
        room = RoomNumbers(polisher, tiles, wear_in(board, tiles, tiles.as_game), worn_files(tiles, tiles.as_game))

        return drawn_on_room(polisher, room, read_pixels(given.get("pixels"), room.room.ground.size))

    if name not in polisher.names():
        raise Refused(f"The pictures to draw on are: {', '.join([ROOM, *polisher.names()])}.")

    numbers, size = polisher.numbers_of(name), polisher.size_of(name)

    return {numbers[y * size[0] + x]: word for x, y, word in read_pixels(given.get("pixels"), size)}


# The page draws for an agent too, and says for which one: then the set must be one the agent may change.
def who_draws(given: dict, asker: Asker) -> Asker:
    drawer = words(given.get("by"), LONGEST_NAME)

    return Asker(drawer, False) if asker.is_user and drawer else asker


def polish(board: Board, given: dict, asker: Asker) -> dict:
    tiles = own_set(board, given, who_draws(given, asker))
    with board.work_on(tiles.number):
        if tiles.state != READY or given.get("edition") != tiles.edition:
            raise Refused(f"{tiles.name} was made again since you looked. Look again.")

        polisher = polisher_of(board, tiles, paintings_of(board, tiles))
        changes = drawn_on(board, tiles, polisher, given)
        # Number 0 is the wall behind, water or air: no tile shows there.
        missed = changes.pop(0, None) is not None
        polisher.touch(changes)
        keep(board, tiles, polisher)
        save_polished(board, tiles, polisher)
        tiles.polished, tiles.yes_at = len(polisher.touched()), None
        lay_palette(board, tiles)
        lay_room(board, tiles)

    return {**tiles.summary(), "missed": missed}
