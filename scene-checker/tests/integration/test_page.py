import pytest

from scene_checker.checking import check


@pytest.fixture(autouse=True)
def checked(folder):
    return check(folder)


def test_the_page_and_its_parts_are_served(page):
    for path in ("/", "/js/main.js", "/css/page.css", "/shared/js/dom.js", "/shared/css/themes.css"):
        assert page.ask(path)[0] == 200


def test_no_file_outside_the_page_is_served(page):
    assert page.ask("/../server.py")[0] == 404
    assert page.ask("/shared/../server.py")[0] == 404


def test_a_scan_comes_with_its_pictures_and_marks(page):
    shown = page.read("/api/scan?scan=0")

    assert {mark["fault"] for mark in shown["report"]["marks"]} == {"gap", "floating"}
    assert page.ask("/api/picture?scan=0&shot=0")[1].startswith(b"\x89PNG")
    assert page.read("/api/scans") == [{"scan": 0, "game": "test-game", "scene": "cave", "open": 2}]


def test_a_mark_can_be_settled_and_opened_again(page):
    mark = page.read("/api/scan?scan=0")["report"]["marks"][0]
    page.ask("/api/state", {"scan": 0, "id": mark["id"], "state": "fine"})
    assert page.read("/api/scans")[0]["open"] == 1

    page.ask("/api/state", {"scan": 0, "id": mark["id"], "state": "open"})
    assert page.read("/api/scans")[0]["open"] == 2


def test_a_circle_can_be_saved_and_removed(page):
    spot = {"scan": 0, "zone": "0", "x": 300, "y": 100, "width": 20, "height": 20}
    assert page.ask("/api/circle", {**spot, "words": " "})[0] == 400
    assert page.ask("/api/circle", {**spot, "words": "Odd."})[0] == 200

    mine = next(mark for mark in page.read("/api/scan?scan=0")["report"]["marks"] if mark["foundBy"] == "user")
    assert page.ask("/api/remove", {"scan": 0, "id": mine["id"]})[0] == 200
    assert page.read("/api/scans")[0]["open"] == 2


@pytest.mark.parametrize("body", [[], {}, {"scan": 7}, {"scan": 0, "id": "none", "state": "fine"},
                                  {"scan": 0, "x": "a", "words": "Odd."}])
def test_nonsense_gets_a_plain_answer(page, body):
    for action in ("state", "circle", "remove", "none"):
        assert page.ask(f"/api/{action}", body)[0] == 400


def test_another_site_gets_nothing(page):
    assert page.ask("/api/scans", Origin="http://elsewhere.example")[0] == 403
    assert page.ask("/api/scans", Host="elsewhere.example")[0] == 403
    assert page.ask("/api/state", {"scan": 0}, Origin="http://elsewhere.example")[0] == 403
