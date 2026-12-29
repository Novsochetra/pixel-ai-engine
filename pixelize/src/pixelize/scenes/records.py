from dataclasses import dataclass, field

Entity = dict[str, object]
Table = dict[int, Entity]
Tables = dict[str, Table]

FACTS, PICTURES, GROUPS, LAYERS = "facts", "pictures", "groups", "layers"
MARKS, NOTES = "marks", "notes"
NAMES = (FACTS, PICTURES, GROUPS, LAYERS, MARKS, NOTES)
# The facts are a table of one row, so a step of undo takes them as any other row.
ONLY = 0

LARGEST_WIDTH, LARGEST_HEIGHT = 100_000, 10_000
FARTHEST = 200_000
FRAME = {"frame_x": 0, "frame_y": 0, "frame_width": 384, "frame_height": 216, "is_frame_shown": True}
# How a layer moves in the game: its speed beside the ground's, where the screen is when it lies as laid here, and
# whether its picture goes on sideways.
SCROLL = {"speed": 1, "start": 0, "is_repeated": False}
# What rows say that were kept before Pixelize knew of it.
MISSING = {LAYERS: SCROLL, NOTES: {"scroll": None}}


# Its rows are never changed in place: a new row takes the old one's place, so a copy of the tables is cheap.
@dataclass
class Scene:
    number: int
    # Who made it; empty when it was the user.
    agent: str
    tables: Tables
    next_id: int = 1
    changed: float = 0
    # Who changed what last, so the page can show it where it happened.
    last: dict = field(default_factory=dict)

    @property
    def facts(self) -> Entity:
        return self.tables[FACTS][ONLY]

    def summary(self) -> dict:
        return {"number": self.number, "agent": self.agent, "name": self.facts["name"], "folder": self.facts["folder"],
                "layers": len(self.tables[LAYERS]), "changed": self.changed}


def copied(tables: Tables) -> Tables:
    return {name: dict(table) for name, table in tables.items()}


def rows(table: Table) -> list[Entity]:
    return [{"id": number, **row} for number, row in table.items()]


def kept(scene: Scene) -> dict:
    tables = {name: rows(table) for name, table in scene.tables.items()}

    return {"number": scene.number, "agent": scene.agent, "next_id": scene.next_id, "changed": scene.changed, **tables}


def read_scene(given: dict) -> Scene:
    tables = {name: {row.pop("id"): {**MISSING.get(name, {}), **row} for row in given[name]} for name in NAMES}

    return Scene(given["number"], given["agent"], tables, given["next_id"], given["changed"])
