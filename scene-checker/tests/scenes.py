import json
import os
import random
from pathlib import Path

from PIL import Image

# Twelve shades of one stone, far enough apart that each step between two of them is a clear one.
STONE = [(70 + 14 * shade, 58 + 12 * shade, 50 + 9 * shade) for shade in range(12)]
SIZE = (384, 216)
FLOOR = 150


def stone(size: tuple[int, int] = SIZE, seed: int = 1, shades: list[tuple[int, int, int]] = STONE) -> Image.Image:
    dice = random.Random(seed)
    image = Image.new("RGB", size)
    image.putdata([dice.choice(shades) for _ in range(size[0] * size[1])])

    return image.convert("RGBA")


def larger(image: Image.Image, times: int) -> Image.Image:
    return image.resize((image.width * times, image.height * times), Image.NEAREST)


# A ground of rough stone under y = FLOOR, clear above it.
def ground_picture(size: tuple[int, int] = SIZE, floor: int = FLOOR) -> Image.Image:
    image = Image.new("RGBA", size)
    image.paste(stone((size[0], size[1] - floor)), (0, floor))

    return image


def shot(name: str, picture: Image.Image, kind: str = "plain", **more) -> dict:
    return {"file": name, "zone": "0", "x": 0, "y": 0, "width": picture.width, "height": picture.height,
            "kind": kind, "finer": 0, "picture": picture, **more}


def write_scan(folder: Path, shots: list[dict], **more) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    for one in shots:
        one["picture"].save(folder / one["file"])

    right = max(one["x"] + one["width"] for one in shots)
    bottom = max(one["y"] + one["height"] for one in shots)
    entry = {"version": 1, "game": "test-game", "scene": "cave", "view": "side", "takenAt": "2026-01-01T00:00:00Z",
             "commit": None, "tile": 16,
             "zones": [{"id": "0", "name": "The cave", "left": 0, "right": right, "top": 0, "bottom": bottom}],
             "shots": [{name: value for name, value in one.items() if name != "picture"} for one in shots], **more}
    (folder / "scan.json").write_text(json.dumps(entry))

    return folder


def block(*box: int, material: str = "stone") -> dict:
    x, y, width, height = box

    return {"x": x, "y": y, "width": width, "height": height, "material": material}


def thing(name: str, box: tuple[int, int, int, int], stands: str | None = "ground", **more) -> dict:
    x, y, width, height = box

    return {"id": name.replace(" ", "-"), "name": name, "picture": None, "x": x, "y": y, "width": width,
            "height": height, "layer": "middle", "stands": stands, **more}


def taken_again(folder: Path) -> None:
    entry = json.loads((folder / "scan.json").read_text())
    (folder / "scan.json").write_text(json.dumps({**entry, "takenAt": "2026-02-02T00:00:00Z"}))
    later = (folder / "marks.json").stat().st_mtime + 5
    os.utime(folder / "scan.json", (later, later))
