import anthropic
from anthropic.types.beta import BetaMessage

from pixelize.app.api import Refused
from pixelize.reviewer.prompt import ANSWER, messages, system
from pixelize.reviewer.sent import Sent

MODEL = "claude-opus-5-6"
# When Claude's safety check stops a review by mistake, another Claude model does it.
FALLBACK = "server-side-fallback-2026-07-01"
MOST_WORDS = 16_000
# Shorter than an agent waits, and never sent twice: a slow review would be paid for again.
TIMEOUT = 540

NO_SIGN_IN = ("Pixelize is not signed in to the Claude API. Run `ant auth login`, or set ANTHROPIC_API_KEY, then start "
              "Pixelize again.")
BAD_SIGN_IN = "The Claude API did not accept the sign-in. Sign in again, then start Pixelize again."
NO_CREDIT = ("The Claude API credit is used up, so reviews stop until there is credit again. The rest of Pixelize "
             "works as before.")
BUSY = "The Claude API is busy or cannot be reached. Try again in a minute."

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

    return BUSY if isinstance(error, PASSING) else f"The Claude API refused the review: {error}"


def signed_in() -> anthropic.Anthropic:
    try:
        client = anthropic.Anthropic(timeout=TIMEOUT, max_retries=0)
    except anthropic.AnthropicError as error:
        raise Refused(reason(error)) from None

    if not (client.api_key or client.auth_token or client.credentials):
        raise Refused(NO_SIGN_IN)

    return client


def ask(sent: Sent, what: str) -> BetaMessage:
    client = signed_in()
    try:
        return client.beta.messages.create(
            model=MODEL, max_tokens=MOST_WORDS, betas=[FALLBACK], fallbacks="default", system=system(),
            messages=messages(sent, what),
            output_config={"effort": "high", "format": {"type": "json_schema", "schema": ANSWER}})
    except anthropic.AnthropicError as error:
        raise Refused(reason(error)) from None
