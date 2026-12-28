import anthropic
from anthropic.types import Message

from pixelize.app.api import Refused

# No other model steps in when this one's safety check stops a request: the user wants only this one.
MODEL = "claude-opus-5-6"
EFFORT = "high"
# Shorter than an agent waits, and never sent twice: a slow review would be paid for again.
TIMEOUT = 540

NO_SIGN_IN = ("Pixelize is not signed in to the Claude API. Run `ant auth login`, or set ANTHROPIC_API_KEY, then start "
              "Pixelize again.")
BAD_SIGN_IN = "The Claude API did not accept the sign-in. Sign in again, then start Pixelize again."
NO_CREDIT = ("The Claude API credit is used up, so Claude stops here until there is credit again. The rest of "
             "Pixelize works as before.")
BUSY = "The Claude API is busy or cannot be reached. Try again in a minute."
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

    return BUSY if isinstance(error, PASSING) else f"The Claude API refused this: {error}"


def signed_in() -> anthropic.Anthropic:
    try:
        client = anthropic.Anthropic(timeout=TIMEOUT, max_retries=0)
    except anthropic.AnthropicError as error:
        raise Refused(reason(error)) from None

    if not (client.api_key or client.auth_token or client.credentials):
        raise Refused(NO_SIGN_IN)

    return client


# `answer` is the schema of the last thing Claude says; `request` is the rest of the API's own fields.
def send(answer: dict, **request) -> Message:
    client = signed_in()
    how = {"effort": EFFORT, "format": {"type": "json_schema", "schema": answer}}
    try:
        message = client.messages.create(model=MODEL, output_config=how, **request)
    except anthropic.AnthropicError as error:
        raise Refused(reason(error)) from None

    if getattr(message, "stop_reason", None) == "refusal":
        raise Refused(SAFETY)

    return message


# "claude-opus-5-6" is "Opus 5.6".
def model_name(model: str) -> str:
    family, *numbers = model.removeprefix("claude-").split("-")

    return f"{family.capitalize()} {'.'.join(numbers)}"
