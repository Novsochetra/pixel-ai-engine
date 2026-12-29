import io

from PIL import Image

from pixelize.app.api import Refused
from pixelize.tiles.board import Board
from pixelize.tiles.checks.cuts import painting_marks
from pixelize.tiles.checks.every_check import marks_of
from pixelize.tiles.cutting import settings_for
from pixelize.tiles.decor import decor_boxes, lay_decor
from pixelize.tiles.making import EXTRA_FILES, FILES, make_steps, wear_of
from pixelize.tiles.polish.work import polish_again
from pixelize.tiles.records import MAKING, READY, ROOM, STEPS, STUCK, TileSet
from pixelize.tiles.room.draw import draw_room
from pixelize.tiles.room.grid import BARE, GROUND
from pixelize.tiles.room.sample import sample
from pixelize.tiles.room.wear import Wear
from pixelize.tiles.settings import Settings


def step(name: str) -> int:
    return STEPS.index(name) + 1


def paintings_of(board: Board, tiles: TileSet) -> dict[str, Image.Image]:
    kept = board.shelf.names(tiles.number, "painting-")

    return {name.removeprefix("painting-"): board.shelf.picture(tiles.number, name) for name in kept}


def keep_paintings(board: Board, tiles: TileSet, given: dict[str, tuple[str, bytes]]) -> None:
    for name, (source, body) in given.items():
        png = io.BytesIO()
        Image.open(io.BytesIO(body)).convert("RGBA").save(png, "PNG")
        board.shelf.save_file(tiles.number, f"painting-{name}.png", png.getvalue())
        tiles.sources[name] = source


def show_pictures(board: Board, tiles: TileSet, done: str, pictures: dict[str, Image.Image]) -> None:
    for name, picture in pictures.items():
        board.shelf.save_picture(tiles.number, name, picture)

    board.show(tiles, steps_done=step(done), drawn=tiles.drawn + 1)


def worn_files(tiles: TileSet, is_plain: bool = False) -> list[str]:
    return [*FILES, *(name for name in EXTRA_FILES if name in tiles.made and not is_plain)]


def wear_in(board: Board, tiles: TileSet, is_plain: bool = False) -> Wear:
    kept = worn_files(tiles, is_plain)

    return wear_of({name: board.shelf.picture(tiles.number, name) for name in kept}, tiles.settings)


def with_decor(board: Board, tiles: TileSet, room: Image.Image) -> Image.Image:
    if not tiles.placed:
        return room

    return lay_decor(room, board.shelf.picture(tiles.number, "decor"), tiles.decor, tiles.placed)


# The blocks one paints with, as pictures.
def lay_palette(board: Board, tiles: TileSet) -> None:
    wear, number = wear_in(board, tiles), tiles.number
    board.shelf.save_picture(number, "block", sample(wear, GROUND))
    if wear.cover:
        board.shelf.save_picture(number, "bareblock", sample(wear, BARE))


# Draws the room and shows it at once, then looks for what is wrong in it.
def lay_room(board: Board, tiles: TileSet) -> None:
    wear = wear_in(board, tiles, tiles.as_game)
    room = draw_room(wear, tiles.room)
    show_pictures(board, tiles, "room", {"room": with_decor(board, tiles, room.image)})
    marks = marks_of(wear, room, tiles.room, settings_for(set(tiles.sources), tiles.settings))
    before = [mark for mark in tiles.marks if mark.step != ROOM]
    board.show(tiles, state=READY, steps_done=step("marks"), marks=[*before, *marks])


def make(board: Board, tiles: TileSet, settings: Settings, given: dict[str, tuple[str, bytes]]) -> None:
    with board.work_on(tiles.number):
        keep_paintings(board, tiles, given)
        board.show(tiles, settings=settings, state=MAKING, problem="", steps_done=step("paintings"), marks=[],
                   yes_at=None, drawn=tiles.drawn + 1)
        paintings = paintings_of(board, tiles)
        settings = settings_for(set(paintings), settings)
        try:
            tiles.marks = painting_marks(paintings)
            steps = make_steps(paintings, settings)
            for done, (pictures, marks) in zip(("pieces", "pixels", "tiles"), steps, strict=True):
                tiles.marks = [*tiles.marks, *marks]
                tiles.made = list(pictures) if done == "tiles" else tiles.made
                show_pictures(board, tiles, done, pictures)

            tiles.decor = decor_boxes(pictures["decor"]) if "decor" in tiles.made else []
            polish_again(board, tiles, paintings)
            lay_palette(board, tiles)
            lay_room(board, tiles)
        except Refused as refused:
            board.show(tiles, state=STUCK, problem=str(refused))
            raise
        except Exception as error:
            board.show(tiles, state=STUCK, problem=f"It stopped: {error}")
            raise
