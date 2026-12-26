import time
from dataclasses import dataclass, field
from itertools import count
from threading import Condition

PAGE_WAIT = 25.0
KEPT_ARTS = 8
KEPT_AGENTS = 60
FORGET_AFTER = 12 * 60 * 60


@dataclass(frozen=True)
class Picture:
    png: bytes
    width: int
    height: int


@dataclass(frozen=True)
class Report:
    agent: str
    art: str
    state: str
    note: str = ""
    picture: Picture | None = None


@dataclass
class Art:
    number: int
    name: str
    state: str = "working"
    note: str = ""
    changed: float = 0
    picture: Picture | None = None
    drawn: int = 0

    def take(self, report: Report) -> None:
        self.state, self.note, self.changed = report.state, report.note, time.time()
        if report.picture:
            self.picture = report.picture
            self.drawn += 1

    def summary(self) -> dict:
        size = {"width": self.picture.width, "height": self.picture.height} if self.picture else {}

        return {"id": self.number, "name": self.name, "state": self.state, "note": self.note,
                "changed": round(self.changed * 1000), "drawn": self.drawn, **size}


@dataclass
class Agent:
    number: int
    name: str
    # The art it works on now is the last one.
    arts: list[Art] = field(default_factory=list)


# What each agent works on, kept in memory for the Agents page. A page waits here for the next change.
class Board:
    def __init__(self) -> None:
        self.changed = Condition()
        self.agents: dict[str, Agent] = {}
        self.numbers = count(1)
        # A page open since before a restart must not meet the number it already has.
        self.version = round(time.time() * 1000)

    def report(self, report: Report) -> None:
        with self.changed:
            agent = self.agents.get(report.agent) or Agent(next(self.numbers), report.agent)
            self.agents[report.agent] = agent

            known = next((art for art in agent.arts if art.name == report.art), None)
            art = known or Art(next(self.numbers), report.art)
            art.take(report)
            agent.arts = [*(other for other in agent.arts if other is not art), art][-KEPT_ARTS:]

            self.forget()
            self.version += 1
            self.changed.notify_all()

    def forget(self) -> None:
        since = time.time() - FORGET_AFTER
        latest = sorted(self.agents.values(), key=lambda agent: agent.arts[-1].changed)[-KEPT_AGENTS:]
        kept = {agent.number for agent in latest if agent.arts[-1].changed > since}
        self.agents = {name: agent for name, agent in self.agents.items() if agent.number in kept}

    def wait(self, seen: int, wait: float = PAGE_WAIT) -> dict:
        with self.changed:
            self.changed.wait_for(lambda: self.version != seen, wait)
            agents = [{"id": agent.number, "name": agent.name, "arts": [art.summary() for art in agent.arts]}
                      for agent in self.agents.values()]

            return {"version": self.version, "agents": agents}

    def picture(self, number: int) -> bytes | None:
        with self.changed:
            arts = (art for agent in self.agents.values() for art in agent.arts)
            found = next((art.picture for art in arts if art.number == number), None)

            return found.png if found else None
