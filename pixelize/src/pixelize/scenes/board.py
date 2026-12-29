import time
from collections.abc import Callable
from functools import partial
from threading import Condition

from pixelize.app.api import Refused
from pixelize.own_palettes import OwnPalettes
from pixelize.scenes.colours import scene_colours
from pixelize.scenes.edits.every import carry_out, tidy
from pixelize.scenes.edits.work import Tools, Work
from pixelize.scenes.order import layers_in_order
from pixelize.scenes.pictures import keep_drawn, with_pixels
from pixelize.scenes.records import FACTS, FRAME, LAYERS, NAMES, ONLY, PICTURES, Entity, Scene, Tables, rows
from pixelize.scenes.shelf import Shelf
from pixelize.scenes.steps import Change, Step, Steps, changes

PAGE_WAIT = 25.0
SIZE = {"width": 3840, "height": 216}


# Those to look at after a change. A new picture shows on many layers alike, so one of them is enough.
def layers_changed(step: Step, tables: Tables) -> list[int]:
    layers = [change.number for change in step if change.table == LAYERS and change.new]
    painted = {change.number for change in step if change.table == PICTURES and change.new}
    seen = {tables[LAYERS][number]["picture"] for number in layers}
    first = {row["picture"]: number for number, row in reversed(tables[LAYERS].items())}

    return layers + [first[picture] for picture in sorted(painted - seen) if picture in first]


# Every scene as it is now. Each change says only what it changes and is made here one after the other, so two who
# work on one scene keep each other's work. The page waits here for the next change.
class Board:
    def __init__(self, shelf: Shelf, tell: Callable[[Scene], None], own: OwnPalettes) -> None:
        self.changed = Condition()
        self.shelf, self.tell, self.own = shelf, tell, own
        self.scenes = {scene.number: scene for scene in shelf.load()}
        self.steps = {number: Steps() for number in self.scenes}
        # A page open since before a restart must not meet the number it already has.
        self.version = round(time.time() * 1000)

    def find(self, number: object) -> Scene:
        if not isinstance(number, int) or number not in self.scenes:
            raise Refused("There is no such scene. List them first.")

        return self.scenes[number]

    def add(self, facts: dict, agent: str) -> Scene:
        with self.changed:
            tables: Tables = {table: {} for table in NAMES}
            tables[FACTS][ONLY] = {"folder": "", **SIZE, **FRAME, **facts}
            scene = Scene(max(self.scenes, default=0) + 1, agent, tables, changed=time.time())
            self.scenes[scene.number], self.steps[scene.number] = scene, Steps()
            self.shelf.save(scene)
            self.announce()

            return scene

    def announce(self) -> None:
        self.version += 1
        self.changed.notify_all()

    def edit(self, number: object, edits: object, who: str) -> tuple[Scene, Work]:
        with self.changed:
            scene = self.find(number)
            shelf = self.shelf
            keep, look = partial(shelf.keep_look, scene.number), partial(shelf.look, scene.number)
            work = Work(scene, who, Tools(keep, look, self.own))
            carry_out(work, edits)
            step = changes(scene.tables, work.tables)
            scene.next_id = work.next_id
            if step:
                self.steps[scene.number].record(who, step)
                self.take(scene, work.tables, who)

        if step:
            self.tell(scene)

        return scene, work

    def step_back(self, number: object, move: str, who: str, whose: str) -> tuple[Scene, bool]:
        with self.changed:
            scene = self.find(number)
            tables = getattr(self.steps[scene.number], move)(whose, scene.tables, partial(self.mended, scene.number))
            if tables is None:
                raise Refused(f"There is nothing to {move}.")

            # A layer that somebody changed since stays, and it needs its picture.
            shown = {row["picture"] for row in tables[LAYERS].values()}
            tables[PICTURES] |= {picture: row for picture, row in scene.tables[PICTURES].items()
                                 if picture in shown and picture not in tables[PICTURES]}
            tidy(tables)
            did_change = bool(changes(scene.tables, tables))
            if did_change:
                self.take(scene, tables, who)

        if did_change:
            self.tell(scene)

        return scene, did_change

    def mended(self, number: int, row: Entity, change: Change) -> Entity:
        looks = (each["look"] for each in (row, change.old, change.new))
        now, old, new = (self.shelf.look(number, look) for look in looks)

        return {**row, **keep_drawn(with_pixels(now, old, new), partial(self.shelf.keep_look, number)).row()}

    def take(self, scene: Scene, tables: Tables, who: str) -> None:
        step: Step = changes(scene.tables, tables)
        scene.tables, scene.changed = tables, time.time()
        scene.last = {"agent": who, "layers": layers_changed(step, tables), "at": scene.changed}
        self.shelf.save(scene)
        self.announce()

    def remove(self, scene: Scene) -> None:
        with self.changed:
            self.scenes.pop(scene.number, None)
            self.steps.pop(scene.number, None)
            self.shelf.remove(scene.number)
            self.announce()

    # The layers from the back to the front, with what this one may take back.
    def whole(self, number: object, who: str = "") -> dict:
        with self.changed:
            scene = self.find(number)
            tables = {name: rows(table) for name, table in scene.tables.items() if name not in (FACTS, LAYERS)}
            layers = [{"id": layer, **scene.tables[LAYERS][layer]} for layer in layers_in_order(scene.tables)]

            return {**scene.summary(), **scene.facts, **tables, "layers": layers, "last": scene.last,
                    "colours": len(scene_colours(scene, self.shelf)), "steps": self.steps[scene.number].told(who)}

    def wait(self, seen: int, wait: float = PAGE_WAIT) -> dict:
        with self.changed:
            self.changed.wait_for(lambda: self.version != seen, wait)

            return {"version": self.version, "scenes": [scene.summary() for scene in self.scenes.values()]}
