import json
from pathlib import Path

from pixelize.app.board import Agent, Art, Picture
from pixelize.home import write_whole

INDEX = "agents.json"


def picture_name(art: Art) -> str:
    return f"{art.number}-{art.drawn}.png"


# Keeps the Agents page on disk: a list of the agents, and one PNG for each art.
class Shelf:
    def __init__(self, folder: Path) -> None:
        self.folder = folder

    def save(self, agents: list[Agent]) -> None:
        shown = [art for agent in agents for art in agent.arts if art.picture]
        for art in shown:
            path = self.folder / picture_name(art)
            if not path.exists():
                write_whole(path, art.picture.png)

        index = [{"id": agent.number, "name": agent.name, "arts": [art.summary() for art in agent.arts]}
                 for agent in agents]
        write_whole(self.folder / INDEX, json.dumps(index).encode())

        kept = {picture_name(art) for art in shown}
        for path in self.folder.glob("*.png"):
            if path.name not in kept:
                path.unlink(missing_ok=True)

    def load(self) -> list[Agent]:
        try:
            index = json.loads((self.folder / INDEX).read_bytes())

            return [Agent(agent["id"], agent["name"], [self.art(art) for art in agent["arts"]]) for agent in index]
        except (OSError, ValueError, KeyError, TypeError):
            return []

    def art(self, kept: dict) -> Art:
        art = Art(kept["id"], kept["name"], kept["state"], kept["note"], kept["changed"] / 1000, drawn=kept["drawn"])
        path = self.folder / picture_name(art)
        if "width" in kept and path.exists():
            art.picture = Picture(path.read_bytes(), kept["width"], kept["height"])

        return art
