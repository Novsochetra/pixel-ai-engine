import json
import os
import re
from dataclasses import asdict, replace
from pathlib import Path

from pixelize.home import write_whole

from scene_checker.boxes import alike, share_inside
from scene_checker.marks import Mark, is_same
from scene_checker.scan import Scan

SAME_SPOT = 0.5
INSIDE_FINE = 0.6


def home() -> Path:
    return Path(os.environ.get("SCENE_CHECKER_HOME") or Path.home() / ".scene-checker")


def file_name(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]+", "-", text).strip("-") or "unnamed"


# What the user said stays outside the scan folder, so a new scan of the scene does not lose it.
def memory_file(scan: Scan) -> Path:
    return home() / "memory" / file_name(scan.game) / f"{file_name(scan.scene)}.json"


def recall(scan: Scan) -> list[tuple[Mark, str]]:
    path = memory_file(scan)
    if not path.is_file():
        return []

    return [(Mark(**entry["mark"]), entry["takenAt"]) for entry in json.loads(path.read_text())]


def keep(scan: Scan, known: list[tuple[Mark, str]]) -> None:
    entries = [{"mark": asdict(mark), "takenAt": taken} for mark, taken in known]
    write_whole(memory_file(scan), json.dumps(entries, indent=2, ensure_ascii=False).encode())


def without(scan: Scan, mark_id: str) -> list[tuple[Mark, str]]:
    return [(mark, taken) for mark, taken in recall(scan) if mark.id != mark_id]


def forget(scan: Scan, mark_id: str) -> None:
    keep(scan, without(scan, mark_id))


def is_of_user(mark: Mark) -> bool:
    return mark.state != "open" or mark.foundBy == "user"


def remember(scan: Scan, mark: Mark) -> None:
    others = without(scan, mark.id)
    keep(scan, [*others, (mark, scan.taken_at)] if is_of_user(mark) else others)


# A game's own page may write what the user said straight into marks.json.
def absorb(scan: Scan, marks: list[Mark], taken_at: str) -> None:
    known = recall(scan)
    ids = {mark.id for mark, _ in known}
    fresh = [(mark, taken_at) for mark in marks if is_of_user(mark) and mark.id not in ids]
    if fresh:
        keep(scan, [*known, *fresh])


# A spot is fine whatever the next mark calls it. A large fine mark (a whole screen that is no
# mess) hides only its own fault, or it would hide every other fault inside it.
def is_fine_spot(mark: Mark, fine: Mark) -> bool:
    if alike(mark.box, fine.box) >= SAME_SPOT:
        return True

    return mark.fault == fine.fault and share_inside(mark.box, fine.box) >= INSIDE_FINE


# A fixed spot found again in the same scan is the old picture; found in a later scan it is not fixed.
def state_of(mark: Mark, known: list[tuple[Mark, str]], taken_at: str) -> str:
    if any(old.state == "fine" and is_fine_spot(mark, old) for old, _ in known):
        return "fine"

    if any(old.state == "fixed" and is_same(mark, old) and taken == taken_at for old, taken in known):
        return "fixed"

    return "open"


def with_memory(scan: Scan, marks: list[Mark]) -> list[Mark]:
    known = recall(scan)
    of_user = [mark for mark, _ in known if mark.foundBy == "user"]
    ids = {mark.id for mark in of_user}

    def near(mark: Mark) -> list[tuple[Mark, str]]:
        return [(old, taken) for old, taken in known if scan.own_space(old.zone) == scan.own_space(mark.zone)]

    others = [replace(mark, state=state_of(mark, near(mark), scan.taken_at)) for mark in marks if mark.id not in ids]

    return [*of_user, *others]
