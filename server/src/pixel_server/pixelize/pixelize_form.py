from pathlib import Path

from pixel_data.dashboard.studio import PALETTES, Invalid, number, one_of
from pixelize.convert import DEFAULT_COLOURS
from pixelize.palettes import Colours

from pixel_server.pixelize.pictures import FOLDER, LARGEST_PICTURE, PICTURE_LIMIT
from pixel_server.pixelize.pixelized import Settings

COLOURS = {"min": 2, "max": 256, "default": DEFAULT_COLOURS}
# "auto" follows the picture's own pixels; a width is for a picture with none, such as a photo.
WIDTHS = ["auto", "64", "96", "128", "160", "192", "256", "320"]
WIDEST = 1024
BACKGROUNDS = {"keep": "Keep", "clear": "Transparent"}


def width_label(width: str) -> str:
    return "Its own pixels" if width == "auto" else f"{width} pixels wide"


def pixelize_options() -> dict:
    return {
        "palettes": [{"value": value, "label": label} for value, label in PALETTES.items()],
        "colours": COLOURS,
        "widths": [{"value": width, "label": width_label(width)} for width in WIDTHS],
        "backgrounds": [{"value": value, "label": label} for value, label in BACKGROUNDS.items()],
        "largestUpload": LARGEST_PICTURE,
        "uploadLimit": PICTURE_LIMIT,
        "defaults": {"colours": DEFAULT_COLOURS, "palette": "none", "width": "auto", "background": "keep"},
    }


def picture_path(data: Path, value) -> Path:
    path = data / FOLDER / str(value)

    if not isinstance(value, str) or "/" in value or ".." in value or not path.is_file():
        raise Invalid("Choose a picture, or add one.")

    return path


def width_of(value) -> int | None:
    text = str(value if value is not None else "auto")

    return None if text == "auto" else number(text, 8, WIDEST, "Width")


# The same checks the form makes before it sends, so a hand-written request is refused the same way.
def read_form(data: Path, form: dict) -> tuple[Path, Settings]:
    picture = picture_path(data, form.get("picture"))
    palette = one_of(str(form.get("palette", "none")), PALETTES, "palette")
    colours = number(str(form.get("colours", DEFAULT_COLOURS)), COLOURS["min"], COLOURS["max"], "Max colours")
    background = one_of(str(form.get("background", "keep")), BACKGROUNDS, "background")

    return picture, Settings(width_of(form.get("width")), Colours(palette, colours), background == "clear")
