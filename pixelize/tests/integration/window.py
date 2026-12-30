import json
import threading

from PIL import Image

from pixelize.app.api import png_url
from pixelize.mcp.editor import Editor
from pixelize.mcp.server import reply_to

RED = (200, 30, 30, 255)


# Stands in for the editor's window: one picture, on which each draw puts one red pixel.
class Window:
    def __init__(self, relay, picture: Image.Image) -> None:
        self.relay = relay
        self.picture = picture
        self.commands = []
        self.unknown = set()
        relay.claim("window")
        relay.see("window", {"protocol": 2})
        threading.Thread(target=self.listen, daemon=True).start()

    def listen(self) -> None:
        while "window" not in self.relay.gone:
            command = self.relay.take("window", 0.2)
            if command:
                self.commands.append(command)
                self.relay.answer(command["number"], self.answer(command))

    def answer(self, command: dict) -> dict:
        if command.get("picture", 1) != 1:
            return {"error": "No open picture has that number."}

        if command["do"] in self.unknown:
            return {"error": "This Pixelize window is older than the MCP. Reload it."}

        if command["do"] == "list":
            return {"pictures": [{**self.summary(), "showing": True, "openedBy": "Temple tiles"}]}

        if command["do"] in ("close", "saved", "reviewed"):
            return {"picture": 1, "name": "hero"}

        before = self.picture.copy()
        if command["do"] == "draw":
            self.picture.putpixel((3, 4), RED)

        cells = {"columns": 2, "rows": 2, "strips": [{"row": 1, "frames": [[0, 16, 16, 16], [16, 16, 16, 16]]}]}
        sheet = cells if command["do"] == "frames" else {}

        return {**sheet, **self.summary(), "png": png_url(self.picture), "before": png_url(before)}

    def summary(self) -> dict:
        width, height = self.picture.size

        return {"picture": 1, "name": "hero", "width": width, "height": height, "version": 7}


def request(editor: Editor, method: str, params: dict) -> dict:
    return reply_to(editor, json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}))


# A tool may take a `name` of its own.
def call(editor: Editor, tool: str, /, **given) -> dict:
    return request(editor, "tools/call", {"name": tool, "arguments": given})["result"]


def text_of(result: dict) -> str:
    return result["content"][0]["text"]
