from pixelize.app.board import Board, Picture, Report
from pixelize.scenes.draw import Box, Wanted, box_of, drawn
from pixelize.scenes.pictures import as_png
from pixelize.scenes.records import LAYERS, Scene
from pixelize.scenes.shelf import Shelf

WIDEST, TALLEST = 640, 360


# As much round what changed as the Agents page has room for.
def seen_part(scene: Scene) -> Box | None:
    boxes = [box_of(scene, number) for number in scene.last.get("layers", []) if number in scene.tables[LAYERS]]
    if not boxes:
        return None

    left, top = min(box[0] for box in boxes), min(box[1] for box in boxes)
    right, bottom = max(box[2] for box in boxes), max(box[3] for box in boxes)
    x, y = (left + right - WIDEST) // 2, (top + bottom - TALLEST) // 2

    return x, y, x + WIDEST, y + TALLEST


# An agent's work on a scene shows on the Agents page too, among its other art.
def tell_agents_page(board: Board, shelf: Shelf, scene: Scene) -> None:
    agent, part = scene.last.get("agent"), seen_part(scene)
    if not agent or not part:
        return

    picture = Picture(as_png(drawn(scene, Wanted(part), shelf.look)), WIDEST, TALLEST)
    board.report(Report(agent, f"Scene: {scene.facts['name']}", "working", "Look at it on the Scenes page", picture))
