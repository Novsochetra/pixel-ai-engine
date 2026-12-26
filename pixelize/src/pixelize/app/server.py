import argparse
import os
import webbrowser

from pixelize.app.access import is_local
from pixelize.app.board import Board
from pixelize.app.handler import Handler
from pixelize.app.listener import Listener
from pixelize.app.relay import Relay
from pixelize.report import PORT


# Each server gets its own handler class, so two servers in one process keep their own passwords.
# A server with a password can hold other people's windows, so Claude's commands and the
# Agents page are off there.
def serve(port: int, host: str = "127.0.0.1", password: str = "") -> Listener:
    shared = {"relay": None, "board": None} if password else {"relay": Relay(), "board": Board()}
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

    server = serve(args.port, args.host, password)
    address = f"http://127.0.0.1:{args.port}"
    shared = "" if is_local(args.host) else f", and to other computers on port {args.port} with its password"
    print(f"Pixelize is open at {address}{shared} (Ctrl+C to stop).")
    if not args.no_browser:
        webbrowser.open(address)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
