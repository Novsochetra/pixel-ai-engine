import re
import tempfile
from pathlib import Path

from pixelize.home import write_whole
from pixelize.palettes import NO_PALETTE, PALETTES

# A name is a file's name too: nothing a computer would refuse, or that leads to another folder.
NAME = re.compile(r"""[^\s./\\:*?"<>|\x00-\x1f][^/\\:*?"<>|\x00-\x1f]{0,39}""")
CODE = re.compile(r"#?([0-9a-fA-F]{6})")
GIMP_ROW = re.compile(r"\s*(\d{1,3})\s+(\d{1,3})\s+(\d{1,3})(?:\s.*)?")
FOLDER = "palettes"
MOST = 256

Codes = tuple[str, ...]


# A .hex file, one colour in each row as Lospec gives them, or a GIMP .gpl file.
def codes_in(text: str) -> Codes:
    found = []
    for row in text.splitlines():
        code, numbers = CODE.fullmatch(row.strip()), GIMP_ROW.fullmatch(row)
        if code:
            found.append(code[1].lower())
        elif numbers and all(int(number) < 256 for number in numbers.groups()):
            found.append("".join(f"{int(number):02x}" for number in numbers.groups()))

    return tuple(dict.fromkeys(found))[:MOST]


def is_free_name(name: str) -> bool:
    return bool(NAME.fullmatch(name)) and name.lower() not in (NO_PALETTE, *PALETTES)


# The user's own sets of colours, one .hex file each, so other tools read them too.
class OwnPalettes:
    # Without a folder of its own (a server on trial) they go when the computer clears its temporary files.
    def __init__(self, folder: Path | None = None) -> None:
        self.folder = folder or Path(tempfile.mkdtemp(prefix="pixelize-palettes-"))

    def path(self, name: str) -> Path:
        return self.folder / f"{name}.hex"

    def codes(self, name: str) -> Codes | None:
        try:
            return codes_in(self.path(name).read_text()) or None if is_free_name(name) else None
        except OSError:
            return None

    def names(self) -> list[str]:
        return sorted((path.stem for path in self.folder.glob("*.hex") if self.codes(path.stem)), key=str.lower)

    def save(self, name: str, codes: Codes) -> None:
        write_whole(self.path(name), "".join(f"{code}\n" for code in codes).encode())

    def remove(self, name: str) -> None:
        self.path(name).unlink(missing_ok=True)
