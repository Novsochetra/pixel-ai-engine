from pixelize.app.board import Board, Picture, Report
from pixelize.tiles.records import MAKING, STUCK, TileSet
from pixelize.tiles.shelf import Shelf

# The newest picture of each step.
SHOWN = ("painting-wall", "pieces", "pixels", "kit", "room", "room")


def state_of(tiles: TileSet) -> tuple[str, str]:
    if tiles.state == STUCK:
        return "stuck", tiles.problem

    if tiles.state == MAKING:
        return "working", ""

    return ("done", "You said yes") if tiles.yes_at else ("waiting", "Look at it on the Tiles page")


# An agent's set shows on the Agents page too, among its other art.
def tell_agents_page(board: Board, shelf: Shelf, tiles: TileSet) -> None:
    if not tiles.agent or not tiles.steps_done:
        return

    name = SHOWN[tiles.steps_done - 1]
    png = shelf.png(tiles.number, name)
    picture = Picture(png, *shelf.picture(tiles.number, name).size) if png else None
    board.report(Report(tiles.agent, f"Tiles: {tiles.name}", *state_of(tiles), picture))
