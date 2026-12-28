from scene_checker.checks.reason import CannotCheck, PartlyChecked
from scene_checker.marks import Mark, mark_on
from scene_checker.scan import Scan

BOTH = "no painting and no Pixelize run"
PAINTING = "no painting"
PIXELIZED = "no Pixelize run"
NAMED = 3
NOWHERE = "{count} pictures with no painting or no Pixelize run have no known place, for example {names}."
NO_RECORD = "The game keeps no record of where its {count} pictures come from."


def missing(picture: dict) -> str | None:
    lacks_painting, lacks_run = not picture.get("painting"), not picture.get("pixelized")
    if lacks_painting and lacks_run:
        return BOTH

    return PAINTING if lacks_painting else PIXELIZED if lacks_run else None


def find(scan: Scan) -> list[Mark]:
    if scan.pictures is None:
        raise CannotCheck("The game does not say where its pictures come from.")

    if scan.pictures and all(missing(picture) == BOTH for picture in scan.pictures):
        raise CannotCheck(NO_RECORD.format(count=len(scan.pictures)))

    marks, nowhere = [], []
    for picture in scan.pictures:
        lacks = missing(picture)
        if lacks is None:
            continue

        used = [thing for thing in scan.things or [] if thing.picture == picture["name"]]
        if not used:
            nowhere.append(picture["name"])
            continue

        often = f" It is used {len(used)} times." if len(used) > 1 else ""
        marks.append(mark_on(used[0].box, "source", f"The picture {picture['name']} has {lacks} on record.{often}",
                             sure="high", thing=used[0].id))

    if nowhere:
        raise PartlyChecked(NOWHERE.format(count=len(nowhere), names=", ".join(nowhere[:NAMED])), marks)

    return marks
