import hashlib
import json
from pathlib import Path

from pixelize.home import write_whole

FOLDER = "waiting"
MOST_WAITING = 200


def by_age(folder: Path) -> list[Path]:
    return sorted((folder / FOLDER).glob("*.json"), key=lambda path: path.stat().st_mtime)


# A report made while Pixelize is closed waits on disk for its next start. Only the newest of each
# art waits, as the page shows no older one.
def leave_waiting(folder: Path, report: dict) -> None:
    name = hashlib.sha256(json.dumps([report["agent"], report["art"]]).encode()).hexdigest()[:24]
    write_whole(folder / FOLDER / f"{name}.json", json.dumps(report).encode())
    for path in by_age(folder)[:-MOST_WAITING]:
        path.unlink(missing_ok=True)


def take_waiting(folder: Path) -> list[tuple[float, bytes]]:
    taken = []
    for path in by_age(folder):
        taken.append((path.stat().st_mtime, path.read_bytes()))
        path.unlink()

    return taken
