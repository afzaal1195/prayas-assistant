"""Fixed replies for greetings and thanks, so they never reach the search or Claude."""
import re

WELCOME = ("Hello! I can answer questions about the PRAYAS Campus Tour: who can visit, how to apply, "
           "timings, lunch and more. What would you like to know?")
THANKS_REPLY = "You're welcome! Ask me anything else about the campus tour."
BYE_REPLY = "Thank you for your interest in the PRAYAS Campus Tour. Goodbye, and we look forward to hosting you!"

_GREETING = re.compile(
    r"^(hi+|hello+|hey+|namaste|namaskar|good (morning|afternoon|evening)|hi there|hello there|hey there)"
    r"( (there|sir|madam|team|prayas))?$")
_THANKS = re.compile(r"^(thanks|thank you|thankyou|thx|ok thanks|okay thanks)( (a lot|so much|very much))?$")
_BYE = re.compile(r"^(bye+|goodbye|good bye|bye bye|see you|see you later|see ya|take care|good night)"
                  r"( (sir|madam|team|prayas))?$")


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z ]", " ", text.lower())).strip()


def canned_reply(text: str) -> str | None:
    """The fixed reply if the whole message is only a greeting or thanks, else None."""
    cleaned = _clean(text)
    if _GREETING.match(cleaned):
        return WELCOME
    if _THANKS.match(cleaned):
        return THANKS_REPLY
    if _BYE.match(cleaned):
        return BYE_REPLY
    return None
