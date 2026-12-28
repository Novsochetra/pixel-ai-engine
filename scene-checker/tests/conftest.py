import pytest
from scenes import FLOOR, SIZE, block, ground_picture, shot, stone, write_scan

from scene_checker.reading import read_scan


# The user's own book and memory must never see a test.
@pytest.fixture(autouse=True)
def own_home(monkeypatch, tmp_path_factory):
    folder = tmp_path_factory.mktemp("home")
    monkeypatch.setenv("SCENE_CHECKER_HOME", str(folder))

    return folder


@pytest.fixture
def scan_of(tmp_path):
    def build(*shots, **more):
        return read_scan(write_scan(tmp_path / "scan", list(shots) or [shot("plain.png", stone())], **more))

    return build


# A floor of solid stone from one side to the other, with its ground picture.
@pytest.fixture
def cave(scan_of):
    def build(picture=None, **more):
        more.setdefault("ground", [block(0, FLOOR, SIZE[0], SIZE[1] - FLOOR)])

        return scan_of(shot("ground.png", picture or ground_picture(), "ground"), **more)

    return build
