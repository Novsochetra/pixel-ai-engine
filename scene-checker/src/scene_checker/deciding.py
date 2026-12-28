from dataclasses import replace
from datetime import datetime
from pathlib import Path

from PIL import Image

from scene_checker.book.store import Page, add_fixed, add_page, pages, remove_page, spot_in
from scene_checker.boxes import Box
from scene_checker.checking import NO_EYES
from scene_checker.checks.art import at_own_size
from scene_checker.marks import STATES, Mark, Report, mark_on, read_report, write_report
from scene_checker.memory import forget, recall, remember
from scene_checker.pictures import cut, inside, shot_over, view_around
from scene_checker.reading import read_scan
from scene_checker.scan import Scan, Shot

OWN_FAULT = "odd"


class Refused(ValueError):
    pass


def with_marks(report: Report, marks: list[Mark]) -> Report:
    return replace(report, marks=marks)


def mark_named(report: Report, mark_id: str) -> Mark:
    mark = next((mark for mark in report.marks if mark.id == mark_id), None)
    if mark is None:
        raise Refused("This mark is gone. Load the page again.")

    return mark


def material_at(scan: Scan, box: Box, zone: str) -> str:
    middle = Box(box.x + box.width // 2, box.y + box.height // 2, 1, 1)
    blocks = [name for block, name in scan.space_of(zone).ground or []
              if block.x <= middle.x < block.right and block.y <= middle.y < block.bottom]

    return blocks[0] if blocks else ""


# The book holds each picture at the size it was drawn, so games with other screens can share it.
def for_book(shot: Shot, view: Box, spot: Box) -> tuple[Image.Image, tuple[int, int, int, int]]:
    drawn, size, left, top = at_own_size(cut(shot, view))
    x, y, width, height = spot_in(view.moved(left, top), spot)

    return drawn, (x // size, y // size, -(-width // size), -(-height // size))


def add_to_book(scan: Scan, mark: Mark) -> None:
    shot = shot_over(scan, mark.box, mark.zone)
    if shot is None:
        raise Refused("There is no picture at this spot.")

    drawn, spot = for_book(shot, view_around(shot, mark.box), mark.box)
    page = Page(mark.id, mark.words, f"{scan.game}/{scan.scene}/{mark.zone}", mark.fault,
                material_at(scan, mark.box, mark.zone), spot)
    add_page("bad", page, drawn)


def circle(folder: Path, box: Box, words: str, zone: str = "") -> Mark:
    if not words.strip():
        raise Refused("Write a few words about what is wrong.")

    if box.width < 1 or box.height < 1:
        raise Refused("Draw a circle round the spot first.")

    scan = read_scan(folder)
    report = read_report(folder) if (folder / "marks.json").is_file() else Report([], [NO_EYES], [])
    mark = mark_on(box, OWN_FAULT, words.strip(), foundBy="user", sure="high", zone=zone or scan.zone_at(box),
                   id=f"user-{datetime.now():%Y%m%d-%H%M%S-%f}")

    add_to_book(scan, mark)
    write_report(folder, with_marks(report, [mark, *report.marks]))
    remember(scan, mark)

    return mark


def add_good(folder: Path, box: Box, words: str, zone: str = "") -> Page:
    scan = read_scan(folder)
    zone = zone or scan.zone_at(box)
    shot = shot_over(scan, box, zone)
    if shot is None:
        raise Refused("There is no picture at this spot.")

    page = Page(f"{scan.scene}-{box.x}-{box.y}", words, f"{scan.game}/{scan.scene}/{zone}",
                material=material_at(scan, box, zone))

    return add_page("good", page, for_book(shot, inside(box, shot.box), box)[0])


def learn(folder: Path, mark_id: str) -> Mark:
    scan = read_scan(folder)
    mark = mark_named(read_report(folder), mark_id)
    if all(page.id != mark.id for page in pages("bad")):
        add_to_book(scan, mark)

    return mark


def keep_fixed_picture(scan: Scan, mark: Mark) -> None:
    circled_at = next((taken for known, taken in recall(scan) if known.id == mark.id), scan.taken_at)
    page = next((page for page in pages("bad") if page.id == mark.id), None)
    # The scan it was circled in still shows the fault.
    shot = shot_over(scan, mark.box, mark.zone)
    if page and shot and circled_at != scan.taken_at:
        add_fixed(page, for_book(shot, view_around(shot, mark.box), mark.box)[0])


def decide(folder: Path, mark_id: str, state: str) -> Mark:
    if state not in STATES:
        raise Refused(f"A mark can be {', '.join(STATES)}.")

    scan, report = read_scan(folder), read_report(folder)
    mark = replace(mark_named(report, mark_id), state=state)
    if state == "fixed":
        keep_fixed_picture(scan, mark)

    write_report(folder, with_marks(report, [mark if one.id == mark_id else one for one in report.marks]))
    remember(scan, mark)

    return mark


def remove_circle(folder: Path, mark_id: str) -> None:
    scan, report = read_scan(folder), read_report(folder)
    if mark_named(report, mark_id).foundBy != "user":
        raise Refused("Only your own circle can be removed.")

    write_report(folder, with_marks(report, [mark for mark in report.marks if mark.id != mark_id]))
    forget(scan, mark_id)
    remove_page("bad", mark_id)
