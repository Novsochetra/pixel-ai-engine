import io
import json
import shutil
from pathlib import Path

from PIL import Image

from pixelize.home import write_whole
from pixelize.tiles.records import MAKING, STUCK, TileSet, read_set

INDEX = "set.json"


# Keeps each set in a folder of its own: its record, its paintings and all its pictures.
class Shelf:
    def __init__(self, folder: Path) -> None:
        self.folder = folder

    def path(self, number: int, name: str) -> Path:
        return self.folder / str(number) / name

    def save(self, tiles: TileSet) -> None:
        write_whole(self.path(tiles.number, INDEX), json.dumps(tiles.summary()).encode())

    def save_picture(self, number: int, name: str, image: Image.Image) -> None:
        body = io.BytesIO()
        image.save(body, "PNG")
        write_whole(self.path(number, f"{name}.png"), body.getvalue())

    def save_file(self, number: int, name: str, body: bytes) -> None:
        write_whole(self.path(number, name), body)

    def picture(self, number: int, name: str) -> Image.Image:
        return Image.open(self.path(number, f"{name}.png")).convert("RGBA")

    def png(self, number: int, name: str) -> bytes | None:
        path = self.path(number, f"{name}.png")

        return path.read_bytes() if path.is_file() else None

    def names(self, number: int, start: str) -> list[str]:
        return sorted(path.stem for path in (self.folder / str(number)).glob(f"{start}*.png"))

    def remove(self, number: int) -> None:
        shutil.rmtree(self.folder / str(number), ignore_errors=True)

    def load(self) -> list[TileSet]:
        found = []
        for path in self.folder.glob(f"*/{INDEX}"):
            try:
                tiles = read_set(json.loads(path.read_bytes()))
            except (OSError, ValueError, KeyError, TypeError):
                continue

            # Nobody goes on with a set that was being made when Pixelize stopped.
            if tiles.state == MAKING:
                tiles.state, tiles.problem = STUCK, "Pixelize stopped while it made this. Make it again."

            found.append(tiles)

        return sorted(found, key=lambda tiles: tiles.number)
