from collections.abc import Callable
from typing import NamedTuple

from PIL import Image

from pixelize.app.agents import LONGEST_NAME, words
from pixelize.app.api import Refused
from pixelize.own_palettes import OwnPalettes
from pixelize.scenes.order import layers_in
from pixelize.scenes.pictures import Keep
from pixelize.scenes.records import FARTHEST, GROUPS, LAYERS, PICTURES, Entity, Scene, copied

Box = tuple[int, int, int, int]


class Tools(NamedTuple):
    keep: Keep
    open_look: Callable[[str], Image.Image]
    own: OwnPalettes


# A copy of a scene's tables that the edits of one step change. The scene takes it when all of them went well.
class Work:
    def __init__(self, scene: Scene, who: str, tools: Tools) -> None:
        self.who = who
        self.tables = copied(scene.tables)
        self.next_id = scene.next_id
        self.keep, self.open_look, self.own = tools
        # The layers and groups the step made, and those it changed, for whoever asked.
        self.made: list[int] = []
        self.touched: set[int] = set()

    def add(self, table: str, row: Entity) -> int:
        number = self.next_id
        self.next_id += 1
        self.tables[table][number] = row

        return number

    def change(self, table: str, number: int, **fields: object) -> None:
        self.tables[table][number] = {**self.tables[table][number], **fields}
        self.touched.add(number)

    def row(self, table: str, number: object) -> Entity:
        if not isinstance(number, int) or number not in self.tables[table]:
            raise Refused(f"There is no {table[:-1]} {number} in this scene.")

        return self.tables[table][number]

    # A group's number stands for the group, so it can be moved, hidden or copied as one.
    def chosen(self, given: dict) -> list[int]:
        numbers = given.get("layers")
        if not isinstance(numbers, list) or not numbers:
            raise Refused("Say which layers or groups, by their numbers.")

        for number in numbers:
            is_known = isinstance(number, int) and (number in self.tables[LAYERS] or number in self.tables[GROUPS])
            if not is_known:
                raise Refused(f"There is no layer or group {number} in this scene.")

        return list(dict.fromkeys(numbers))

    def chosen_layers(self, given: dict) -> list[int]:
        found = [layer for number in self.chosen(given) for layer in layers_in(self.tables, number)]

        return list(dict.fromkeys(found))

    def is_locked(self, number: int) -> bool:
        if number in self.tables[GROUPS]:
            return self.tables[GROUPS][number]["is_locked"] or any(map(self.is_locked, layers_in(self.tables, number)))

        layer = self.tables[LAYERS][number]
        group = self.tables[GROUPS].get(layer["group"], {})

        return bool(layer["is_locked"] or group.get("is_locked"))

    def check_free(self, numbers: list[int]) -> None:
        locked = next((number for number in numbers if self.is_locked(number)), None)
        if locked is not None:
            row = self.tables[LAYERS].get(locked) or self.tables[GROUPS][locked]
            raise Refused(f"{row['name']} ({locked}) is locked. Unlock it first.")

    def box(self, number: int) -> Box:
        boxes = []
        for layer in layers_in(self.tables, number):
            row = self.tables[LAYERS][layer]
            picture = self.tables[PICTURES][row["picture"]]
            boxes.append((row["x"], row["y"], row["x"] + picture["width"], row["y"] + picture["height"]))

        lefts, tops, rights, bottoms = zip(*boxes, strict=True)

        return min(lefts), min(tops), max(rights), max(bottoms)


def whole_number(value: object, what: str, low: int = -FARTHEST, high: int = FARTHEST) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or not low <= value <= high:
        raise Refused(f"{what} must be a whole number from {low} to {high}.")

    return value


def spot(value: object, what: str) -> tuple[int, int]:
    if not isinstance(value, list) or len(value) != 2:
        raise Refused(f"{what} must be [x, y].")

    return whole_number(value[0], what), whole_number(value[1], what)


def name_in(given: dict, otherwise: str = "") -> str:
    name = words(given.get("name"), LONGEST_NAME) or otherwise
    if not name:
        raise Refused("Give it a name.")

    return name


def yes_or_no(value: object, what: str) -> bool:
    if not isinstance(value, bool):
        raise Refused(f"{what} must be true or false.")

    return value
