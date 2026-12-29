import json
import shutil
from functools import lru_cache
from pathlib import Path

from PIL import Image

from pixelize.home import write_whole
from pixelize.scenes.records import PICTURES, Scene, kept, read_scene

INDEX = "scene.json"
OPEN_AT_ONCE = 400


@lru_cache(OPEN_AT_ONCE)
def opened(path: Path) -> Image.Image:
    return Image.open(path).convert("RGBA")


# Keeps each scene in a folder of its own: its layers, and the pictures they show.
class Shelf:
    def __init__(self, folder: Path) -> None:
        self.folder = folder

    def path(self, number: int, look: str) -> Path:
        return self.folder / str(number) / "pictures" / f"{look}.png"

    def save(self, scene: Scene) -> None:
        write_whole(self.folder / str(scene.number) / INDEX, json.dumps(kept(scene)).encode())

    def keep_look(self, number: int, look: str, png: bytes) -> None:
        path = self.path(number, look)
        if not path.exists():
            write_whole(path, png)

    # A copy, as whoever asks may draw on it.
    def look(self, number: int, look: str) -> Image.Image:
        return opened(self.path(number, look)).copy()

    def png(self, number: int, look: str) -> bytes | None:
        path = self.path(number, look)

        return path.read_bytes() if look.isalnum() and path.is_file() else None

    def remove(self, number: int) -> None:
        shutil.rmtree(self.folder / str(number), ignore_errors=True)

    # Undo steps end when Pixelize stops, and with them the need for pictures no layer shows.
    def drop_unused(self, scene: Scene) -> None:
        used = {row["look"] for row in scene.tables[PICTURES].values()}
        for path in (self.folder / str(scene.number) / "pictures").glob("*.png"):
            if path.stem not in used:
                path.unlink()

    def load(self) -> list[Scene]:
        found = []
        for path in self.folder.glob(f"*/{INDEX}"):
            try:
                found.append(read_scene(json.loads(path.read_bytes())))
            except (OSError, ValueError, KeyError, TypeError) as error:
                print(f"Pixelize could not read the scene in {path}: {error}")
                continue

            self.drop_unused(found[-1])

        return sorted(found, key=lambda scene: scene.number)
