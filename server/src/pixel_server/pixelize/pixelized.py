import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from PIL import Image
from pixel_data.dashboard.studio import PALETTES
from pixelize.convert import Options, pixelize
from pixelize.palettes import Colours

from pixel_server.library.urls import file_url

FOLDER = "pixelized"
SETTINGS = "pixelized.json"


@dataclass(frozen=True)
class Settings:
    width: int | None
    colours: Colours
    clear: bool


def free_folder(data: Path, picture: Path) -> Path:
    base = data / FOLDER / picture.stem
    folder, number = base, 1

    while folder.exists():
        number += 1
        folder = base.with_name(f"{base.name}-{number}")

    return folder


# Each run is a folder of its own, with a copy of the picture, so one is deleted whole and never
# loses its original when the picture is pixelized again with other settings.
def make_pixelized(data: Path, picture: Path, settings: Settings, now: datetime) -> dict:
    original = Image.open(picture)
    result = pixelize(original, Options(settings.width, settings.colours, settings.clear))
    folder = free_folder(data, picture)
    folder.mkdir(parents=True)

    original.save(folder / "original.png")
    result.image.save(folder / "pixel.png")
    width, height = result.image.size
    record = {
        "picture": picture.name, "created_at": now.isoformat(timespec="seconds"),
        "width": width, "height": height, "pixel": result.pixel,
        "colours": len({pixel for pixel in result.image.get_flattened_data() if pixel[3]}),
        "settings": {"width": settings.width, "palette": settings.colours.palette,
                     "colours": settings.colours.most, "clear": settings.clear},
    }
    (folder / SETTINGS).write_text(json.dumps(record, indent=2))

    return pixelized_entry(folder.name, record)


def pixelized_entry(folder: str, record: dict) -> dict:
    return {
        "folder": folder,
        "picture": record["picture"],
        "createdAt": record["created_at"],
        "width": record["width"],
        "height": record["height"],
        "colours": record["colours"],
        "pixel": record["pixel"],
        "settings": record["settings"],
        "palette": PALETTES.get(record["settings"]["palette"], record["settings"]["palette"]),
        "pictures": [
            {"label": "Pixel art", "src": file_url(FOLDER, f"{folder}/pixel.png")},
            {"label": "Original", "src": file_url(FOLDER, f"{folder}/original.png")},
        ],
    }


def pixelized_list(data: Path) -> dict:
    folder = data / FOLDER
    records = [(path.parent.name, json.loads(path.read_text())) for path in folder.glob(f"*/{SETTINGS}")]
    records.sort(key=lambda entry: entry[1]["created_at"], reverse=True)

    return {"pixelized": [pixelized_entry(name, record) for name, record in records]}
