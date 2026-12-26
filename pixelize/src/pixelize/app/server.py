import argparse
import os
import webbrowser
from dataclasses import replace
from pathlib import Path

from pixelize.app.access import is_local
from pixelize.app.agents import read_report
from pixelize.app.api import Refused
from pixelize.app.board import Agent, Board
from pixelize.app.handler import Handler
from pixelize.app.listener import Listener
from pixelize.app.relay import Relay
from pixelize.app.shelf import Shelf
from pixelize.home import home
from pixelize.report import PORT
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


# Each server gets its own handler class, so two servers in one process keep their own passwords.
# A server with a password can hold other people's windows, so Claude's commands and the
# Agents page are off there.
def serve(port: int, host: str = "127.0.0.1", password: str = "", folder: Path | None = None) -> Listener:
    shared = {"relay": None, "board": None}
    if not password:
        shared = {"relay": Relay(), "board": kept_board(folder) if folder else Board()}

    handler = type("PixelizeHandler", (Handler,), {"password": password, **shared})

    return Listener((host, port), handler)


def main() -> None:
    parser = argparse.ArgumentParser(prog="pixelize-app", description="Open the Pixelize editor in your browser.")
    parser.add_argument("--port", type=int, default=PORT)
    parser.add_argument("--host", default="127.0.0.1", help="where to listen; 0.0.0.0 lets other computers in")
    parser.add_argument("--no-browser", action="store_true", help="do not open the browser")
    args = parser.parse_args()

    password = os.environ.get("PIXELIZE_PASSWORD", "")
    if not is_local(args.host) and not password:
        parser.error("set PIXELIZE_PASSWORD first: anyone who can reach this server could use it")

    server = serve(args.port, args.host, password, home(args.port))
    address = f"http://127.0.0.1:{args.port}"
    shared = "" if is_local(args.host) else f", and to other computers on port {args.port} with its password"
    print(f"Pixelize is open at {address}{shared} (Ctrl+C to stop).")
    if not args.no_browser:
        webbrowser.open(address)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
