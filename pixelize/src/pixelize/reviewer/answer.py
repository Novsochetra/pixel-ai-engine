import json

from anthropic.types import Message, Usage

from pixelize.app.api import Refused
from pixelize.reviewer.claude import EFFORT, model_name
from pixelize.reviewer.places import places_in

NO_ANSWER = "Claude did not give a whole answer. Try again."
# US cents for a million tokens of Claude Opus 5.6: read, kept for later, read again, and written.
READ, KEPT, AGAIN, WRITTEN = 400, 500, 20, 2000


def cents(usage: Usage) -> float:
    kept, again = usage.cache_creation_input_tokens or 0, usage.cache_read_input_tokens or 0
    price = usage.input_tokens * READ + kept * KEPT + again * AGAIN + usage.output_tokens * WRITTEN

    return round(price / 1_000_000, 1)


def last_words(message: Message) -> dict:
    if message.stop_reason != "end_turn":
        raise Refused(NO_ANSWER)

    return json.loads(next(block.text for block in reversed(message.content) if block.type == "text"))


def read_answer(message: Message, zoom: int, size: tuple[int, int]) -> dict:
    try:
        answer = last_words(message)

        return {"keep": answer["keep"], "places": places_in(answer, zoom, size), "cents": cents(message.usage),
                "by": f"{model_name(message.model)}, {EFFORT} effort"}
    except (AttributeError, KeyError, StopIteration, TypeError, json.JSONDecodeError):
        raise Refused(NO_ANSWER) from None
