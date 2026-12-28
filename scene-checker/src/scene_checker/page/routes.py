from dataclasses import asdict
from pathlib import Path
from threading import Lock

from scene_checker.boxes import Box
from scene_checker.deciding import Refused, circle, decide, remove_circle
from scene_checker.marks import read_report, report_entry
from scene_checker.reading import read_scan
from scene_checker.scan import Scan, Shot


class Scans:
    def __init__(self, folders: list[Path]):
        self.folders = folders
        # Two quick presses must not write one marks.json at the same time.
        self.writing = Lock()

    def folder(self, number: object) -> Path:
        try:
            place = int(str(number))
        except ValueError:
            place = -1

        if not 0 <= place < len(self.folders):
            raise Refused("There is no such scan.")

        return self.folders[place]

    def listed(self) -> list[dict]:
        entries = []
        for number, folder in enumerate(self.folders):
            scan = read_scan(folder)
            waiting = sum(mark.state == "open" for mark in read_report(folder).marks)
            entries.append({"scan": number, "game": scan.game, "scene": scan.scene, "open": waiting})

        return entries

    def shown(self, number: object) -> dict:
        folder = self.folder(number)
        scan = read_scan(folder)

        return {"game": scan.game, "scene": scan.scene, "takenAt": scan.taken_at,
                "zones": [{"id": zone.id, "name": zone.name, **asdict(zone.box)} for zone in scan.zones],
                "shots": [shot_entry(at, shot) for at, shot in enumerate(scan.shots)],
                "report": report_entry(read_report(folder))}

    def picture(self, number: object, shot: object) -> bytes:
        scan: Scan = read_scan(self.folder(number))
        chosen = next((one for at, one in enumerate(scan.shots) if str(at) == shot), None)
        if chosen is None:
            raise Refused("There is no such picture.")

        return chosen.path.read_bytes()

    def act(self, action: str, body: dict) -> dict:
        folder = self.folder(body.get("scan"))
        with self.writing:
            if action == "state":
                return asdict(decide(folder, str(body.get("id")), str(body.get("state"))))

            if action == "remove":
                remove_circle(folder, str(body.get("id")))
                return {}

            if action == "circle":
                return asdict(circle(folder, box_from(body), str(body.get("words") or ""),
                                     str(body.get("zone") or "")))

        raise Refused("There is no such action.")


def shot_entry(number: int, shot: Shot) -> dict:
    return {"shot": number, "zone": shot.zone, "kind": shot.kind, **asdict(shot.box)}


def box_from(body: dict) -> Box:
    try:
        return Box(*(round(float(body[name])) for name in ("x", "y", "width", "height")))
    except (KeyError, TypeError, ValueError, OverflowError):
        raise Refused("The circle has no place.") from None
