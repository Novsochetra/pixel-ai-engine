import json
import mimetypes
import webbrowser
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from pixelize.app.access import LOOPBACK
from pixelize.app.files import STATIC as PIXELIZE_STATIC
from pixelize.app.files import static_file
from pixelize.app.listener import Listener

from scene_checker.deciding import Refused
from scene_checker.page.routes import Scans
from scene_checker.reading import BadScan, read_scan

STATIC = Path(__file__).parent / "static"
SHARED = "/shared/"
SIZE_LIMIT = 100_000


class Handler(BaseHTTPRequestHandler):
    scans: Scans

    def reply(self, status: int, body: bytes, kind: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def reply_json(self, status: int, answer: object) -> None:
        self.reply(status, json.dumps(answer).encode(), "application/json")

    # Another site open in the browser can point its own name at this computer; it gets nothing.
    def is_own_page(self) -> bool:
        host = self.headers.get("Host") or ""
        origin = self.headers.get("Origin")

        return urlsplit(f"//{host}").hostname in LOOPBACK and (origin is None or urlsplit(origin).netloc == host)

    def answer(self, reply) -> None:
        if not self.is_own_page():
            return self.reply_json(403, {"detail": "Only the scene checker's page can do that."})

        try:
            reply()
        except (Refused, BadScan) as error:
            self.reply_json(400, {"detail": str(error)})

    def do_GET(self) -> None:
        self.answer(self.get)

    def do_POST(self) -> None:
        self.answer(self.post)

    def get(self) -> None:
        address = urlsplit(self.path)
        asked = {name: values[0] for name, values in parse_qs(address.query).items()}
        if address.path == "/api/scans":
            return self.reply_json(200, self.scans.listed())

        if address.path == "/api/scan":
            return self.reply_json(200, self.scans.shown(asked.get("scan")))

        if address.path == "/api/picture":
            return self.reply(200, self.scans.picture(asked.get("scan"), asked.get("shot")), "image/png")

        self.reply_file(address.path)

    def reply_file(self, path: str) -> None:
        shared = path.startswith(SHARED)
        file = static_file(path.removeprefix(SHARED), PIXELIZE_STATIC) if shared else static_file(path, STATIC)
        if file is None:
            return self.reply_json(404, {"detail": "Not found."})

        self.reply(200, file.read_bytes(), mimetypes.guess_type(file.name)[0] or "application/octet-stream")

    def post(self) -> None:
        length = int(self.headers.get("Content-Length") or 0)
        if length > SIZE_LIMIT:
            return self.reply_json(413, {"detail": "Too much text."})

        try:
            body = json.loads(self.rfile.read(length))
        except ValueError:
            body = None

        if not isinstance(body, dict):
            raise Refused("The page sent something that is not whole.")

        self.reply_json(200, self.scans.act(urlsplit(self.path).path.removeprefix("/api/"), body))

    def log_message(self, format: str, *args) -> None:
        pass


def serve(folders: list[Path], port: int) -> Listener:
    for folder in folders:
        read_scan(folder)

    return Listener(("127.0.0.1", port), type("PageHandler", (Handler,), {"scans": Scans(folders)}))


def open_page(folders: list[Path], port: int, browser: bool) -> None:
    server = serve(folders, port)
    address = f"http://127.0.0.1:{port}"
    print(f"The scene checker is open at {address} (Ctrl+C to stop).")
    if browser:
        webbrowser.open(address)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
