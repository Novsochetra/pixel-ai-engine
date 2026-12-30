import json
import mimetypes
from http.server import BaseHTTPRequestHandler
from types import ModuleType
from urllib.parse import urlsplit

from pixelize.app.access import is_own_page, let_in
from pixelize.app.agents import agents_answer, take_report
from pixelize.app.animation import animation
from pixelize.app.api import SIZE_LIMIT, Refused, options, pixelize_request, read_object
from pixelize.app.board import Board
from pixelize.app.claude import ANSWER_LIMIT, claude_request
from pixelize.app.files import page_file
from pixelize.app.palettes import PALETTES, Shelves, palettes_answer, palettes_request
from pixelize.app.relay import NoWindow, Relay
from pixelize.app.scenes import SCENES, scenes_answer, scenes_request
from pixelize.app.tiles import TILES, tiles_answer, tiles_request
from pixelize.own_palettes import OwnPalettes
from pixelize.scenes.board import Board as ScenesBoard
from pixelize.tiles.board import Board as TilesBoard

CLAUDE, AGENTS, REVIEWER = "/api/claude/", "/api/agents", "/api/reviewer"
NOT_FOUND = {"detail": "Not found."}
# What Pixelize keeps: its address, where the handler has it, what answers a question and what takes a change.
KEPT = ((AGENTS, "board", agents_answer, None), (TILES, "tiles", tiles_answer, tiles_request),
        (SCENES, "scenes", scenes_answer, scenes_request), (PALETTES, "palettes", palettes_answer, palettes_request))


class Handler(BaseHTTPRequestHandler):
    password = ""
    relay: Relay | None = None
    board: Board | None = None
    tiles: TilesBoard | None = None
    scenes: ScenesBoard | None = None
    own: OwnPalettes
    palettes: Shelves | None = None
    reviewer: ModuleType | None = None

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
            return self.reply_json(200, {**options(self.own), "reviewer": self.reviewer is not None})

        if address.path.startswith(tuple(start for start, *_ in KEPT)):
            return self.reply_kept(address.path, address.query)

        target = page_file(address.path, self.reviewer)
        if target is None:
            return self.reply_json(404, NOT_FOUND)

        kind = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        self.reply(200, target.read_bytes(), kind)

    def reply_kept(self, path: str, query: str) -> None:
        if not self.is_own_page():
            return self.reply_json(403, {"detail": "Only the Pixelize page can see that."})

        start, name, answer_of, _ = next(part for part in KEPT if path.startswith(part[0]))
        board = getattr(self, name)
        answer = answer_of(board, path.removeprefix(start), query) if board else None
        if answer is None:
            return self.reply_json(404, NOT_FOUND)

        body, kind = answer
        self.reply(200, body if isinstance(body, bytes) else json.dumps(body).encode(), kind)

    def is_own_page(self) -> bool:
        return is_own_page(self.headers.get("Host") or "", self.headers.get("Origin"), bool(self.password))

    def takes_post(self, path: str) -> bool:
        parts = ((CLAUDE, self.relay), (REVIEWER, self.reviewer),
                 *((start, getattr(self, name)) for start, name, _, takes in KEPT if takes))
        if path == f"{AGENTS}/report":
            return self.board is not None

        if path in ("/api/pixelize", "/api/animation"):
            return True

        return any(path.startswith(start) and part is not None for start, part in parts)

    def answer_for(self, path: str, query: str, body: bytes) -> dict:
        if path.startswith(CLAUDE):
            return claude_request(self.relay, path.removeprefix(CLAUDE), query, body)

        if path.startswith(REVIEWER):
            return self.reviewer.reviewer_request(path.removeprefix(REVIEWER), query, body)

        for start, name, _, take in KEPT:
            if take and path.startswith(start):
                return take(getattr(self, name), path.removeprefix(start), body, self.headers.get("Sec-Fetch-Site"))

        if path.startswith(AGENTS):
            return take_report(self.board, body)

        return pixelize_request(query, body, self.own)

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
            if address.path == "/api/animation":
                return self.reply(200, *animation(read_object(self.rfile.read(length))))

            self.reply_json(200, self.answer_for(address.path, address.query, self.rfile.read(length)))
        except Refused as error:
            self.reply_json(400, {"detail": str(error)})
        except NoWindow as error:
            self.reply_json(409, {"detail": str(error)})

    def log_message(self, format: str, *args) -> None:
        pass
