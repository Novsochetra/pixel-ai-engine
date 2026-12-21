import argparse
import json
import mimetypes
import os
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from pixelize.app.access import is_local, let_in
from pixelize.app.api import SIZE_LIMIT, Refused, options, pixelize_request

STATIC = Path(__file__).parent / "static"
PORT = 8791


def static_file(path: str) -> Path | None:
    relative = "index.html" if path in ("", "/") else path.lstrip("/")
    target = (STATIC / relative).resolve()

    return target if target.is_relative_to(STATIC.resolve()) and target.is_file() else None


class Handler(BaseHTTPRequestHandler):
    password = ""

    def reply(self, status: int, body: bytes, kind: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def reply_json(self, status: int, answer: dict) -> None:
        self.reply(status, json.dumps(answer).encode(), "application/json")

    def is_let_in(self) -> bool:
        if let_in(self.headers.get("Authorization"), self.password):
            return True

        body = b'{"detail": "Pixelize asks for its password."}'
        self.send_response(401)
        self.send_header("WWW-Authenticate", 'Basic realm="Pixelize", charset="UTF-8"')
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

        return False

    def do_GET(self) -> None:
        path = urlsplit(self.path).path
        # The host checks the server is up without knowing the password.
        if path == "/api/health":
            return self.reply_json(200, {"ok": True})

        if not self.is_let_in():
            return

        if path == "/api/options":
            return self.reply_json(200, options())

        target = static_file(path)
        if target is None:
            return self.reply_json(404, {"detail": "Not found."})

        kind = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        self.reply(200, target.read_bytes(), kind)

    # Only this page may post: another site open in the browser cannot use this server.
    def is_own_page(self) -> bool:
        origin = self.headers.get("Origin")

        return origin is None or urlsplit(origin).netloc == self.headers.get("Host")

    def do_POST(self) -> None:
        address = urlsplit(self.path)
        length = int(self.headers.get("Content-Length") or 0)
        if not self.is_let_in():
            return

        if address.path != "/api/pixelize":
            return self.reply_json(404, {"detail": "Not found."})

        if not self.is_own_page():
            return self.reply_json(403, {"detail": "Only the Pixelize page can do that."})

        if length > SIZE_LIMIT:
            return self.reply_json(413, {"detail": f"Too big: open at most {SIZE_LIMIT // 1_000_000} MB."})

        try:
            self.reply_json(200, pixelize_request(address.query, self.rfile.read(length)))
        except Refused as error:
            self.reply_json(400, {"detail": str(error)})

    def log_message(self, format: str, *args) -> None:
        pass


# Each server gets its own handler class, so two servers in one process keep their own passwords.
def serve(port: int, host: str = "127.0.0.1", password: str = "") -> ThreadingHTTPServer:
    handler = type("PixelizeHandler", (Handler,), {"password": password})

    return ThreadingHTTPServer((host, port), handler)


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
