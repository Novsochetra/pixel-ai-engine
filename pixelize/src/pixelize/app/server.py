import argparse
import os
import tempfile
import webbrowser
from dataclasses import replace
from pathlib import Path
from types import ModuleType

from pixelize.app.access import is_local
from pixelize.app.agents import read_report
from pixelize.app.api import Refused
from pixelize.app.board import Agent, Board
from pixelize.app.handler import Handler
from pixelize.app.listener import Listener
from pixelize.app.palettes import Shelves
from pixelize.app.relay import Relay
from pixelize.app.shelf import Shelf
from pixelize.guest import reviewer_part
from pixelize.home import home
from pixelize.own_palettes import FOLDER as PALETTES
from pixelize.own_palettes import OwnPalettes
from pixelize.report import PORT
from pixelize.scenes.board import Board as ScenesBoard
from pixelize.scenes.shelf import Shelf as ScenesShelf
from pixelize.scenes.told import tell_agents_page as tell_of_scene
from pixelize.tiles.board import Board as TilesBoard
from pixelize.tiles.shelf import Shelf as TilesShelf
from pixelize.tiles.told import tell_agents_page
from pixelize.waiting import take_waiting


def kept_board(folder: Path) -> Board:
    shelf = Shelf(folder)

    # A full disk must not stop the page: it goes on in memory.
    def keep(agents: list[Agent]) -> None:
        try:
            shelf.save(agents)
        except OSError as error:
            print(f"Pixelize could not save the agents' art in {folder}: {error}")

    board = Board(shelf.load(), keep)
    for at, body in take_waiting(folder):
        try:
            board.report(replace(read_report(body), at=at))
        except Refused:
            continue

    return board


# Without a folder of its own (a server on trial) the sets go when the computer clears its temporary files.
def kept_tiles(folder: Path | None, board: Board, own: OwnPalettes) -> TilesBoard:
    place = folder / "tiles" if folder else Path(tempfile.mkdtemp(prefix="pixelize-tiles-"))
    shelf = TilesShelf(place)

    return TilesBoard(shelf, lambda tiles: tell_agents_page(board, shelf, tiles), own)


def kept_scenes(folder: Path | None, board: Board, own: OwnPalettes) -> ScenesBoard:
    place = folder / "scenes" if folder else Path(tempfile.mkdtemp(prefix="pixelize-scenes-"))
    shelf = ScenesShelf(place)

    return ScenesBoard(shelf, lambda scene: tell_of_scene(board, shelf, scene), own)


# Each server gets its own handler class, so two servers in one process keep their own passwords.
# A server with a password can hold other people's windows, so Claude's commands, the Agents page,
# the tile sets and the scenes are off there.
def serve(port: int, host: str = "127.0.0.1", password: str = "", folder: Path | None = None) -> Listener:
    own = OwnPalettes(folder / PALETTES if folder else None)
    shared = {"relay": None, "board": None, "tiles": None, "scenes": None, "palettes": None}
    if not password:
        board = kept_board(folder) if folder else Board()
        tiles, scenes = kept_tiles(folder, board, own), kept_scenes(folder, board, own)
        shared = {"relay": Relay(), "board": board, "tiles": tiles, "scenes": scenes,
                  "palettes": Shelves(own, scenes, tiles)}

    handler = type("PixelizeHandler", (Handler,), {"password": password, "own": own, **shared})

    return Listener((host, port), handler)


def reviewer_page(password: str) -> ModuleType:
    if password:
        raise RuntimeError("reviews are off with a password: other people could spend your API credit")

    try:
        page = reviewer_part("page")
    except ModuleNotFoundError:
        raise RuntimeError("install the reviewer's package first: uv sync --extra reviewer") from None

    if page is None:
        raise RuntimeError("the reviewer's folder, src/pixelize/reviewer/, is not here")

    return page


def main() -> None:
    parser = argparse.ArgumentParser(prog="pixelize-app", description="Open the Pixelize editor in your browser.")
    parser.add_argument("--port", type=int, default=PORT)
    parser.add_argument("--host", default="127.0.0.1", help="where to listen; 0.0.0.0 lets other computers in")
    parser.add_argument("--no-browser", action="store_true", help="do not open the browser")
    parser.add_argument("--reviewer", action="store_true",
                        help="let Claude review art, paid by your API credit; reviewed pictures go to Anthropic")
    args = parser.parse_args()

    password = os.environ.get("PIXELIZE_PASSWORD", "")
    if not is_local(args.host) and not password:
        parser.error("set PIXELIZE_PASSWORD first: anyone who can reach this server could use it")

    try:
        reviewer = reviewer_page(password) if args.reviewer else None
    except RuntimeError as error:
        parser.error(str(error))

    server = serve(args.port, args.host, password, home(args.port))
    server.RequestHandlerClass.reviewer = reviewer
    address = f"http://127.0.0.1:{args.port}"
    shared = "" if is_local(args.host) else f", and to other computers on port {args.port} with its password"
    print(f"Pixelize is open at {address}{shared} (Ctrl+C to stop).")
    if not args.no_browser:
        webbrowser.open(address)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
