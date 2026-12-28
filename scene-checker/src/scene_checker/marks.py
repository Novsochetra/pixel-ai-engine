import json
from collections.abc import Iterable
from dataclasses import asdict, dataclass, replace
from pathlib import Path

from pixelize.home import write_whole

from scene_checker.boxes import Box, alike, share_inside

VERSION = 1
STATES = ("open", "fixed", "fine")
# Two marks are one when they name one fault and lie mostly on one another.
SAME_PLACE = 0.4
MOSTLY_INSIDE = 0.7
SAME_SPOT = 0.6


@dataclass(frozen=True)
class Mark:
    x: int
    y: int
    width: int
    height: int
    fault: str
    words: str
    foundBy: str = "code"  # noqa: N815 - the contract's own name
    sure: str = "low"
    thing: str | None = None
    zone: str = ""
    id: str = ""
    state: str = "open"

    @property
    def box(self) -> Box:
        return Box(self.x, self.y, self.width, self.height)


@dataclass(frozen=True)
class Report:
    checked: list[str]
    not_checked: list[dict]
    marks: list[Mark]


def mark_on(box: Box, fault: str, words: str, **more) -> Mark:
    return Mark(box.x, box.y, box.width, box.height, fault, words, **more)


def is_same(one: Mark, other: Mark) -> bool:
    # Two agents see one spot in two close-ups, and may call its fault by two names.
    if one.foundBy == other.foundBy == "eyes" and alike(one.box, other.box) >= SAME_SPOT:
        return True

    inside = max(share_inside(one.box, other.box), share_inside(other.box, one.box))

    return one.fault == other.fault and (alike(one.box, other.box) >= SAME_PLACE or inside >= MOSTLY_INSIDE)


# The first mark of a pair stays; found in two ways, it is sure.
def merged(marks: Iterable[Mark]) -> list[Mark]:
    kept: list[Mark] = []
    for mark in marks:
        at = next((at for at, other in enumerate(kept) if is_same(mark, other)), None)
        if at is None:
            kept.append(mark)
        elif "high" in (mark.sure, kept[at].sure) or mark.foundBy != kept[at].foundBy:
            kept[at] = replace(kept[at], sure="high")

    return kept


def named(marks: Iterable[Mark]) -> list[Mark]:
    used: set[str] = set()
    done = []
    for mark in marks:
        name = mark.id or f"{mark.fault}-{mark.x}-{mark.y}"
        while name in used:
            name += "b"

        used.add(name)
        done.append(replace(mark, id=name))

    return done


def marks_file(folder: Path) -> Path:
    return folder / "marks.json"


def read_report(folder: Path) -> Report:
    path = marks_file(folder)
    if not path.is_file():
        return Report([], [], [])

    entry = json.loads(path.read_text())

    return Report(entry["checked"], entry["notChecked"], [Mark(**mark) for mark in entry["marks"]])


def report_entry(report: Report) -> dict:
    return {"version": VERSION, "checked": report.checked, "notChecked": report.not_checked,
            "marks": [asdict(mark) for mark in report.marks]}


def write_report(folder: Path, report: Report) -> None:
    write_whole(marks_file(folder), json.dumps(report_entry(report), indent=2, ensure_ascii=False).encode())
