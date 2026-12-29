from pixelize.app.api import Refused
from pixelize.scenes.edits.work import whole_number, yes_or_no
from pixelize.scenes.records import FARTHEST

FASTEST = 4


def speed_in(value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, int | float) or not 0 <= value <= FASTEST:
        raise Refused(f"speed must be a number from 0 (never moves) to {FASTEST}; 1 moves with the ground.")

    return round(value, 3)


READERS = {"speed": ("speed", speed_in),
           "start": ("start", lambda value: whole_number(value, "start", 0, FARTHEST)),
           "repeated": ("is_repeated", lambda value: yes_or_no(value, "repeated"))}


# How a layer moves while the game's screen goes along the scene.
def scroll_in(given: dict) -> dict[str, object]:
    return {field: read(given[name]) for name, (field, read) in READERS.items() if name in given}
