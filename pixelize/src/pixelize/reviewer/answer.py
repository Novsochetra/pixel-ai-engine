import json

from anthropic.types.beta import BetaMessage, BetaUsage

from pixelize.app.api import Refused
from pixelize.reviewer.places import places_in

NO_ANSWER = "The reviewer did not give a whole answer. Try again."
# US cents for a million tokens of Claude Opus 5.6: read, kept for later, read again, and written.
READ, KEPT, AGAIN, WRITTEN = 400, 500, 20, 2000


def price(usage: BetaUsage) -> int:
    kept, again = usage.cache_creation_input_tokens or 0, usage.cache_read_input_tokens or 0

    return usage.input_tokens * READ + kept * KEPT + again * AGAIN + usage.output_tokens * WRITTEN


# A try that Claude's safety check stopped is paid too, and only `iterations` has it.
def cents(usage: BetaUsage) -> float:
    return round(sum(price(tried) for tried in usage.iterations or [usage]) / 1_000_000, 1)


def read_answer(message: BetaMessage, zoom: int, size: tuple[int, int]) -> dict:
    try:
        if message.stop_reason != "end_turn":
            raise Refused(NO_ANSWER)

        answer = json.loads(next(block.text for block in message.content if block.type == "text"))

        return {"keep": answer["keep"], "places": places_in(answer, zoom, size), "cents": cents(message.usage)}
    except (AttributeError, KeyError, StopIteration, TypeError, json.JSONDecodeError):
        raise Refused(NO_ANSWER) from None
