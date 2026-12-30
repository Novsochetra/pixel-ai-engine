import io
import json
import zipfile

from PIL import Image

from pixelize.app.api import Refused
from pixelize.scenes.pictures import as_png, read_png


def checked(sheet: Image.Image, frames: list) -> list:
    if not isinstance(frames, list) or not 1 <= len(frames) <= 512:
        raise Refused("Choose between 1 and 512 frames.")

    boxes = []
    total = 0
    for frame in frames:
        keys = ("x", "y", "width", "height", "ms")
        if not isinstance(frame, dict) or any(type(frame.get(key)) is not int for key in keys):
            raise Refused("Use whole numbers for frame bounds and timing.")

        x, y, w, h, ms = (frame[key] for key in keys)
        total += w * h
        if (min(x, y) < 0 or min(w, h) < 1 or x + w > sheet.width or y + h > sheet.height
                or not 10 <= ms <= 10000 or total > 16_777_216):
            raise Refused("Check frame bounds, timing and the 16 megapixel animation limit.")

        boxes.append((x, y, x + w, y + h))

    return boxes


def indexed(frame: Image.Image) -> Image.Image:
    result = frame.convert("RGB").quantize(255, dither=Image.Dither.NONE)
    result.putpalette(result.getpalette()[:765] + [0, 0, 0])
    result.paste(255, mask=frame.getchannel("A").point(lambda a: 255 if a < 128 else 0))
    return result


def animation(given: dict) -> tuple[bytes, str]:
    png, frames, kind = given.get("png"), given.get("frames"), given.get("format")
    if not isinstance(png, str) or kind not in ("gif", "webp", "zip"):
        raise Refused("Send a PNG and choose GIF, WebP or ZIP.")

    sheet = read_png(png.removeprefix("data:image/png;base64,")).convert("RGBA")
    boxes = checked(sheet, frames)
    output = io.BytesIO()
    if kind == "zip":
        with zipfile.ZipFile(output, "w") as archive:
            archive.writestr("sheet.png", as_png(sheet))
            archive.writestr("animation.json", json.dumps({"image": "sheet.png", "frames": frames,
                                                       "loop": given.get("loop", True)}, indent=2))

        return output.getvalue(), "application/zip"

    if len({(r - x, b - y) for x, y, r, b in boxes}) != 1:
        raise Refused("Choose equal frame sizes or export the sheet ZIP.")

    images = [sheet.crop(box) for box in boxes]
    # Independent frames preserve alpha even when the encoder crops to a single opaque pixel.
    options = {"lossless": True, "kmin": 0, "kmax": 1}
    if kind == "gif":
        images = list(map(indexed, images))
        options = {"transparency": 255, "background": 255, "disposal": 2, "optimize": False}

    if given.get("loop", True):
        options["loop"] = 0
    elif kind == "webp":
        options["loop"] = 1

    try:
        images[0].save(output, kind.upper(), save_all=True, append_images=images[1:],
                       duration=[frame["ms"] for frame in frames], **options)
    except (OSError, KeyError, ValueError) as error:
        raise Refused(f"Cannot encode {kind}. {error}") from error

    return output.getvalue(), f"image/{kind}"
