from collections.abc import Callable, Iterator

Tell = Callable[[dict], None]


# The points of a pixels step, from one on. The rest of a step says where or how, so it stays.
def points_from(step: dict, start: int, end: int | None = None) -> Iterator[dict]:
    points = step["points"][start:end]
    if points:
        yield {**step, "points": points}


def has_points(step: dict) -> bool:
    return step.get("do") == "pixels" and "colour" in step and isinstance(step.get("points"), list)


# Tells what Claude thinks about, and each stroke as soon as it is written, long before the whole
# answer is there. Nothing here is checked: the whole answer still decides what stays drawn.
class Live:
    def __init__(self, tell: Tell) -> None:
        self.tell = tell
        self.name = ""
        self.written = ""
        self.has_said = False
        self.steps = 0
        self.points = 0

    def hear(self, event) -> None:
        if event.type == "thinking" and event.thinking.strip():
            self.tell({"title": event.thinking.strip().splitlines()[-1]})
        elif event.type == "content_block_start" and event.content_block.type == "tool_use":
            self.name = event.content_block.name
        elif event.type == "input_json":
            self.written += event.partial_json
            self.read(event.snapshot)

    # A number at the end can be cut in half, so a value counts only once the next one began.
    def read(self, given: object) -> None:
        if not isinstance(given, dict):
            return

        if "say" in given and not self.has_said:
            self.has_said = True
            self.tell({"place": given.get("place"), "say": given["say"], "draws": self.name == "draw"})

        steps = given.get("steps")
        if isinstance(steps, list) and all(isinstance(step, dict) for step in steps):
            strokes = list(self.strokes(steps))
            if strokes:
                self.tell({"steps": strokes})

    def strokes(self, steps: list[dict]) -> Iterator[dict]:
        for step in steps[self.steps:-1]:
            yield from points_from(step, self.points) if has_points(step) else [step]
            self.steps += 1
            self.points = 0

        if len(steps) > self.steps and has_points(steps[-1]):
            yield from points_from(steps[-1], self.points, -1)
            self.points = max(self.points, len(steps[-1]["points"]) - 1)
