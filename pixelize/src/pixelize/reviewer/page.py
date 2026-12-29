from pathlib import Path
from urllib.parse import parse_qs

from pixelize.app.agents import words
from pixelize.app.api import Refused, read_picture
from pixelize.reviewer.answer import read_answer
from pixelize.reviewer.ask import ask
from pixelize.reviewer.fixing import fix_request
from pixelize.reviewer.jobs import Jobs
from pixelize.reviewer.sent import enlarged

STATIC = Path(__file__).parent / "static"
LONGEST_NAME = 200


def review_request(query: str, body: bytes) -> dict:
    art = read_picture(body)
    sent = enlarged(art)
    given = {name: values[-1] for name, values in parse_qs(query).items()}
    message = ask(sent, words(given.get("what"), LONGEST_NAME), given.get("kind") == "scene")

    return read_answer(message, sent.zoom, art.size)


WORKS = {"review": review_request, "fix": lambda _, body: fix_request(body)}
JOBS = Jobs()


# An agent waits for its one review; the page can have many reviews and fixes at once.
def reviewer_request(action: str, query: str, body: bytes) -> dict:
    if not action:
        return review_request(query, body)

    given = {name: values[-1] for name, values in parse_qs(query).items()}
    if action == "/jobs" and "page" in given:
        return JOBS.take(given["page"])

    work = WORKS.get(given.get("do"))
    if action != "/start" or not work or not {"page", "job"} <= given.keys():
        raise Refused("Unknown request.")

    return JOBS.start(given["page"], given["job"], lambda: work(query, body))
