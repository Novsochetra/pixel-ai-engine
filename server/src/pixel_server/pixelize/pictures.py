import io
import re
from datetime import datetime
from pathlib import Path

from PIL import Image, UnidentifiedImageError
from pixel_data.dashboard.studio import Invalid

from pixel_server.library.urls import file_url

# Pictures to pixelize come from image models and ChatGPT at up to about 2,200 pixels a side, and
# Krea and others save WebP or JPEG, so this takes more than the sprite uploads of Animate.
LARGEST_PICTURE = 4096
PICTURE_LIMIT = 20_000_000
TYPES = {"image/png": "PNG", "image/jpeg": "JPEG", "image/webp": "WEBP"}
FOLDER = "pictures"
STAMP = re.compile(r"^\d{8}-\d{6}-")


# Shown with its words apart: the file name joins them with hyphens to stay a safe name.
def picture_entry(path: Path) -> dict:
    label = STAMP.sub("", path.stem).replace("-", " ")

    return {"value": path.name, "label": label, "src": file_url(FOLDER, path.name)}


def picture_list(data: Path) -> dict:
    folder = data / FOLDER
    paths = sorted(folder.glob("*.png"), reverse=True) if folder.is_dir() else []

    return {"pictures": [picture_entry(path) for path in paths]}


def opened(body: bytes) -> Image.Image:
    try:
        picture = Image.open(io.BytesIO(body))
        picture.load()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise Invalid("The file is not a picture. Add a PNG, JPEG or WebP.") from None

    if picture.format not in TYPES.values():
        raise Invalid("Add a PNG, JPEG or WebP.")

    if max(picture.size) > LARGEST_PICTURE:
        raise Invalid(f"The picture is {picture.width} x {picture.height}. Add one of at most "
                      f"{LARGEST_PICTURE} pixels a side.")

    return picture


# Kept as a PNG whatever it came as, so the browser and the pixelizer read every one the same way.
def save_picture(data: Path, filename: str, body: bytes, now: datetime) -> dict:
    picture = opened(body)
    stem = re.sub(r"[^a-z0-9]+", "-", Path(filename).stem.lower()).strip("-")[:40] or "picture"
    folder = data / FOLDER
    folder.mkdir(parents=True, exist_ok=True)

    path = folder / f"{now:%Y%m%d-%H%M%S}-{stem}.png"
    number = 1
    while path.exists():
        number += 1
        path = folder / f"{now:%Y%m%d-%H%M%S}-{stem}-{number}.png"

    picture.convert("RGBA").save(path)

    return picture_entry(path)
