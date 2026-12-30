from urllib.parse import parse_qs

from pixelize.app.api import Refused, read_object
from pixelize.app.relay import Relay

# An answer carries a picture twice, before and after, in base64.
ANSWER_LIMIT = 60_000_000


def answer_command(relay: Relay, body: bytes) -> dict:
    answer = read_object(body)
    if not isinstance(answer.get("number"), int):
        raise Refused("Say which command this answers.")

    relay.answer(answer["number"], answer)

    return {}


# The page calls claim, next, answer and leave; the MCP program calls command.
def claude_request(relay: Relay, action: str, query: str, body: bytes) -> dict:
    page = parse_qs(query).get("page", [""])[-1]
    if action == "windows":
        return {"windows": relay.open_windows()}

    if action == "command":
        return relay.send(read_object(body))

    if action == "answer":
        return answer_command(relay, body)

    if not page or action not in ("claim", "leave", "next"):
        raise Refused("Unknown request.")

    if action in ("claim", "next") and body:
        relay.see(page, read_object(body).get("info"))

    if action == "next":
        return {"command": relay.take(page)}

    relay.claim(page) if action == "claim" else relay.leave(page)

    return {}
