import time
from dataclasses import asdict, dataclass, field

from pixelize.tiles.decor import Placed
from pixelize.tiles.room.first_room import first_room
from pixelize.tiles.settings import Settings

Box = tuple[int, int, int, int]
STEPS = ("paintings", "pieces", "pixels", "tiles", "room", "marks")
ROOM = "room"
MAKING, READY, STUCK = "making", "ready", "stuck"
# Who made a set or wrote a note, when it was no agent.
YOU = ""


# A spot where something looks wrong, in the pixels of the picture it is in, or no spot when the room does not show it.
@dataclass(frozen=True)
class Mark:
    check: str
    words: str
    box: Box | None = None
    step: str = ROOM
    picture: str = ROOM


@dataclass
class Note:
    number: int
    words: str
    box: Box
    at: float
    answer: str = ""
    is_done: bool = False
    step: str = ROOM
    picture: str = ROOM


@dataclass
class TileSet:
    number: int
    name: str
    agent: str
    settings: Settings = field(default_factory=Settings)
    # Where each painting came from, by what it shows.
    sources: dict[str, str] = field(default_factory=dict)
    room: list[str] = field(default_factory=first_room)
    state: str = MAKING
    problem: str = ""
    # The last step that is done, and what the pictures of each step are numbered, so a page asks for new ones.
    steps_done: int = 0
    drawn: int = 0
    marks: list[Mark] = field(default_factory=list)
    notes: list[Note] = field(default_factory=list)
    changed: float = field(default_factory=time.time)
    # The pictures of the tiles step: what the game reads, and more where the paintings give more.
    made: list[str] = field(default_factory=list)
    # Where each decor piece is in the decor picture, and the pieces laid on the room.
    decor: list[Box] = field(default_factory=list)
    placed: list[Placed] = field(default_factory=list)
    # The room as the game lays it today, which has no corner stones and no cover of its own yet.
    as_game: bool = False
    # How often it was made from its paintings, how many of its pixels were touched up since, and how many touch-ups
    # did not fit when it was made again.
    edition: int = 0
    polished: int = 0
    unfit: int = 0
    # When the user said yes to these very tiles. Another pixel takes it back.
    yes_at: float | None = None

    def summary(self) -> dict:
        return {**asdict(self), "tile": self.settings.tile}

    def next_note(self) -> int:
        return max((note.number for note in self.notes), default=0) + 1

    def next_placed(self) -> int:
        return max((item.number for item in self.placed), default=0) + 1


def read_set(kept: dict) -> TileSet:
    given = {name: value for name, value in kept.items() if name != "tile"}
    settings = given["settings"]
    ends, own = settings["ends"], settings.get("own", ())
    given["settings"] = Settings(**{**settings, "ends": tuple(ends) if ends else None, "own": tuple(own)})
    given["marks"] = [Mark(**mark) for mark in given["marks"]]
    given["placed"] = [Placed(**item) for item in given.get("placed", [])]
    given["notes"] = [Note(**note) for note in given["notes"]]

    return TileSet(**given)
