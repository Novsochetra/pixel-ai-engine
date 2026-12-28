import json
from pathlib import Path

from PIL import Image

from scene_checker.boxes import Box
from scene_checker.scan import Places, Scan, Shot, Thing, Zone

VERSION = 1
NEEDED = ("version", "game", "scene", "zones", "shots")
KINDS = ("full", "plain", "ground")


class BadScan(ValueError):
    pass


def box_of(entry: dict) -> Box:
    return Box(*(round(entry[name]) for name in ("x", "y", "width", "height")))


def read_zone(scan: dict, entry: dict) -> Zone:
    left, right, top, bottom = (round(entry[name]) for name in ("left", "right", "top", "bottom"))

    zone_id = str(entry["id"])
    own = read_places(scan, zone_id, entry.get("walk")) if entry.get("ownSpace") else None

    return Zone(zone_id, entry.get("name") or zone_id, Box(left, top, right - left, bottom - top), own)


def read_shot(folder: Path, entry: dict) -> Shot:
    path = (folder / entry["file"]).resolve()
    if not path.is_relative_to(folder.resolve()) or not path.is_file():
        raise BadScan(f"the picture {entry['file']} is not in the scan folder")

    if entry["kind"] not in KINDS:
        raise BadScan(f"{entry['file']} has the kind {entry['kind']}; it can be {', '.join(KINDS)}")

    box = box_of(entry)
    with Image.open(path) as image:
        if image.size != (box.width, box.height):
            said = f"scan.json says {box.width}x{box.height}"
            raise BadScan(f"{entry['file']} is {image.width}x{image.height} but {said}")

    return Shot(path, str(entry["zone"]), box, entry["kind"], entry.get("finer"))


def read_thing(entry: dict) -> Thing:
    return Thing(str(entry["id"]), entry.get("name") or str(entry["id"]), entry.get("picture"), box_of(entry),
                 entry.get("layer"), entry.get("stands"), entry.get("holds"))


# The contract's `walk` can be read as one line of points or as many lines, so both are taken.
def read_walk(entries: list) -> list[list[tuple[int, int]]]:
    if entries and isinstance(entries[0][0], int | float):
        entries = [entries]

    return [[(round(x), round(y)) for x, y in line] for line in entries]


# The items of a zone with places of its own carry its id; without any, the game told nothing of it.
def read_places(scan: dict, zone_id: str | None, walk: list | None) -> Places:
    own_zones = {str(zone["id"]) for zone in scan["zones"] if zone.get("ownSpace")}

    def every(name: str, read) -> list | None:
        items = [item for item in scan.get(name) or []
                 if (str(item.get("zone")) == zone_id if zone_id else str(item.get("zone")) not in own_zones)]
        untold = scan.get(name) is None or (zone_id and not items)

        return None if untold else [read(item) for item in items]

    return Places(every("ground", lambda block: (box_of(block), block.get("material") or "")),
                  None if walk is None else read_walk(walk), every("water", box_of), every("things", read_thing))


def read_scan(folder: Path) -> Scan:
    try:
        entry = json.loads((folder / "scan.json").read_text())
    except FileNotFoundError:
        raise BadScan(f"{folder} has no scan.json") from None
    except json.JSONDecodeError as error:
        raise BadScan(f"scan.json is not whole: {error}") from None

    missing = [name for name in NEEDED if name not in entry]
    if missing:
        raise BadScan(f"scan.json lacks {', '.join(missing)}")

    if entry["version"] != VERSION:
        raise BadScan(f"scan.json is version {entry['version']}; this checker reads version {VERSION}")

    try:
        return build_scan(folder, entry)
    except (KeyError, TypeError, AttributeError) as error:
        raise BadScan(f"scan.json has an entry that is not whole: {error}") from error


def build_scan(folder: Path, entry: dict) -> Scan:
    return Scan(
        folder, entry["game"], entry["scene"], [read_zone(entry, zone) for zone in entry["zones"]],
        [read_shot(folder, shot) for shot in entry["shots"]], entry.get("view") or "side", entry.get("takenAt") or "",
        entry.get("tile"), pictures=entry.get("pictures"), **vars(read_places(entry, None, entry.get("walk"))),
    )
