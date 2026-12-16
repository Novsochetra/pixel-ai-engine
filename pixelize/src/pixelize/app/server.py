import argparse
import json
import mimetypes
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from pixelize.app.api import SIZE_LIMIT, Refused, options, pixelize_request

STATIC = Path(__file__).parent / "static"
PORT = 8791


def static_file(path: str) -> Path | None:
    relative = "index.html" if path in ("", "/") else path.lstrip("/")
    target = (STATIC / relative).resolve()

    return target if target.is_relative_to(STATIC.resolve()) and target.is_file() else None


class Handler(BaseHTTPRequestHandler):
    def reply(self, status: int, body: bytes, kind: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def reply_json(self, status: int, answer: dict) -> None:
        self.reply(status, json.dumps(answer).encode(), "application/json")

    def do_GET(self) -> None:
        path = urlsplit(self.path).path
        if path == "/api/options":
            return self.reply_json(200, options())

        target = static_file(path)
        if target is None:
            return self.reply_json(404, {"detail": "Not found."})

        kind = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        self.reply(200, target.read_bytes(), kind)

    # Only this page may post: another site open in the browser cannot reach a server on this computer.
    def is_own_page(self) -> bool:
        origin = self.headers.get("Origin")

        return origin is None or urlsplit(origin).netloc == self.headers.get("Host")

    def do_POST(self) -> None:
        address = urlsplit(self.path)
        length = int(self.headers.get("Content-Length") or 0)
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


def serve(port: int) -> ThreadingHTTPServer:
    # Only this computer can open it: the pictures never leave the machine.
    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def main() -> None:
    parser = argparse.ArgumentParser(prog="pixelize-app", description="Open the Pixelize editor in your browser.")
    parser.add_argument("--port", type=int, default=PORT)
    parser.add_argument("--no-browser", action="store_true", help="do not open the browser")
    args = parser.parse_args()

    server = serve(args.port)
    address = f"http://127.0.0.1:{args.port}"
    print(f"Pixelize is open at {address} (Ctrl+C to stop).")
    if not args.no_browser:
        webbrowser.open(address)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
