import json
import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PLACE = {"box": {"left": 100, "top": 200, "right": 199, "bottom": 299}, "wrong": "The edge is soft.",
         "fix": "Draw one dark pixel."}
GOOD = {"keep": "The clear shape.", "places": [PLACE]}
PIECE = 7
EMPTY = {"text": "", "thinking": "", "signature": "", "input": {}}
USAGE = {"input_tokens": 1000, "output_tokens": 2000, "cache_creation_input_tokens": 4000, "cache_read_input_tokens": 0}


def message(answer: dict, stop_reason: str = "end_turn") -> dict:
    return {"id": "msg_1", "type": "message", "role": "assistant", "model": "claude-opus-5-6",
            "content": [{"type": "thinking", "thinking": "", "signature": "x"},
                        {"type": "text", "text": json.dumps(answer)}],
            "stop_reason": stop_reason, "stop_sequence": None, "usage": USAGE}


def tool_call(name: str, **given) -> dict:
    call = {"type": "tool_use", "id": f"toolu_{name}", "name": name, "input": given}

    return {**message({}), "content": [{"type": "thinking", "thinking": "", "signature": "x"}, call],
            "stop_reason": "tool_use"}


# The API sends an answer in pieces like these; `written` is a tool's input as Claude wrote it.
def deltas_of(block: dict) -> Iterator[dict]:
    if block["type"] == "text":
        yield {"type": "text_delta", "text": block["text"]}
    elif block["type"] == "thinking":
        for title in block["thinking"].splitlines(keepends=True):
            yield {"type": "thinking_delta", "thinking": title}

        yield {"type": "thinking_delta", "thinking": ""}
        yield {"type": "signature_delta", "signature": block["signature"]}
    else:
        written = block.get("written") or json.dumps(block["input"])
        for start in range(0, len(written), PIECE):
            yield {"type": "input_json_delta", "partial_json": written[start:start + PIECE]}


def events_of(reply: dict) -> Iterator[dict]:
    if reply["type"] == "error":
        yield reply
        return

    yield {"type": "message_start", "message": {**reply, "content": [], "stop_reason": None}}
    for index, block in enumerate(reply["content"]):
        empty = {**block, **{name: EMPTY[name] for name in EMPTY.keys() & block.keys()}}
        yield {"type": "content_block_start", "index": index, "content_block": empty}
        for delta in deltas_of(block):
            yield {"type": "content_block_delta", "index": index, "delta": delta}

        yield {"type": "content_block_stop", "index": index}

    end = {"stop_reason": reply["stop_reason"], "stop_sequence": None}
    yield {"type": "message_delta", "delta": end, "usage": reply["usage"]}
    yield {"type": "message_stop"}


def streamed(reply: dict) -> bytes:
    return "".join(f"event: {event['type']}\ndata: {json.dumps(event)}\n\n" for event in events_of(reply)).encode()


def failure(kind: str, text: str) -> dict:
    return {"type": "error", "error": {"type": kind, "message": text}}


# Stands in for the Claude API, so no test spends credit or sends a picture away.
class ClaudeApi:
    def __init__(self) -> None:
        self.status = 200
        self.reply = message(GOOD)
        self.asked = []
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), self.handler())
        self.address = f"http://127.0.0.1:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def handler(self) -> type[BaseHTTPRequestHandler]:
        api = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:
                body = self.rfile.read(int(self.headers["Content-Length"]))
                api.asked.append((dict(self.headers), json.loads(body)))
                is_streamed = api.status == 200
                reply = streamed(api.reply) if is_streamed else json.dumps(api.reply).encode()
                self.send_response(api.status)
                self.send_header("Content-Type", "text/event-stream" if is_streamed else "application/json")
                self.send_header("Content-Length", str(len(reply)))
                self.end_headers()
                self.wfile.write(reply)

            def log_message(self, format: str, *args) -> None:
                pass

        return Handler
