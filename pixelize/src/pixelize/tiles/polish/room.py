from array import array
from dataclasses import replace

from pixelize.tiles.art import empty
from pixelize.tiles.decor import lay_decor
from pixelize.tiles.painted import NUMBER, words_of
from pixelize.tiles.polish.polisher import Polisher
from pixelize.tiles.polish.shaded import share_of, unshaded
from pixelize.tiles.records import TileSet
from pixelize.tiles.room.draw import draw_room
from pixelize.tiles.room.wear import Wear


# Which file each part the room is laid with comes from.
def wear_names(files: list[str]) -> dict[str, str]:
    if "cover" not in files:
        return {name: name for name in files}

    names = {"kit": "bare-kit", "mat": "bare-mat", "dressed": "mat"}

    return names | {name: name for name in ("fill", "fringe", "cover", "corner") if name in files}


# The room laid with the numbers of the pixels, so each of its pixels says which one it shows.
class RoomNumbers:
    def __init__(self, polisher: Polisher, tiles: TileSet, wear: Wear, files: list[str]) -> None:
        self.polisher, self.tiles, self.wear, self.names = polisher, tiles, wear, wear_names(files)
        self.room = draw_room(wear, tiles.room)
        self.ground, self.whole = (self.numbers(is_whole) for is_whole in (False, True))
        self.decor, self.beside = (self.decor_numbers(is_whole) for is_whole in (False, True))

    def numbers(self, is_whole: bool) -> array:
        parts = {part: self.polisher.numbers_picture(name, is_whole) for part, name in self.names.items()}

        return words_of(draw_room(replace(self.wear, **parts), self.tiles.room).ground)

    def decor_numbers(self, is_whole: bool) -> array:
        size, tiles = self.room.ground.size, self.tiles
        if not tiles.placed:
            return array("I", bytes(size[0] * size[1] * 4))

        sheet = self.polisher.numbers_picture("decor", is_whole)

        return words_of(lay_decor(empty(*size), sheet, tiles.decor, tiles.placed))

    # The pixel that shows there, or else the one a new pixel would belong to: of what was laid there last, which is
    # clear there, and only then of a plant beside it.
    def number_at(self, at: int) -> int:
        looked = self.decor, self.ground, self.whole, self.beside

        return next((words[at] & NUMBER for words in looked if words[at] >> 24), 0)

    def colour_for(self, at: int, word: int, own: list[int]) -> int:
        if self.decor[at] >> 24 or not self.ground[at] >> 24:
            return word

        x, y = at % self.room.ground.width, at // self.room.ground.width
        ground, shown = (image.getpixel((x, y))[:3] for image in (self.room.ground, self.room.image))

        return unshaded(word, share_of(ground, shown, self.wear.shade), self.wear.shade, own)


def own_colours(polisher: Polisher) -> list[int]:
    return sorted({word for word in polisher.colours[1:len(polisher.sheet) + 1] if word >> 24})
