import base64
import io

import pytest
from PIL import Image

from pixelize.report import LARGEST_SHOWN, Reporter, agent_name, png_text, project_of, reporter


@pytest.mark.parametrize("folder, name", [
    ("neak-pean", "Neak pean"),
    ("beng-mealea-f2577c", "Beng mealea"),
    ("arcade", "Arcade"),
])
def test_an_agent_is_named_after_its_project(tmp_path, folder, name):
    deep = tmp_path / folder / "concepts" / "scripts"
    deep.mkdir(parents=True)
    (tmp_path / folder / ".git").touch()

    assert project_of(deep) == name


def test_a_name_given_goes_before_the_project(monkeypatch, tmp_path):
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(tmp_path / "temple"))
    assert agent_name() == "Temple"

    monkeypatch.setenv("PIXELIZE_AGENT", "Boss Singha")
    assert agent_name() == "Boss Singha"


def test_only_agents_report(monkeypatch):
    assert reporter() is None

    monkeypatch.setenv("CLAUDECODE", "1")
    monkeypatch.setenv("PIXELIZE_PORT", "9000")
    assert reporter().address == "http://127.0.0.1:9000"


def test_a_huge_sheet_is_sent_smaller():
    png = base64.b64decode(png_text(Image.new("RGB", (LARGEST_SHOWN * 2, 100))))

    assert Image.open(io.BytesIO(png)).size == (LARGEST_SHOWN, 50)


def test_art_goes_on_when_pixelize_is_closed():
    Reporter("Tiles", "http://127.0.0.1:9").report("Wall", "working")
