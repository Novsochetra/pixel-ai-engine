from scene_checker.boxes import cell_boxes
from scene_checker.checks.pixel_grid import SIDE, sizes, usual
from scene_checker.checks.reason import PartlyChecked
from scene_checker.marks import Mark, mark_on
from scene_checker.scan import Scan, Shot

FINER = "Something is drawn finer than the pixels of the game. A picture of the scan cannot show the place."
UNTOLD = "The game does not say for each picture if something is drawn finer than its pixels."


def words(size: float, normal: float) -> str:
    if size < normal:
        return f"The pixels here are {normal / size:.2g} times smaller than in the rest of the scene."

    return f"The pixels here are {size / normal:.2g} times larger than in the rest of the scene."


def unseen(shots: list[Shot]) -> str:
    if any(shot.finer for shot in shots):
        return FINER

    return UNTOLD if any(shot.finer is None for shot in shots) else ""


def find(scan: Scan) -> list[Mark]:
    marks, shots = [], scan.best_shots("plain", "full", "ground")
    for shot in shots:
        found = sizes(shot.picture())
        normal = usual(found)
        for size in sorted(set(found.values()) - {normal}):
            boxes = cell_boxes([cell for cell, one in found.items() if one == size], SIDE)
            marks += [mark_on(box.moved(shot.box.x, shot.box.y), "pixel-size", words(size, normal), sure="high",
                              zone=shot.zone)
                      for box in boxes]

    why = unseen(shots)
    if why:
        raise PartlyChecked(why, marks)

    return marks
