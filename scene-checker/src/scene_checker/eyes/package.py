import json
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image
from pixelize.home import write_whole

from scene_checker.book.fitting import examples_for, good_fit, known_pages
from scene_checker.book.store import png
from scene_checker.boxes import Box
from scene_checker.checks.art import at_own_size
from scene_checker.deciding import material_at
from scene_checker.eyes.brief import TEACHES, brief
from scene_checker.eyes.looks import Look, close_ups, screens
from scene_checker.eyes.sheets import example_sheet, look_sheet
from scene_checker.pictures import cut
from scene_checker.reading import BadScan, read_scan
from scene_checker.scan import Scan

LOOKS = "looks.json"
EXAMPLES = 4


@dataclass(frozen=True)
class Wanted:
    zones: list[str] = field(default_factory=list)
    # The book must not show an agent the very place it looks at, when one tests the checker.
    left_out: list[str] = field(default_factory=list)
    # An agent reads about 59,000 tokens of its own before the first picture, and 12 pictures are
    # 30,000 more. Few agents with many pictures cost least.
    per_agent: int = 24


def looks_at(scan: Scan, wanted: list[str]) -> list[Look]:
    zones = [known.id for known in scan.zones]
    unknown = [zone for zone in wanted if zone not in zones]
    if unknown:
        raise BadScan(f"there is no zone {', '.join(unknown)}; the zones are {', '.join(zones)}")

    chosen = [zone for zone in zones if zone in wanted or not wanted]

    return [look for one in chosen for look in [*screens(scan, one), *close_ups(scan, one)]]


def at_drawn_size(look: Look) -> Image.Image:
    return at_own_size(cut(look.shot, look.box))[0]


def write_looks(scan: Scan, folder: Path, looks: list[Look], left_out: list[str]) -> None:
    choices = known_pages("good", left_out)
    for look in looks:
        near = None
        if "-screen-" not in look.name:
            near = good_fit(at_drawn_size(look), material_at(scan, look.box, look.zone), choices)
        write_whole(folder / "pictures" / f"{look.name}.png", png(look_sheet(look, near)))

    entries = {look.name: {"zone": look.zone, "box": [look.box.x, look.box.y, look.box.width, look.box.height]}
               for look in looks}
    write_whole(folder / LOOKS, json.dumps({"takenAt": scan.taken_at, "looks": entries}, indent=2).encode())


def write_task(folder: Path, name: str, looks: list[Look], left_out: list[str]) -> Path:
    look_for = name.split("-")[1]
    taught = [page for page in known_pages("bad", left_out) if page.fault in TEACHES[look_for]]
    chosen = examples_for([at_drawn_size(look) for look in looks], taught, EXAMPLES)
    shown = [(f"{name}-{at}", page) for at, page in enumerate(chosen, 1)]
    for example, page in shown:
        write_whole(folder / "examples" / f"{example}.png", png(example_sheet(page)))

    task = folder / f"task-{name}.md"
    write_whole(task, brief([look.name for look in looks], shown, look_for, f"answers-{name}.json").encode())

    return task


# Even parts: a last agent with one picture costs as much as the others.
def even_parts(looks: list[Look], most: int) -> list[list[Look]]:
    count = -(-len(looks) // max(1, most))
    ends = [round(at * len(looks) / count) for at in range(count + 1)] if count else []

    return [looks[start:end] for start, end in zip(ends, ends[1:], strict=False)]


# One agent asked for everything looks for holes and forgets the plastic, so each kind has its own.
def tasks_for(looks: list[Look], per_agent: int) -> list[tuple[str, list[Look]]]:
    tasks = []
    for look_for in TEACHES:
        wanted = [look for look in looks if look_for == "places" or "-screen-" not in look.name]
        tasks += [(f"{at}-{look_for}", part) for at, part in enumerate(even_parts(wanted, per_agent), 1)]

    return tasks


def write_package(scan_folder: Path, folder: Path, wanted: Wanted) -> list[Path]:
    if folder.exists() and any(folder.iterdir()):
        raise BadScan(f"{folder} is not empty; old answers in it would count again")

    scan = read_scan(scan_folder)
    looks = looks_at(scan, wanted.zones)
    if not looks:
        raise BadScan("there is no full or plain picture to look at")

    write_looks(scan, folder, looks, wanted.left_out)

    return [write_task(folder, name, part, wanted.left_out) for name, part in tasks_for(looks, wanted.per_agent)]


def look_boxes(folder: Path) -> tuple[str, dict[str, tuple[str, Box]]]:
    path = folder / LOOKS
    if not path.is_file():
        raise BadScan(f"{folder} is not a package for the eyes")

    entry = json.loads(path.read_text())

    return entry["takenAt"], {name: (look["zone"], Box(*look["box"])) for name, look in entry["looks"].items()}
