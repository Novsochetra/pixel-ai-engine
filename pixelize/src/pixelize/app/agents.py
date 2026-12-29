import base64
import binascii
import io
from urllib.parse import parse_qs

from PIL import Image, UnidentifiedImageError

from pixelize.app.api import Refused, read_object
from pixelize.app.board import Board, Picture, Report
from pixelize.report import STATES

LONGEST_NAME = 80
LONGEST_NOTE = 300


def words(value: object, most: int) -> str:
    return " ".join(value.split())[:most] if isinstance(value, str) else ""


def read_png(text: object) -> Picture | None:
    if text is None:
        return None

    try:
        png = base64.b64decode(text, validate=True)
        width, height = Image.open(io.BytesIO(png), formats=["PNG"]).size
    except (TypeError, binascii.Error, UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise Refused("Send the picture as a PNG in base64.") from None

    return Picture(png, width, height)


def read_report(body: bytes) -> Report:
    given = read_object(body)
    agent, art = words(given.get("agent"), LONGEST_NAME), words(given.get("art"), LONGEST_NAME)
    if not agent or not art:
        raise Refused("Say which agent it is and what art it makes.")

    state = given.get("state", "working")
    if state not in STATES:
        raise Refused(f"The state is one of: {', '.join(STATES)}.")

    return Report(agent, art, state, words(given.get("note"), LONGEST_NOTE), read_png(given.get("png")))


def number_in(query: str, name: str) -> int:
    text = parse_qs(query).get(name, ["0"])[-1]

    return int(text) if text.isdecimal() else 0


# The list of agents, or one art's picture.
def agents_answer(board: Board, action: str, query: str) -> tuple[dict | bytes, str] | None:
    if not action:
        return board.wait(number_in(query, "seen")), "application/json"

    png = board.picture(number_in(query, "art")) if action == "/picture" else None

    return (png, "image/png") if png else None


def take_report(board: Board, body: bytes) -> dict:
    board.report(read_report(body))

    return {}
