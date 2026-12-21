import json
from urllib.parse import parse_qs

from pixelize.app.api import Refused
from pixelize.app.relay import Relay

# An answer carries a picture twice, before and after, in base64.
ANSWER_LIMIT = 60_000_000


def read_object(body: bytes) -> dict:
    try:
        value = json.loads(body)
    except ValueError:
        value = None

    if not isinstance(value, dict):
        raise Refused("Send a JSON object.")

    return value


def answer_command(relay: Relay, body: bytes) -> dict:
    answer = read_object(body)
    if not isinstance(answer.get("number"), int):
        raise Refused("Say which command this answers.")

    relay.answer(answer["number"], answer)

    return {}


# The page calls claim, next, answer and leave; the MCP program calls command.
def claude_request(relay: Relay, action: str, query: str, body: bytes) -> dict:
    page = parse_qs(query).get("page", [""])[-1]
    if action == "command":
        return relay.send(read_object(body))

    if action == "answer":
        return answer_command(relay, body)

    if not page or action not in ("claim", "leave", "next"):
        raise Refused("Unknown request.")

    if action == "next":
        return {"command": relay.take(page)}

    relay.claim(page) if action == "claim" else relay.leave(page)

    return {}
