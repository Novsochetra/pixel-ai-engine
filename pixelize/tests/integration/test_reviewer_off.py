import json
import sys

import pytest
from web import fetch, picture_png
from window import call, text_of

from pixelize.app import server as app
from pixelize.guest import reviewer_part


def test_it_is_off_until_it_is_turned_on(address):
    assert json.loads(fetch(f"{address}/api/options")[1])["reviewer"] is False
    assert fetch(f"{address}/api/reviewer", picture_png())[0] == 404
    assert fetch(f"{address}/reviewer/review.js")[0] == 404


def test_an_agent_is_told_that_reviews_are_off(editor, window):
    pytest.importorskip("pixelize.reviewer.tool")
    result = call(editor, "review", picture=1, what="hero")

    assert result["isError"] and "Reviews are off" in text_of(result)


def test_a_reviewer_that_was_deleted_is_no_error(monkeypatch):
    monkeypatch.setitem(sys.modules, "pixelize.reviewer", None)
    monkeypatch.delitem(sys.modules, "pixelize.reviewer.tool", raising=False)

    assert reviewer_part("tool") is None


@pytest.mark.parametrize(("password", "missing", "told"), [
    ("pixel art", None, "password"),
    ("", "pixelize.reviewer", "is not here"),
    ("", "anthropic", "uv sync --extra reviewer"),
])
def test_turning_it_on_says_what_is_missing(monkeypatch, password, missing, told):
    if missing:
        monkeypatch.setitem(sys.modules, missing, None)

    for name in ("page", "ask", "answer", "claude", "fixing"):
        monkeypatch.delitem(sys.modules, f"pixelize.reviewer.{name}", raising=False)

    if missing == "anthropic":
        pytest.importorskip("pixelize.reviewer.prompt")

    with pytest.raises(RuntimeError, match=told):
        app.reviewer_page(password)
