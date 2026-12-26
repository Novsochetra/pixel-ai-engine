import base64
import io
import json
import urllib.error
import urllib.request
from dataclasses import dataclass

from PIL import Image

from pixelize.report import Reporter

# Longer than the app itself waits for its window, so the app's own reason arrives.
TIMEOUT = 75


Shown = tuple[str, list[Image.Image]]


class Problem(RuntimeError):
    pass


@dataclass(frozen=True)
class Editor:
    address: str
    agent: str = ""

    def report(self, art: str, state: str, image: Image.Image | None = None, note: str = "") -> None:
        if self.agent:
            Reporter(self.agent, self.address).report(art, state, image, note)

    def ask(self, command: dict) -> dict:
        request = urllib.request.Request(f"{self.address}/api/claude/command", data=json.dumps(command).encode(),
                                         headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT) as reply:
                answer = json.load(reply)
        except urllib.error.HTTPError as error:
            raise Problem(self.reason(error)) from None
        except OSError:
            raise Problem(f"Pixelize is not running at {self.address}. Start it with `uv run pixelize-app` in "
                          "pixelize/, and keep its browser window open.") from None

        if "error" in answer:
            raise Problem(answer["error"])

        if "png" in answer:
            self.report(answer["name"], "working", image_of(answer["png"]))

        return answer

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
