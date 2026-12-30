from collections.abc import Callable

import anthropic
import httpx2
from anthropic.types import Message

from pixelize.app.api import Refused

# No other model steps in when this one's safety check stops a request: the user wants only this one.
MODEL = "claude-opus-5-6"
EFFORT = "high"
# Claude tells in a few words what it thinks about, while it thinks.
TITLES = "thinking-display-titles-2026-12-01"
# Shorter than an agent waits, and never sent twice: a slow review would be paid for again.
TIMEOUT = 540

NO_SIGN_IN = ("Pixelize is not signed in to the Claude API. Run `ant auth login`, or set ANTHROPIC_API_KEY, then start "
              "Pixelize again.")
BAD_SIGN_IN = "The Claude API did not accept the sign-in. Sign in again, then start Pixelize again."
NO_CREDIT = ("The Claude API credit is used up, so Claude stops here until there is credit again. The rest of "
             "Pixelize works as before.")
BUSY = "The Claude API is busy or cannot be reached. Try again in a minute."
CUT_OFF = "Claude did not give a whole answer. Try again."
SAFETY = "Claude's safety check stopped this, which can be a mistake. Try again, or select another part."

OUT_OF_CREDIT = (anthropic.PaymentRequiredError, anthropic.EnforcedSpendLimitReachedError,
                 anthropic.ContractSpendLimitReachedError, anthropic.LinkedBillingRequiredError)
SIGN_IN = (anthropic.AuthenticationError, anthropic.CredentialsError, anthropic.WorkloadIdentityError)
PASSING = (anthropic.APIConnectionError, anthropic.RateLimitError, anthropic.InternalServerError)


def reason(error: anthropic.AnthropicError) -> str:
    text = str(error).lower()
    if isinstance(error, OUT_OF_CREDIT) or "credit balance" in text or "usage limits" in text:
        return NO_CREDIT

    if isinstance(error, SIGN_IN):
        return BAD_SIGN_IN

    # Once an answer has begun, an error comes without a status of its own.
    is_passing = isinstance(error, PASSING) or "overloaded_error" in text

    return BUSY if is_passing else f"The Claude API refused this: {error}"


def signed_in() -> anthropic.Anthropic:
    try:
        client = anthropic.Anthropic(timeout=TIMEOUT, max_retries=0)
    except anthropic.AnthropicError as error:
        raise Refused(reason(error)) from None

    if not (client.api_key or client.auth_token or client.credentials):
        raise Refused(NO_SIGN_IN)

    return client


# `answer` is the schema of the last thing Claude says, `hear` gets each piece of it as it comes, and
# `request` is the rest of the API's own fields.
def send(answer: dict, hear: Callable[[object], None], **request) -> Message:
    client = signed_in()
    how = {"effort": EFFORT, "format": {"type": "json_schema", "schema": answer}}
    try:
        with client.messages.stream(model=MODEL, output_config=how, thinking={"type": "adaptive", "display": "titles"},
                                    extra_headers={"anthropic-beta": TITLES}, **request) as stream:
            for event in stream:
                hear(event)

            message = stream.get_final_message()
    except anthropic.AnthropicError as error:
        raise Refused(reason(error)) from None
    except httpx2.HTTPError:
        raise Refused(BUSY) from None
    # What the SDK raises for a stream it cannot put together.
    except (AssertionError, RuntimeError, ValueError):
        raise Refused(CUT_OFF) from None

    if getattr(message, "stop_reason", None) == "refusal":
        raise Refused(SAFETY)

    return message


# "claude-opus-5-6" is "Opus 5.6".
def model_name(model: str) -> str:
    family, *numbers = model.removeprefix("claude-").split("-")

    return f"{family.capitalize()} {'.'.join(numbers)}"
