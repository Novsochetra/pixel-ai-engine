import base64
import io
import json

import pytest
from claude_api import GOOD, failure, message
from PIL import Image
from web import fetch, picture_png
from window import call, text_of

pytest.importorskip("anthropic")
pytest.importorskip("pixelize.reviewer.page")


def review(editor, what: str = "a%20red%20wall") -> tuple[int, dict]:
    status, body = fetch(f"{editor.address}/api/reviewer?what={what}", picture_png())

    return status, json.loads(body)


def test_a_review_names_places_in_the_pixels_of_the_art(claude, editor):
    status, answer = review(editor)

    assert status == 200 and answer["keep"] == "The clear shape."
    # 512 pixels of art go out 2 times bigger.
    assert answer["places"][0]["area"] == [50, 100, 99, 149]
    assert answer["cents"] == 6.4
    assert answer["by"] == "Opus 5.6, high effort"


def test_claude_gets_the_liked_art_first_and_then_the_picture(claude, editor):
    review(editor)
    body = claude.asked[0][1]
    content = body["messages"][0]["content"]

    assert "Matte and old, never plastic" in body["system"]
    assert [block["type"] for block in content] == ["image", "image", "image", "text", "image", "text"]
    assert content[3]["cache_control"] == {"type": "ephemeral"} and "a red wall" in content[5]["text"]
    sent = Image.open(io.BytesIO(base64.b64decode(content[4]["source"]["data"])))
    assert sent.size == (1024, 1024)


@pytest.mark.parametrize(("answer", "told"), [
    ((400, failure("invalid_request_error", "Your credit balance is too low to access the Anthropic API.")), "used up"),
    ((402, failure("billing_error", "Payment required.")), "used up"),
    ((401, failure("authentication_error", "invalid x-api-key")), "did not accept the sign-in"),
    ((400, failure("invalid_request_error", "Odd request.")), "Odd request."),
    ((200, message({}, "refusal")), "safety check"),
    ((200, message({}, "max_tokens")), "whole answer"),
    ((200, message({})), "whole answer"),
    ((200, message({"keep": "x", "places": [{"wrong": "no box"}]})), "whole answer"),
    ((200, {**message(GOOD), "content": None}), "whole answer"),
    ((200, {**message(GOOD), "usage": None}), "whole answer"),
    ((200, ["not a message"]), "whole answer"),
    ((529, failure("overloaded_error", "Overloaded")), "Try again in a minute"),
])
def test_a_review_that_fails_says_why(claude, editor, answer, told):
    claude.status, claude.reply = answer
    status, found = review(editor)

    assert status == 400 and told in found["detail"]
    assert len(claude.asked) == 1


def test_a_lost_style_page_is_named(claude, editor, monkeypatch, tmp_path):
    monkeypatch.setattr("pixelize.reviewer.prompt.STYLE", tmp_path)
    status, answer = review(editor)

    assert status == 400 and "style.md" in answer["detail"]


def test_without_a_sign_in_it_says_how_to_sign_in(claude, editor, monkeypatch, tmp_path):
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    monkeypatch.setenv("HOME", str(tmp_path))
    status, answer = review(editor)

    assert status == 400 and "ant auth login" in answer["detail"]
    assert claude.asked == []


def test_an_agent_gets_the_places_with_a_marked_picture(claude, editor, window):
    result = call(editor, "review", picture=1, area=[8, 8, 23, 23], what="hero")

    assert "Reviewed: 1 to fix. About 6.4 cents." in text_of(result)
    # The part goes out 16 times bigger and starts at 8,8.
    assert "1. [14, 20, 20, 23] The edge is soft. Fix: Draw one dark pixel." in text_of(result)
    assert len(result["content"]) == 2


def test_the_user_sees_the_places_an_agent_gets(claude, editor, window):
    call(editor, "review", picture=1, area=[8, 8, 23, 23], what="hero", agent="Temple tiles")
    read, reviewed = window.commands
    where = {"agent": "Temple tiles", "area": [8, 8, 23, 23]}
    assert {**where, "do": "read", "does": "has this reviewed"}.items() <= read.items()
    assert {**where, "do": "reviewed", "cents": 6.4}.items() <= reviewed.items()
    assert reviewed["places"][0]["area"] == [14, 20, 20, 23]


def test_a_review_works_with_a_window_that_cannot_show_it(claude, editor, window):
    window.unknown = {"reviewed"}

    assert "1 to fix" in text_of(call(editor, "review", picture=1, what="hero"))


def test_another_site_cannot_spend_the_credit(claude, editor):
    status, _ = fetch(f"{editor.address}/api/reviewer", picture_png(), {"Origin": "https://elsewhere.example"})

    assert status == 403 and claude.asked == []


def test_the_page_gets_the_reviewers_files_only_when_it_is_on(claude, editor, server):
    assert json.loads(fetch(f"{editor.address}/api/options")[1])["reviewer"] is True
    assert fetch(f"{editor.address}/reviewer/review.js")[0] == 200
    assert fetch(f"{editor.address}/reviewer/../ask.py")[0] == 404

    server.RequestHandlerClass.reviewer = None
    assert fetch(f"{editor.address}/reviewer/review.js")[0] == 404
