from array import array
from collections.abc import Iterable

from PIL import Image

from pixelize.tiles.making import Cut
from pixelize.tiles.painted import SOLID, picture_from, words_of
from pixelize.tiles.polish.trace import trace

SHEET = "pixels"


# What is clear has no colour, so two clear pixels are always the same.
def plain(words: Iterable[int]) -> array:
    return array("I", [word if word >> 24 else 0 for word in words])


# A set's pixels, each once, with the touch-ups on them. All its pictures are laid out from these, so a touched
# pixel changes at every place that shows it, and the cuts stay as they were.
class Polisher:
    def __init__(self, sheet: Image.Image, cut: Cut) -> None:
        self.size, self.cut = sheet.size, cut
        self.sheet = plain(words_of(sheet))
        self.raw = array("I", [0, *self.sheet])
        self.trace = trace(self.sheet, self.raw, self.size, cut)

        last = max(self.trace.last, *(max(numbers) for numbers in self.trace.numbers.values()))
        self.raw.extend(bytes(last + 1 - len(self.raw)))
        for number, word in self.trace.own.items():
            self.raw[number] = word

        self.colours = array("I", self.raw)

    def names(self) -> list[str]:
        return [SHEET, *self.trace.numbers]

    def size_of(self, name: str) -> tuple[int, int]:
        return self.size if name == SHEET else self.trace.sizes[name]

    def numbers_of(self, name: str) -> array:
        return array("I", range(1, len(self.sheet) + 1)) if name == SHEET else self.trace.numbers[name]

    # A pixel that comes or goes lets another one show, so then it is traced again which one each place shows.
    def touch(self, changes: dict[int, int]) -> None:
        last = self.trace.last
        is_moved = any(number <= last and (word >> 24 > 0) != (self.colours[number] >> 24 > 0)
                       for number, word in changes.items())
        for number, word in changes.items():
            self.colours[number] = word

        if is_moved:
            self.trace = trace(self.sheet, self.colours, self.size, self.cut)

    def touched(self) -> dict[int, int]:
        return {i: word for i, (word, raw) in enumerate(zip(self.colours, self.raw, strict=True)) if word != raw}

    def picture(self, name: str) -> Image.Image:
        colours = self.colours

        return picture_from(array("I", [colours[number] for number in self.numbers_of(name)]), self.size_of(name))

    # The numbers in place of the colours: solid where the picture is, or all over, to find what could be drawn on.
    def numbers_picture(self, name: str, is_whole: bool) -> Image.Image:
        colours = self.colours
        words = [number | (SOLID if is_whole or colours[number] >> 24 else 0) for number in self.numbers_of(name)]

        return picture_from(array("I", words), self.size_of(name))
