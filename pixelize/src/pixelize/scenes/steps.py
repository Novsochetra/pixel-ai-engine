from collections.abc import Callable
from dataclasses import dataclass

from pixelize.scenes.records import PICTURES, Entity, Tables, copied

MOST_STEPS = 200


@dataclass(frozen=True)
class Change:
    table: str
    number: int
    old: Entity | None
    new: Entity | None

    def turned(self) -> "Change":
        return Change(self.table, self.number, self.new, self.old)


Step = list[Change]
Mend = Callable[[Entity, Change], Entity]


def changes(before: Tables, after: Tables) -> Step:
    return [Change(name, number, before[name].get(number), after[name].get(number))
            for name in after
            for number in {**before[name], **after[name]}
            if before[name].get(number) != after[name].get(number)]


# Only what is still as the step left it goes back: what somebody else changed since stays theirs.
def with_change(row: Entity | None, change: Change) -> Entity | None:
    if change.old is None:
        return row or change.new

    if change.new is None or row is None:
        return None if row == change.old else row

    fields = {name: value for name, value in change.new.items()
              if value != change.old.get(name) and row.get(name) == change.old.get(name)}

    return {**row, **fields}


# A picture both drew on is one row to the tables, but each has their own pixels in it.
def is_drawn_over(row: Entity | None, change: Change) -> bool:
    is_changed = change.table == PICTURES and row and change.old and change.new

    return bool(is_changed) and row["look"] not in (change.old["look"], change.new["look"])


def carried_out(tables: Tables, step: Step, mend: Mend) -> Tables:
    after = copied(tables)
    for change in step:
        row = after[change.table].get(change.number)
        row = mend(row, change) if is_drawn_over(row, change) else with_change(row, change)
        if row is None:
            after[change.table].pop(change.number, None)
        else:
            after[change.table][change.number] = row

    return after


# The steps of everybody who works on one scene, each with their own to take back.
class Steps:
    def __init__(self) -> None:
        self.past: dict[str, list[Step]] = {}
        self.future: dict[str, list[Step]] = {}

    def record(self, who: str, step: Step) -> None:
        self.past.setdefault(who, []).append(step)
        del self.past[who][:-MOST_STEPS]
        self.future[who] = []

    def undo(self, who: str, tables: Tables, mend: Mend) -> Tables | None:
        if not self.past.get(who):
            return None

        step = self.past[who].pop()
        self.future.setdefault(who, []).append(step)

        return carried_out(tables, [change.turned() for change in reversed(step)], mend)

    def redo(self, who: str, tables: Tables, mend: Mend) -> Tables | None:
        if not self.future.get(who):
            return None

        step = self.future[who].pop()
        self.past[who].append(step)

        return carried_out(tables, step, mend)

    def told(self, who: str) -> dict:
        return {"can_undo": bool(self.past.get(who)), "can_redo": bool(self.future.get(who)),
                "others": sorted(name for name, steps in self.past.items() if steps and name != who)}
