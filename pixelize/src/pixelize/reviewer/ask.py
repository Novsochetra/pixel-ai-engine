from anthropic.types import Message

from pixelize.reviewer.claude import send
from pixelize.reviewer.live import Live, Tell
from pixelize.reviewer.prompt import ANSWER, messages, system
from pixelize.reviewer.sent import Sent

MOST_WORDS = 16_000


def ask(sent: Sent, what: str, is_scene: bool, tell: Tell) -> Message:
    return send(ANSWER, Live(tell).hear, max_tokens=MOST_WORDS, system=system(),
                messages=messages(sent, what, is_scene))
