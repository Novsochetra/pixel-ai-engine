import argparse
import base64
import io
import json
import sys
from dataclasses import replace
from importlib.metadata import version

from PIL import Image

from pixelize.mcp.catalog import INSTRUCTIONS
from pixelize.mcp.editor import Editor, Problem
from pixelize.mcp.every_tool import HANDLERS, TOOLS
from pixelize.report import PORT, agent_name

PROTOCOL = "2025-06-18"
BAD_JSON, NO_METHOD, BAD_PARAMS = -32700, -32601, -32602


def image_part(image: Image.Image) -> dict:
    body = io.BytesIO()
    image.save(body, "PNG")

    return {"type": "image", "mimeType": "image/png", "data": base64.b64encode(body.getvalue()).decode()}


def failure(text: str) -> dict:
    return {"content": [{"type": "text", "text": text}], "isError": True}


def call_tool(editor: Editor, name: str, given: dict) -> dict:
    schema = next(tool["inputSchema"] for tool in TOOLS if tool["name"] == name)
    missing = [field for field in schema["required"] if field not in given]
    if missing:
        return failure(f"Also give: {', '.join(missing)}.")

    try:
        text, images = HANDLERS[name](replace(editor, agent=given.get("agent") or editor.agent), given)
    except Problem as problem:
        return failure(str(problem))
    except (OSError, TypeError, ValueError) as error:
        return failure(f"That did not work: {error}")

    return {"content": [{"type": "text", "text": text}, *map(image_part, images)]}


def result_for(editor: Editor, method: str, params: dict) -> dict | None:
    if method == "initialize":
        return {"protocolVersion": params.get("protocolVersion", PROTOCOL), "capabilities": {"tools": {}},
                "serverInfo": {"name": "pixelize", "version": version("pixelize")}, "instructions": INSTRUCTIONS}

    if method == "tools/list":
        return {"tools": TOOLS}

    if method == "tools/call":
        return call_tool(editor, params["name"], params.get("arguments") or {})

    return {} if method == "ping" else None


def error_reply(number: int | str | None, code: int, message: str) -> dict:
    return {"jsonrpc": "2.0", "id": number, "error": {"code": code, "message": message}}


def reply_to(editor: Editor, line: str) -> dict | None:
    try:
        message = json.loads(line)
    except ValueError:
        return error_reply(None, BAD_JSON, "Not JSON.")

    # A message without an id is a notification, which gets no answer.
    if not isinstance(message, dict) or "id" not in message or "method" not in message:
        return None

    params = message.get("params") or {}
    if message["method"] == "tools/call" and params.get("name") not in HANDLERS:
        return error_reply(message["id"], BAD_PARAMS, f"There is no tool {params.get('name')}.")

    result = result_for(editor, message["method"], params)
    if result is None:
        return error_reply(message["id"], NO_METHOD, f"{message['method']} is not supported.")

    return {"jsonrpc": "2.0", "id": message["id"], "result": result}


# The MCP protocol over standard input and output is one JSON message a line, small enough to speak
# here, so the MCP needs no package of its own.
def main() -> None:
    parser = argparse.ArgumentParser(prog="pixelize-mcp", description="Draw in the open Pixelize editor.")
    parser.add_argument("--port", type=int, default=PORT, help="the port pixelize-app runs on")
    parser.add_argument("--agent", default=agent_name(), help="name shown in the editor")
    args = parser.parse_args()
    editor = Editor(f"http://127.0.0.1:{args.port}", args.agent)

    for line in sys.stdin:
        reply = reply_to(editor, line) if line.strip() else None
        if reply:
            print(json.dumps(reply), flush=True)
