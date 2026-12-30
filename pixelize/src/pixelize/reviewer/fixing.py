import base64
import json
from dataclasses import dataclass, field
from itertools import count

from anthropic.types import Message
from PIL import Image

from pixelize.app.agents import words
from pixelize.app.api import Refused, read_object, read_picture
from pixelize.reviewer.answer import cents, last_words
from pixelize.reviewer.claude import CUT_OFF, send
from pixelize.reviewer.fix_prompt import ANSWER, SYSTEM, TOOLS, first_message
from pixelize.reviewer.fix_tools import tool_result
from pixelize.reviewer.live import Live, Tell
from pixelize.reviewer.prompt import MOST_PLACES, system

MOST_WORDS = 32_000
# A fix that goes round in circles must not eat the credit.
MOST_CENTS = 100
MOST_FIXES = 64
LONGEST_NAME = 200
LONGEST_ERROR = 500
LONGEST_SAYING = 200
NOT_WHOLE = "What you sent was not whole JSON, so nothing was drawn. Send it again."
LIMIT = f"Stopped at the limit of {MOST_CENTS} cents for one fix. What was drawn so far stays."


@dataclass
class Fix:
    number: int
    art: Image.Image
    system: str
    messages: list[dict]
    call: dict = field(default_factory=dict)
    cents: float = 0


FIXES: dict[int, Fix] = {}
NUMBERS = count(1)


def art_in(given: dict) -> Image.Image:
    try:
        png = base64.b64decode(given["png"].split(",")[-1])
    except (AttributeError, KeyError, TypeError, ValueError):
        raise Refused("Send the picture as a PNG in base64.") from None

    return read_picture(png).convert("RGBA")


def asked_for(given: dict) -> dict:
    try:
        places = [{**{name: place[name] for name in ("number", "area", "wrong", "fix")},
                   "asked": bool(place.get("asked"))} for place in given["places"]]
        keep = given["keep"]
    except (AttributeError, KeyError, TypeError):
        raise Refused("Say which places to fix.") from None

    if not 1 <= len(places) <= MOST_PLACES:
        raise Refused(f"Fix 1 to {MOST_PLACES} places at once.")

    return {"places": places, "keep": keep, "what": words(given.get("what"), LONGEST_NAME)}


# A page that was closed never ends its fix, so only the latest are kept.
def start(given: dict) -> Fix:
    art = art_in(given)
    fix = Fix(next(NUMBERS), art, system(SYSTEM), [first_message(art, asked_for(given))])
    FIXES[fix.number] = fix
    for number in list(FIXES)[:-MOST_FIXES]:
        FIXES.pop(number, None)

    return fix


def go_on(given: dict) -> Fix:
    fix = FIXES.get(given["number"])
    if fix is None:
        raise Refused("This fix is over. Start it again.")

    after = art_in(given)
    if after.size != fix.art.size:
        raise Refused("The picture changed its size while Claude fixed it. Review it again.")

    answer = tool_result(fix.call, fix.art, after, fix.call["error"] or words(given.get("error"), LONGEST_ERROR))
    fix.messages.append({"role": "user", "content": [answer]})
    fix.art = after

    return fix


def finished(fix: Fix, answer: dict) -> dict:
    FIXES.pop(fix.number, None)

    return {"done": True, "fixed": answer["fixed"], "said": answer["said"], "cents": round(fix.cents, 1)}


def is_whole(written: str) -> bool:
    try:
        return isinstance(json.loads(written or "{}"), dict)
    except ValueError:
        return False


def read_turn(fix: Fix, message: Message, written: str) -> dict:
    fix.cents += cents(message.usage)
    if message.stop_reason != "tool_use":
        return finished(fix, last_words(message))

    call = next(block for block in message.content if block.type == "tool_use")
    # Sent as it is written, a call is not checked by the API, and half of one can still be read.
    error = "" if is_whole(written) else NOT_WHOLE
    fix.call = {"id": call.id, "name": call.name, "input": call.input, "error": error}
    fix.messages.append({"role": "assistant", "content": message.content})
    steps = call.input.get("steps", []) if call.name == "draw" and not error else []

    return {"done": False, "number": fix.number, "steps": steps, "place": call.input.get("place"),
            "say": words(call.input.get("say"), LONGEST_SAYING), "cents": round(fix.cents, 1)}


# One request is one turn of Claude's. The page draws the steps and asks for the next turn, so a page
# that stops asking stops the cost.
def fix_request(body: bytes, tell: Tell) -> dict:
    given = read_object(body)
    fix = go_on(given) if "number" in given else start(given)
    if fix.cents >= MOST_CENTS:
        return finished(fix, {"fixed": [], "said": LIMIT})

    live = Live(tell)
    message = send(ANSWER, live.hear, max_tokens=MOST_WORDS, system=fix.system, messages=fix.messages, tools=TOOLS,
                   tool_choice={"type": "auto", "disable_parallel_tool_use": True},
                   cache_control={"type": "ephemeral"})
    try:
        return read_turn(fix, message, live.written)
    except (AttributeError, KeyError, StopIteration, TypeError, json.JSONDecodeError):
        raise Refused(CUT_OFF) from None
