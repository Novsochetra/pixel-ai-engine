import json

import pytest
from claude_api import failure, message, tool_call
from PIL import Image
from web import fetch

from pixelize.app.api import png_url

pytest.importorskip("anthropic")
fixing = pytest.importorskip("pixelize.reviewer.fixing")

PLACES = [{"number": 2, "area": [1, 1, 3, 3], "wrong": "The edge is soft.", "fix": "Draw one dark pixel."}]
STEPS = [{"do": "pixels", "colour": "#101010", "points": [[1, 1]]}]
DONE = message({"fixed": [2], "said": "The edge is hard now."})


def picture(colour: str = "red", side: int = 16) -> str:
    return png_url(Image.new("RGBA", (side, side), colour))


def news_of(editor, **given) -> tuple[list[dict], dict]:
    address = f"{editor.address}/api/reviewer"
    status, _ = fetch(f"{address}/start?do=fix&page=test&job=1", json.dumps(given).encode())
    assert status == 200
    news = []
    while not news or "part" in news[-1]:
        news += json.loads(fetch(f"{address}/jobs?page=test", b"{}")[1])["done"]

    return [one["part"] for one in news[:-1]], news[-1]


def post(editor, **given) -> tuple[int, dict]:
    _, ended = news_of(editor, **given)

    return (400, {"detail": ended["error"]}) if "error" in ended else (200, ended["answer"])


def start(editor) -> tuple[int, dict]:
    return post(editor, png=picture(), places=PLACES, keep="The shape.", what="hero")


def last_result(claude) -> dict:
    return claude.asked[-1][1]["messages"][-1]["content"][0]


def test_the_page_draws_what_claude_asks_until_claude_is_done(claude, editor):
    claude.reply = tool_call("draw", steps=STEPS)
    status, turn = start(editor)
    assert status == 200 and turn["steps"] == STEPS and not turn["done"]

    claude.reply = DONE
    _, end = post(editor, number=turn["number"], png=picture("blue"), error="")
    assert end == {"done": True, "fixed": [2], "said": "The edge is hard now.", "cents": 12.8}
    assert "256 pixels changed" in last_result(claude)["content"][0]["text"]
    assert last_result(claude)["content"][1]["type"] == "image"


def test_the_page_hears_which_place_claude_works_on(claude, editor):
    claude.reply = tool_call("draw", steps=STEPS, place=2, say="I make   the edge dark")
    _, turn = start(editor)
    assert turn["place"] == 2 and turn["say"] == "I make the edge dark"

    claude.reply = tool_call("look")
    _, turn = post(editor, number=turn["number"], png=picture("blue"), error="")
    assert turn["place"] is None and turn["say"] == ""


def test_the_page_hears_each_stroke_while_claude_writes(claude, editor):
    points = [[x, 1] for x in range(12)]
    steps = [{"do": "pixels", "colour": "#101010", "points": points},
             {"do": "line", "colour": "#202020", "from": [1, 1], "to": [3, 1]},
             {"do": "fill", "colour": "#303030", "at": [5, 5]}]
    claude.reply = tool_call("draw", place=2, say="I make the edge dark", steps=steps)
    claude.reply["content"][0]["thinking"] = "Looking at the edge\nPicking a colour\n"
    parts, ended = news_of(editor, png=picture(), places=PLACES, keep="", what="hero")
    strokes = [step for part in parts for step in part.get("steps", [])]

    assert [part["title"] for part in parts if "title" in part] == ["Looking at the edge", "Picking a colour"]
    assert parts[2] == {"place": 2, "say": "I make the edge dark", "draws": True}
    assert len([step for step in strokes if step["do"] == "pixels"]) > 3
    assert [point for step in strokes if step["do"] == "pixels" for point in step["points"]] == points
    assert strokes[-1] == steps[1] and ended["answer"]["steps"] == steps


def test_a_call_that_is_not_whole_draws_nothing_and_is_asked_for_again(claude, editor):
    claude.reply = tool_call("draw", steps=STEPS)
    claude.reply["content"][1]["written"] = '{"place": 2, "say": "dark", "steps": [{"do": "pixels"'
    _, turn = start(editor)
    assert turn["steps"] == []

    post(editor, number=turn["number"], png=picture(), error="")
    assert last_result(claude)["is_error"] and "not whole JSON" in last_result(claude)["content"][0]["text"]


