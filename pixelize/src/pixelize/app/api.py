import base64
import io
import json
from urllib.parse import parse_qs

from PIL import Image, UnidentifiedImageError

from pixelize.convert import DEFAULT_COLOURS, Options, pixelize
from pixelize.palettes import FEWEST_COLOURS, NO_PALETTE, PALETTES, Colours

MOST_COLOURS = 256
LARGEST_SIDE = 4096
SIZE_LIMIT = 20_000_000
WIDTHS = [64, 96, 128, 160, 192, 256, 320]
NAMES = {"1-bit": "1-bit", "game-boy": "Game Boy", "cga": "CGA", "pico-8": "PICO-8",
         "commodore-64": "Commodore 64", "zx-spectrum": "ZX Spectrum", "nes": "NES"}


class Refused(ValueError):
    pass


def read_object(body: bytes) -> dict:
    try:
        value = json.loads(body)
    except ValueError:
        value = None

    if not isinstance(value, dict):
        raise Refused("Send a JSON object.")

    return value


def options() -> dict:
    palettes = [{"value": NO_PALETTE, "label": "None", "colours": []}]
    palettes += [{"value": name, "label": f"{NAMES[name]} ({len(codes)})", "colours": [f"#{code}" for code in codes]}
                 for name, codes in PALETTES.items()]

    return {
        "palettes": palettes,
        "colours": {"min": FEWEST_COLOURS, "max": MOST_COLOURS, "default": DEFAULT_COLOURS},
        "widths": WIDTHS,
        "largestSide": LARGEST_SIDE,
        "sizeLimit": SIZE_LIMIT,
    }


def whole(text: str, low: int, high: int, what: str) -> int:
    if not text.isdigit() or not low <= int(text) <= high:
        raise Refused(f"{what} must be a whole number from {low} to {high}.")

    return int(text)


# The settings come in the address, as the picture is the whole body of the request.
def read_settings(query: str) -> Options:
    fields = {name: values[-1] for name, values in parse_qs(query).items()}
    palette = fields.get("palette", NO_PALETTE)
    if palette != NO_PALETTE and palette not in PALETTES:
        raise Refused("Pick a palette from the list.")

    colours = whole(fields.get("colours", str(DEFAULT_COLOURS)), FEWEST_COLOURS, MOST_COLOURS, "Max colours")
    width = fields.get("width", "auto")
    across = None if width == "auto" else whole(width, 8, LARGEST_SIDE, "Width")

    return Options(across, Colours(palette, colours), fields.get("background") == "clear")


def read_picture(body: bytes) -> Image.Image:
    try:
        picture = Image.open(io.BytesIO(body))
        picture.load()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise Refused("That file is not a picture. Open a PNG, JPEG or WebP.") from None

    if max(picture.size) > LARGEST_SIDE:
        raise Refused(f"The picture is {picture.width} x {picture.height}; open one of at most {LARGEST_SIDE} "
                      "pixels a side.")

    return picture


def png_url(image: Image.Image) -> str:
    body = io.BytesIO()
    image.save(body, "PNG")

    return "data:image/png;base64," + base64.b64encode(body.getvalue()).decode()


def pixelize_request(query: str, body: bytes) -> dict:
    settings = read_settings(query)
    result = pixelize(read_picture(body), settings)
    width, height = result.image.size

    return {
        "width": width,
        "height": height,
        "pixel": result.pixel,
        "colours": len({pixel for pixel in result.image.get_flattened_data() if pixel[3]}),
        "png": png_url(result.image),
    }
