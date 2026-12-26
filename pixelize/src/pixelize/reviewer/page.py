from pathlib import Path
from urllib.parse import parse_qs

from pixelize.app.agents import words
from pixelize.app.api import read_picture
from pixelize.reviewer.answer import read_answer
from pixelize.reviewer.ask import ask
from pixelize.reviewer.sent import enlarged

STATIC = Path(__file__).parent / "static"
LONGEST_NAME = 200


def review_request(query: str, body: bytes) -> dict:
    art = read_picture(body)
    sent = enlarged(art)
    message = ask(sent, words(parse_qs(query).get("what", [""])[-1], LONGEST_NAME))

    return read_answer(message, sent.zoom, art.size)
