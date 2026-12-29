from functools import lru_cache
from pathlib import Path

from pixelize.scenes.draw import Wanted, is_shown
from pixelize.scenes.pictures import MOST_COLOURS
from pixelize.scenes.records import LAYERS, PICTURES, Scene
from pixelize.scenes.shelf import Shelf, opened

FOR_GAME = Wanted((0, 0, 0, 0), has_guides=False)
KNOWN_AT_ONCE = 4000

Colour = tuple[int, int, int]


# A kept file never changes, so its colours are counted once. A painting's are none of the scene's yet.
@lru_cache(KNOWN_AT_ONCE)
def colours_in(path: Path) -> frozenset[Colour]:
    used = opened(path).getcolors(MOST_COLOURS + 1) or []

    return frozenset(colour[:3] for _, colour in used if colour[3])


# The looks of what the game gets: no guides, nothing hidden.
def pictures_for_game(scene: Scene) -> set[str]:
    pictures = {row["picture"] for number, row in scene.tables[LAYERS].items() if is_shown(scene, number, FOR_GAME)}

    return {scene.tables[PICTURES][picture]["look"] for picture in pictures}


def scene_colours(scene: Scene, shelf: Shelf) -> set[Colour]:
    return set().union(*(colours_in(shelf.path(scene.number, look)) for look in pictures_for_game(scene)))
