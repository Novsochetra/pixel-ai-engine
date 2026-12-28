from collections.abc import Iterable
from dataclasses import replace
from pathlib import Path

from scene_checker.checks import CHECKS, CannotCheck, PartlyChecked
from scene_checker.marks import Mark, Report, marks_file, merged, named, read_report, write_report
from scene_checker.memory import absorb, with_memory
from scene_checker.quiet import quiet
from scene_checker.reading import BadScan, read_scan
from scene_checker.same_thing import one_for_each
from scene_checker.scan import Scan

EYES = "eyes"
SCENE = "The scene"
NO_EYES = {"name": EYES, "why": "No agent has looked at this scan yet."}


def placed(scan: Scan, marks: Iterable[Mark]) -> list[Mark]:
    return [mark if mark.zone else replace(mark, zone=scan.zone_at(mark.box)) for mark in marks]


def settled(scan: Scan, marks: Iterable[Mark]) -> list[Mark]:
    at_home = placed(scan, marks)
    spaces = {scan.own_space(mark.zone): [] for mark in at_home}
    for mark in at_home:
        spaces[scan.own_space(mark.zone)].append(mark)

    found = [mark for of_space in spaces.values() for mark in merged(of_space)]

    return quiet(one_for_each(scan, named(with_memory(scan, named(found)))))


# The reasons, each with the names of the zones it holds for when it does not hold for all.
def why_not(reasons: dict[str, list[str]], spaces: int) -> str:
    def where(names: list[str]) -> str:
        if len(names) == spaces:
            return ""

        return "All rides: " if SCENE not in names and len(names) == spaces - 1 > 1 else f"{', '.join(names)}: "

    return " ".join(f"{where(names)}{why}" for why, names in reasons.items())


def look_with(find, spaces: list[Scan]) -> tuple[bool, dict[str, list[str]], list[Mark]]:
    looked, reasons, marks = False, {}, []
    for space in spaces:
        try:
            marks += placed(space, find(space))
            looked = True
        except CannotCheck as reason:
            if isinstance(reason, PartlyChecked):
                marks += placed(space, reason.found)
                looked = True

            name = space.zones[0].name if space.zones[0].own else SCENE
            reasons.setdefault(str(reason), []).append(name)

    return looked, reasons, marks


def by_code(spaces: list[Scan]) -> Report:
    checked, not_checked, marks = [], [], []
    for name, find in CHECKS.items():
        looked, reasons, found = look_with(find, spaces)
        marks += found
        if looked:
            checked.append(name)

        if reasons:
            not_checked.append({"name": name, "why": why_not(reasons, len(spaces))})

    return Report(checked, not_checked, marks)


def is_of_this_scan(folder: Path) -> bool:
    before = marks_file(folder)

    return before.is_file() and before.stat().st_mtime >= (folder / "scan.json").stat().st_mtime


# One zone alone is quick to look at again; the marks of the others stay as they are.
def in_zone(scan: Scan, zone: str | None) -> list[Scan]:
    if zone is None:
        return scan.spaces()

    if zone not in {known.id for known in scan.zones}:
        raise BadScan(f"there is no zone {zone}; the zones are {', '.join(known.id for known in scan.zones)}")

    space = scan.space_of(zone)

    return [replace(space, shots=[shot for shot in space.shots if shot.zone == zone])]


def check(folder: Path, zone: str | None = None) -> Report:
    scan = read_scan(folder)
    before, current = read_report(folder), is_of_this_scan(folder)
    absorb(scan, before.marks, scan.taken_at if current else "")

    # What the eyes saw belongs to the pictures they saw, so a newer scan drops it.
    seen = [mark for mark in before.marks if mark.foundBy == EYES] if current else []
    looked = current and EYES in before.checked
    code = by_code(in_zone(scan, zone))
    found = code.marks
    if zone is not None:
        others = [mark for mark in before.marks if mark.foundBy == "code" and mark.zone != zone]
        found = [*[mark for mark in found if mark.zone == zone], *others]

    report = Report([*code.checked, EYES] if looked else code.checked,
                    code.not_checked if looked else [*code.not_checked, NO_EYES], settled(scan, [*found, *seen]))
    write_report(folder, report)

    return report
