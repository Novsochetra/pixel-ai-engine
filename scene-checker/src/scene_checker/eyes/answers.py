import json
from dataclasses import replace
from pathlib import Path

from scene_checker.boxes import Box, shared_area
from scene_checker.checking import EYES, settled
from scene_checker.eyes.brief import FAULTS
from scene_checker.eyes.package import look_boxes
from scene_checker.marks import Mark, Report, mark_on, read_report, write_report
from scene_checker.memory import absorb
from scene_checker.reading import BadScan, read_scan

LONGEST_WORDS = 200
Places = dict[str, tuple[str, Box]]


class NotAMark(ValueError):
    pass


def within(box: Box, limit: Box) -> Box:
    left, top = max(box.x, limit.x), max(box.y, limit.y)

    return Box(left, top, min(box.right, limit.right) - left, min(box.bottom, limit.bottom) - top)


# Agents read the rulers well but mix up the numbers of the close-ups, so the place decides.
def view_of(box: Box, picture: str, places: Places) -> Box | None:
    zone = places[picture][0]
    named_first = [places[picture][1], *(view for of_zone, view in places.values() if of_zone == zone)]

    best = max(named_first, key=lambda view: shared_area(box, view))

    return best if shared_area(box, best) else None


def read_mark(entry: dict, places: Places) -> Mark:
    try:
        zone = places[entry["picture"]][0]
        box = Box(*(round(float(entry[name])) for name in ("x", "y", "width", "height")))
        words = " ".join(str(entry["words"]).split())[:LONGEST_WORDS]
    except (KeyError, TypeError, ValueError, OverflowError):
        raise NotAMark(f"not a whole mark: {json.dumps(entry)[:120]}") from None

    view = view_of(box, entry["picture"], places)
    if view is None:
        raise NotAMark(f"a mark outside each picture of zone {zone}: {words}")

    if not words:
        raise NotAMark(f"a mark with no words in {entry['picture']}")

    fault = entry.get("fault") if entry.get("fault") in FAULTS else "odd"
    sure = "high" if entry.get("sure") == "high" else "low"

    return mark_on(within(box, view), fault, words, foundBy=EYES, sure=sure, zone=zone)


def read_answers(folder: Path, places: Places) -> tuple[list[Mark], set[str], list[str]]:
    marks, looked, refused = [], set(), []
    for path in sorted(folder.glob("answers-*.json")):
        try:
            entry = json.loads(path.read_text())
            given, seen = list(entry["marks"]), {str(name) for name in entry["looked"]}
        except (ValueError, KeyError, TypeError):
            refused.append(f"{path.name} is not whole")
            continue

        looked |= seen & places.keys()
        for one in given:
            try:
                marks.append(read_mark(one, places))
            except NotAMark as reason:
                refused.append(str(reason))

    return marks, looked, refused


def not_seen(places: Places, looked: set[str]) -> list[dict]:
    missing = sorted(places.keys() - looked)

    return [{"name": EYES, "why": f"No agent looked at {len(missing)} of {len(places)} pictures: "
                                  f"{', '.join(missing)}."}] if missing else []


# Answers of a zone looked at again take the place of what the eyes saw there before.
def add_answers(scan_folder: Path, folder: Path) -> tuple[Report, list[str]]:
    scan = read_scan(scan_folder)
    taken_at, places = look_boxes(folder)
    if taken_at != scan.taken_at:
        raise BadScan("the scan was taken again after this package was made; make a new package")

    marks, looked, refused = read_answers(folder, places)
    if not looked:
        raise BadScan("no agent has answered yet")

    before = read_report(scan_folder)
    absorb(scan, before.marks, scan.taken_at)
    zones = {zone for zone, _ in places.values()}
    kept = [mark for mark in before.marks
            if mark.foundBy != "user" and not (mark.foundBy == EYES and mark.zone in zones)]
    others = [entry for entry in before.not_checked if entry["name"] != EYES]
    report = replace(before, checked=[*[name for name in before.checked if name != EYES], EYES],
                     not_checked=[*others, *not_seen(places, looked)], marks=settled(scan, [*kept, *marks]))
    write_report(scan_folder, report)

    return report, refused
