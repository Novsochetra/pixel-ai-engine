import json
import urllib.error
import urllib.request
from threading import Thread

import pytest
from scenes import FLOOR, SIZE, block, ground_picture, shot, stone, thing, write_scan

from scene_checker.page.server import serve


# A scene with one planted fault of each easy kind: a hole in the ground and a jar in the air.
@pytest.fixture
def folder(tmp_path):
    ground = ground_picture()
    ground.paste((0, 0, 0, 0), (200, 170, 204, 190))
    plain = stone()
    plain.alpha_composite(ground)

    return write_scan(
        tmp_path / "scan", [shot("plain.png", plain), shot("ground.png", ground, "ground")],
        ground=[block(0, FLOOR, SIZE[0], SIZE[1] - FLOOR)], things=[thing("lost jar", (80, 60, 20, 30))],
    )


class Page:
    def __init__(self, address: str):
        self.address = address

    def ask(self, path: str, body: object = None, **headers) -> tuple[int, bytes]:
        data = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(f"{self.address}{path}", data, headers)
        try:
            with urllib.request.urlopen(request) as answer:
                return answer.status, answer.read()
        except urllib.error.HTTPError as error:
            return error.code, error.read()

    def read(self, path: str) -> dict:
        return json.loads(self.ask(path)[1])


@pytest.fixture
def page(folder):
    server = serve([folder], 0)
    Thread(target=server.serve_forever, daemon=True).start()
    yield Page(f"http://127.0.0.1:{server.server_port}")
    server.shutdown()
    server.server_close()
