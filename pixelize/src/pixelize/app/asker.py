from dataclasses import dataclass

from pixelize.app.agents import LONGEST_NAME, words
from pixelize.app.api import Refused

FROM_PAGE = "same-origin"


# Who asks: the user at the page, or an agent by its name.
@dataclass(frozen=True)
class Asker:
    agent: str
    is_user: bool

    @property
    def name(self) -> str:
        return "" if self.is_user else self.agent


# The page sends an agent's strokes too, and says then whose they are.
def drawer_of(given: dict, asker: Asker) -> Asker:
    drawer = words(given.get("by"), LONGEST_NAME)

    return Asker(drawer, False) if asker.is_user and drawer else asker


# A browser says itself where a request comes from; a script on the page cannot, and an agent's tools do not.
def asker_of(given: dict, site: str | None) -> Asker:
    asker = Asker(words(given.get("agent"), LONGEST_NAME), site == FROM_PAGE)
    if not asker.is_user and not asker.agent:
        raise Refused("Say which agent it is.")

    return asker