@pytest.mark.parametrize(("wrong", "told"), [("a broken hand", "says: a broken hand"), ("", "looks off")])
def test_claude_hears_what_the_user_says_about_a_place(claude, editor, wrong, told):
    post(editor, png=picture(), places=[{**PLACES[0], "wrong": wrong, "fix": "", "asked": True}], keep="", what="")
    text = claude.asked[0][1]["messages"][0]["content"][-1]["text"]

    assert "2. [1, 1, 3, 3] The maker marked this place" in text and told in text
    assert "all that is not marked" in text


@pytest.mark.parametrize("path", ["start?do=dance&page=1&job=1", "start?do=fix&page=1", "jobs", "fix"])
def test_an_unknown_request_is_refused(claude, editor, path):
    status, _ = fetch(f"{editor.address}/api/reviewer/{path}", b"{}")

    assert status == 400 and claude.asked == []


def test_claude_gets_the_places_and_the_same_start_each_turn(claude, editor):
    claude.reply = tool_call("look", area=[0, 0, 3, 3], letters=True)
    _, turn = start(editor)
    assert turn["steps"] == []

    post(editor, number=turn["number"], png=picture(), error="")
    first, second = (body for _, body in claude.asked)
    assert first["model"] == "claude-opus-5-6" and first["output_config"]["effort"] == "high"
    assert "2. [1, 1, 3, 3] The edge is soft. Fix: Draw one dark pixel." in first["messages"][0]["content"][-1]["text"]
    assert second["messages"][0] == first["messages"][0] and second["system"] == first["system"]
    assert "Letters from x0" in last_result(claude)["content"][0]["text"]


def test_claude_is_told_what_went_wrong(claude, editor):
    claude.reply = tool_call("draw", steps=[{"do": "smudge"}])
    _, turn = start(editor)
    post(editor, number=turn["number"], png=picture(), error="Step 1: no such step.")
    assert last_result(claude)["is_error"] and "no such step" in last_result(claude)["content"][0]["text"]

    claude.reply = tool_call("look", area=[90, 90, 99, 99])
    _, turn = start(editor)
    post(editor, number=turn["number"], png=picture(), error="")
    assert last_result(claude)["is_error"] and "outside" in last_result(claude)["content"][0]["text"]


def test_a_fix_stops_at_its_limit_of_cost(claude, editor, monkeypatch):
    monkeypatch.setattr(fixing, "MOST_CENTS", 10)
    claude.reply = tool_call("look")
    number = start(editor)[1]["number"]
    post(editor, number=number, png=picture(), error="")
    _, end = post(editor, number=number, png=picture(), error="")

    assert end["done"] and "limit" in end["said"] and len(claude.asked) == 2


@pytest.mark.parametrize(("answer", "told"), [
    ((402, failure("billing_error", "Payment required.")), "used up"),
    ((200, message({}, "refusal")), "safety check"),
    ((200, message({}, "max_tokens")), "whole answer"),
    ((200, message({"said": "no list"})), "whole answer"),
])
def test_a_fix_that_fails_says_why(claude, editor, answer, told):
    claude.status, claude.reply = answer
    status, found = start(editor)

    assert status == 400 and told in found["detail"]


@pytest.mark.parametrize(("given", "told"), [
    ({"number": 999_999, "png": picture()}, "over"),
    ({"png": picture()}, "which places"),
    ({"png": picture(), "places": [], "keep": ""}, "1 to 8"),
    ({"png": 5, "places": PLACES, "keep": ""}, "PNG"),
])
def test_a_wrong_request_costs_nothing(claude, editor, given, told):
    status, answer = post(editor, **given)

    assert status == 400 and told in answer["detail"] and claude.asked == []


def test_a_picture_of_another_size_ends_the_fix(claude, editor):
    claude.reply = tool_call("look")
    _, turn = start(editor)
    status, answer = post(editor, number=turn["number"], png=picture(side=8), error="")

    assert status == 400 and "changed its size" in answer["detail"]


def test_only_the_latest_fixes_are_kept(claude, editor):
    claude.reply = tool_call("look")
    numbers = [start(editor)[1]["number"] for _ in range(fixing.MOST_FIXES + 1)]

    assert numbers[0] not in fixing.FIXES and numbers[-1] in fixing.FIXES
