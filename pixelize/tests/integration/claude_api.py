import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PLACE = {"box": {"left": 100, "top": 200, "right": 199, "bottom": 299}, "wrong": "The edge is soft.",
         "fix": "Draw one dark pixel."}
GOOD = {"keep": "The clear shape.", "places": [PLACE]}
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
                reply = json.dumps(api.reply).encode()
                self.send_response(api.status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(reply)))
                self.end_headers()
                self.wfile.write(reply)

            def log_message(self, format: str, *args) -> None:
                pass

        return Handler
