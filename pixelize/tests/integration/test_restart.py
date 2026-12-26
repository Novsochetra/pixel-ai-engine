import json
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager

from PIL import Image
from web import fetch
from window import Window, call, text_of

from pixelize.app.server import serve
from pixelize.app.shelf import INDEX
from pixelize.mcp.editor import Editor
from pixelize.report import Reporter

RED = Image.new("RGBA", (8, 4), (200, 30, 30, 255))


@contextmanager
def running(folder, port: int = 0):
    server = serve(port, folder=folder)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield server
    finally:
        server.shutdown()
        server.server_close()


def address_of(server) -> str:
    return f"http://127.0.0.1:{server.server_address[1]}"


def agents_at(server) -> list[dict]:
    return json.loads(fetch(address_of(server) + "/api/agents")[1])["agents"]


def test_the_agents_and_their_art_are_there_again_after_a_restart(tmp_path):
    with running(tmp_path) as server:
        agent = Reporter("Tiles", address_of(server))
        agent.report("Wall", "working", RED)
        agent.report("Wall", "done", RED)
        agent.report("Floor", "waiting", note="Which stone?")
        before = agents_at(server)
        picture = f"/api/agents/picture?art={before[0]['arts'][0]['id']}"
        png = fetch(address_of(server) + picture)

    with running(tmp_path) as server:
        assert agents_at(server) == before
        assert fetch(address_of(server) + picture) == png
        assert len(list(tmp_path.glob("*.png"))) == 1

        Reporter("Boats", address_of(server)).report("Raft", "working", RED)
        agents = agents_at(server)
        numbers = [entry["id"] for agent in agents for entry in (agent, *agent["arts"])]
        assert len(numbers) == len(set(numbers)) == 5


def test_a_broken_list_starts_an_empty_page(tmp_path):
    (tmp_path / INDEX).write_text('[{"id": 1')

    with running(tmp_path) as server:
        assert agents_at(server) == []


def test_art_made_while_pixelize_is_closed_shows_when_it_starts(tmp_path, monkeypatch):
    monkeypatch.setenv("PIXELIZE_HOME", str(tmp_path))
    with running(tmp_path) as server:
        port = server.server_address[1]

    agent = Reporter("Tiles", f"http://127.0.0.1:{port}")
    agent.report("Wall", "working")
    agent.report("Wall", "done", RED)

    for _ in range(2):
        with running(tmp_path / str(port)) as server:
            [card] = agents_at(server)
            assert [(art["name"], art["state"], art["drawn"]) for art in card["arts"]] == [("Wall", "done", 1)]


def test_an_agent_goes_on_when_pixelize_starts_again(tmp_path, character):
    with running(tmp_path) as server:
        port = server.server_address[1]

    with ThreadPoolExecutor() as pool:
        asked = pool.submit(call, Editor(f"http://127.0.0.1:{port}", "Me"), "look", picture=1)
        with running(tmp_path, port) as server:
            Window(server.RequestHandlerClass.relay, character.convert("RGBA"))

            assert "hero" in text_of(asked.result(10))
            server.RequestHandlerClass.relay.leave("window")
