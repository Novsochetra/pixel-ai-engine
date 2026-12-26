import base64
import io
import json
import os
import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from http.client import HTTPException
from pathlib import Path
from urllib.parse import urlsplit

from PIL import Image

from pixelize.home import home
from pixelize.waiting import leave_waiting

PORT = 8791
STATES = ("working", "waiting", "done", "stuck")
LARGEST_SHOWN = 2048
TIMEOUT = 2


def project_of(folder: Path) -> str:
    root = next((place for place in (folder, *folder.parents) if (place / ".git").exists()), folder)
    # Claude's app ends the names of the worktrees it makes with six random characters.
    words = re.sub(r"-[0-9a-f]{6}$", "", root.name).replace("-", " ")

    return words[:1].upper() + words[1:]


def agent_name() -> str:
    # An MCP server runs in its own folder, so Claude Code's project folder goes before the current one.
    return os.environ.get("PIXELIZE_AGENT") or project_of(Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path.cwd()))


def address() -> str:
    return f"http://127.0.0.1:{os.environ.get('PIXELIZE_PORT') or PORT}"


def png_text(image: Image.Image) -> str:
    shown = image.convert("RGBA")
    shown.thumbnail((LARGEST_SHOWN, LARGEST_SHOWN), Image.NEAREST)
    body = io.BytesIO()
    shown.save(body, "PNG")

    return base64.b64encode(body.getvalue()).decode()


class Kept(OSError):
    pass


@dataclass(frozen=True)
class Reporter:
    agent: str
    address: str

    def send(self, art: str, state: str, image: Image.Image | None = None, note: str = "") -> None:
        report = {"agent": self.agent, "art": art, "state": state, "note": note,
                  "png": png_text(image) if image else None}
        try:
            self.post(report)
        except urllib.error.HTTPError:
            raise
        except OSError:
            leave_waiting(home(urlsplit(self.address).port), report)
            raise Kept("Pixelize is closed. It shows this when it starts.") from None

    def post(self, report: dict) -> None:
        request = urllib.request.Request(f"{self.address}/api/agents/report", data=json.dumps(report).encode(),
                                         headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(request, timeout=TIMEOUT):
            pass

    # The Agents page only watches, so nothing that goes wrong with it may stop the art.
    def report(self, art: str, state: str, image: Image.Image | None = None, note: str = "") -> None:
        try:
            self.send(art, state, image, note)
        except (OSError, HTTPException, ValueError):
            pass


# A person's own runs stay off the Agents page: only a named agent, or a command Claude Code runs, reports.
def reporter() -> Reporter | None:
    is_agent = os.environ.get("PIXELIZE_AGENT") or os.environ.get("CLAUDECODE")

    return Reporter(agent_name(), address()) if is_agent else None


def show(image: Image.Image, art: str, state: str = "working", note: str = "") -> None:
    agent = reporter()
    if agent:
        agent.report(art, state, image, note)
