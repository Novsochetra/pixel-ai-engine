import threading

import pytest
from claude_api import ClaudeApi
from scenes_page import BLUE, PAGE, RED, added, ask, edit
from window import Window

from pixelize.app.server import serve
from pixelize.mcp.editor import Editor


@pytest.fixture
def address():
    server = serve(0)
    server.RequestHandlerClass.relay.window_wait = 0.01
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()


@pytest.fixture
def locked():
    server = serve(0, password="pixel art")
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()


@pytest.fixture
def server():
    server = serve(0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield server
    server.RequestHandlerClass.relay.leave("window")
    server.shutdown()


@pytest.fixture
def editor(server) -> Editor:
    return Editor(f"http://127.0.0.1:{server.server_address[1]}")


@pytest.fixture
def window(server, character) -> Window:
    return Window(server.RequestHandlerClass.relay, character.convert("RGBA"))


@pytest.fixture
def claude(monkeypatch, server):
    page = pytest.importorskip("pixelize.reviewer.page")
    api = ClaudeApi()
    monkeypatch.setenv("ANTHROPIC_BASE_URL", api.address)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "only-a-test")
    server.RequestHandlerClass.reviewer = page
    yield api
    api.server.shutdown()


@pytest.fixture
def scene(address):
    ask(address, "new", PAGE, name="Mission 1", folder="Steel & Dust 2", width=400, height=100)

    return edit(address, added("Wall", BLUE, [0, 0]), added("Tree", RED, [5, 5]))
