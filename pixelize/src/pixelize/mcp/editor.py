import base64
import io
import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass

from PIL import Image

from pixelize.report import Reporter

# Longer than the app itself waits for its window, so the app's own reason arrives.
TIMEOUT = 85
# An agent goes on with its work when Pixelize is started again within this time.
RESTART_WAIT = 15
RETRY_AFTER = 0.5

Shown = tuple[str, list[Image.Image]]


class Problem(RuntimeError):
    pass


@dataclass(frozen=True)
class Editor:
    address: str
    agent: str = ""
    restart_wait: float = RESTART_WAIT

    def report(self, art: str, state: str, image: Image.Image | None = None, note: str = "") -> None:
        if self.agent:
            Reporter(self.agent, self.address).report(art, state, image, note)

    def fetch(self, path: str, body: dict | None = None) -> bytes:
        data = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(self.address + path, data=data, headers={"Content-Type": "application/json"})
        try:
            return self.send(request)
        except urllib.error.HTTPError as error:
            raise Problem(self.reason(error)) from None
        except OSError:
            raise Problem(f"Pixelize is not running at {self.address}. Start it with `uv run pixelize-app` in "
                          "pixelize/, and keep its browser window open.") from None

    def ask(self, command: dict) -> dict:
        answer = json.loads(self.fetch("/api/claude/command", command))
        if "error" in answer:
            raise Problem(answer["error"])

        if "png" in answer:
            self.report(answer["name"], "working", image_of(answer["png"]))

        return answer

    # Only shows the user something, so a window older than this program can do without it.
    def tell(self, command: dict) -> None:
        try:
            self.ask(command)
        except Problem:
            pass

    # Only a refused call is sent again: one that broke off may already have drawn.
    def send(self, request: urllib.request.Request) -> bytes:
        until = time.monotonic() + self.restart_wait
        while True:
            try:
                with urllib.request.urlopen(request, timeout=TIMEOUT) as reply:
                    return reply.read()
            except urllib.error.URLError as error:
                if not isinstance(error.reason, ConnectionRefusedError) or time.monotonic() > until:
                    raise

            time.sleep(RETRY_AFTER)

    def reason(self, error: urllib.error.HTTPError) -> str:
        if error.code == 404:
            return (f"The Pixelize at {self.address} takes no commands: it is an older one, or has a password. "
                    "Stop it and start `uv run pixelize-app` again, without PIXELIZE_PASSWORD.")

        try:
            detail = json.load(error)["detail"]
        except (ValueError, KeyError):
            detail = f"Pixelize answered {error.code}."

        return f"{detail} ({self.address})"


def image_of(url: str) -> Image.Image:
    return Image.open(io.BytesIO(base64.b64decode(url.split(",", 1)[1]))).convert("RGBA")


def title(answer: dict) -> str:
    return f"Picture {answer['picture']}, {answer['name']}, {answer['width']}x{answer['height']}."
