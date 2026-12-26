import json
import mimetypes
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlsplit

from pixelize.app.access import LOOPBACK, let_in
from pixelize.app.agents import art_picture, list_agents, take_report
from pixelize.app.api import SIZE_LIMIT, Refused, options, pixelize_request
from pixelize.app.board import Board
from pixelize.app.claude import ANSWER_LIMIT, claude_request
from pixelize.app.relay import NoWindow, Relay

STATIC = Path(__file__).parent / "static"
CLAUDE = "/api/claude/"
AGENTS = "/api/agents"
NOT_FOUND = {"detail": "Not found."}


def static_file(path: str) -> Path | None:
    relative = "index.html" if path in ("", "/") else path.lstrip("/")
    target = (STATIC / relative).resolve()

    return target if target.is_relative_to(STATIC.resolve()) and target.is_file() else None


class Handler(BaseHTTPRequestHandler):
    password = ""
    relay: Relay | None = None
    board: Board | None = None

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
        address = urlsplit(self.path)
        # The host checks the server is up without knowing the password.
        if address.path == "/api/health":
            return self.reply_json(200, {"ok": True})

        if not self.is_let_in():
            return

        if address.path == "/api/options":
            return self.reply_json(200, options())

        if address.path.startswith(AGENTS):
            return self.reply_agents(address.path, address.query)

        target = static_file(address.path)
        if target is None:
            return self.reply_json(404, NOT_FOUND)

        kind = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        self.reply(200, target.read_bytes(), kind)

    def reply_agents(self, path: str, query: str) -> None:
        if not self.is_own_page():
            return self.reply_json(403, {"detail": "Only the Pixelize page can see that."})

        if self.board and path == AGENTS:
            return self.reply_json(200, list_agents(self.board, query))

        png = art_picture(self.board, query) if self.board and path == f"{AGENTS}/picture" else None
        if png is None:
            return self.reply_json(404, NOT_FOUND)

        self.reply(200, png, "image/png")

    # Only this page may post: another site open in the browser cannot use this server. Without a
    # password the host must be this computer too, as a site can point its own name at it.
    def is_own_page(self) -> bool:
        host = self.headers.get("Host") or ""
        origin = self.headers.get("Origin")
        own_host = bool(self.password) or urlsplit(f"//{host}").hostname in LOOPBACK

        return own_host and (origin is None or urlsplit(origin).netloc == host)

    def takes_post(self, path: str) -> bool:
        if path == f"{AGENTS}/report":
            return self.board is not None

        return path == "/api/pixelize" or (self.relay is not None and path.startswith(CLAUDE))

    def answer_for(self, path: str, query: str, body: bytes) -> dict:
        if path.startswith(CLAUDE):
            return claude_request(self.relay, path.removeprefix(CLAUDE), query, body)

        return take_report(self.board, body) if path.startswith(AGENTS) else pixelize_request(query, body)

    def do_POST(self) -> None:
        address = urlsplit(self.path)
        length = int(self.headers.get("Content-Length") or 0)
        if not self.is_let_in():
            return

        if not self.takes_post(address.path):
            return self.reply_json(404, NOT_FOUND)

        if not self.is_own_page():
            return self.reply_json(403, {"detail": "Only the Pixelize page can do that."})

        limit = ANSWER_LIMIT if address.path.startswith(CLAUDE) else SIZE_LIMIT
        if length > limit:
            return self.reply_json(413, {"detail": f"Too big: open at most {limit // 1_000_000} MB."})

        try:
            self.reply_json(200, self.answer_for(address.path, address.query, self.rfile.read(length)))
        except Refused as error:
            self.reply_json(400, {"detail": str(error)})
        except NoWindow as error:
            self.reply_json(409, {"detail": str(error)})

    def log_message(self, format: str, *args) -> None:
        pass
