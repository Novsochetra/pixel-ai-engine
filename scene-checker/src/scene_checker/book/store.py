import json
import shutil
from dataclasses import asdict, dataclass, replace
from io import BytesIO
from pathlib import Path

from PIL import Image
from pixelize.home import write_whole

from scene_checker.boxes import Box
from scene_checker.memory import file_name, home

CLOSE_UP = "close-up.png"
FIXED = "fixed.png"
ENTRY = "entry.json"


@dataclass(frozen=True)
class Page:
    id: str
    words: str
    # Where the picture is from, as game/scene/place, so a test can leave its own place out.
    source: str
    fault: str = ""
    material: str = ""
    spot: tuple[int, int, int, int] | None = None


def folder_of(kind: str) -> Path:
    return home() / "book" / kind


def png(image: Image.Image) -> bytes:
    body = BytesIO()
    image.save(body, "PNG")

    return body.getvalue()


def add_page(kind: str, page: Page, close_up: Image.Image, fixed: Image.Image | None = None) -> Page:
    taken = {path.name for path in folder_of(kind).glob("*")}
    name = start = file_name(page.id)
    count = 2
    while name in taken:
        name = f"{start}-{count}"
        count += 1

    page = replace(page, id=name)
    folder = folder_of(kind) / name
    write_whole(folder / CLOSE_UP, png(close_up))
    if fixed:
        write_whole(folder / FIXED, png(fixed))
    write_whole(folder / ENTRY, json.dumps(asdict(page), indent=2, ensure_ascii=False).encode())

    return page


def pages(kind: str) -> list[Page]:
    entries = (json.loads(path.read_text()) for path in sorted(folder_of(kind).glob(f"*/{ENTRY}")))

    return [Page(**{**entry, "spot": tuple(entry["spot"]) if entry["spot"] else None}) for entry in entries]


def picture(kind: str, page: Page, name: str = CLOSE_UP) -> Image.Image | None:
    path = folder_of(kind) / page.id / name
    if not path.is_file():
        return None

    with Image.open(path) as image:
        return image.convert("RGBA")


def add_fixed(page: Page, fixed: Image.Image) -> None:
    write_whole(folder_of("bad") / page.id / FIXED, png(fixed))


def remove_page(kind: str, page_id: str) -> None:
    folder = folder_of(kind) / file_name(page_id)
    if (folder / ENTRY).is_file():
        shutil.rmtree(folder)


def spot_in(view: Box, box: Box) -> tuple[int, int, int, int]:
    return (box.x - view.x, box.y - view.y, box.width, box.height)
