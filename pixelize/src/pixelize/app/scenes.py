from urllib.parse import parse_qs

from pixelize.app.agents import number_in
from pixelize.app.api import Refused, read_object
from pixelize.app.asker import asker_of
from pixelize.scenes.actions import ACTIONS
from pixelize.scenes.board import Board
from pixelize.scenes.draw import Box, Wanted, drawn
from pixelize.scenes.export import zipped
from pixelize.scenes.pictures import as_png
from pixelize.scenes.records import Scene

SCENES = "/api/scenes"
JSON, PNG = "application/json", "image/png"
MOST_PIXELS = 40_000_000


def scenes_request(board: Board, action: str, body: bytes, site: str | None) -> dict:
    given = read_object(body)
    asker = asker_of(given, site)
    action = action.removeprefix("/")
    if action not in ACTIONS:
        raise Refused("Unknown request.")

    return ACTIONS[action](board, given, asker)


def numbers_in(text: str) -> list[int]:
    return [int(part) for part in text.split(",") if part.lstrip("-").isdecimal()]


def box_in(fields: dict[str, str]) -> Box | None:
    box = numbers_in(fields.get("box", ""))
    if len(box) != 4 or box[0] >= box[2] or box[1] >= box[3]:
        return None

    return None if (box[2] - box[0]) * (box[3] - box[1]) > MOST_PIXELS else (box[0], box[1], box[2], box[3])


def screen_at(scene: Scene, left: int) -> Box:
    facts = scene.facts

    return left, facts["frame_y"], left + facts["frame_width"], facts["frame_y"] + facts["frame_height"]


# With scroll, the game's screen there and each layer where its speed has brought it.
def look(board: Board, number: int, fields: dict[str, str]) -> bytes | None:
    scene, scroll = board.find(number), next(iter(numbers_in(fields.get("scroll", ""))), None)
    box = box_in(fields) if scroll is None else screen_at(scene, scroll)
    if box is None:
        return None

    only = frozenset(numbers_in(fields["only"])) if "only" in fields else None
    wanted = Wanted(box, only, has_guides=fields.get("guides") != "0", has_frame=fields.get("frame") == "1",
                    scroll=scroll)

    return as_png(drawn(scene, wanted, board.shelf.look))


# The list of scenes, one whole scene, one of its pictures, a part of it drawn, or its files in a zip.
def scenes_answer(board: Board, action: str, query: str) -> tuple[dict | bytes, str] | None:
    if not action:
        return board.wait(number_in(query, "seen")), JSON

    number = number_in(query, "scene")
    if number not in board.scenes:
        return None

    fields = {name: values[-1] for name, values in parse_qs(query).items()}
    if action == "/one":
        return board.whole(number, fields.get("agent", "")), JSON

    if action == "/zip":
        return zipped(board, board.find(number)), "application/zip"

    pictures = {"/picture": lambda: board.shelf.png(number, fields.get("look", "")),
                "/look": lambda: look(board, number, fields)}
    png = pictures[action]() if action in pictures else None

    return (png, PNG) if png else None
