import time
from concurrent.futures import ThreadPoolExecutor

from pixelize.app.board import FORGET_AFTER, KEPT_AGENTS, KEPT_ARTS, Board, Picture, Report

PICTURE = Picture(b"png", 32, 16)


def names(board: Board) -> list[str]:
    return [agent["name"] for agent in board.wait(0)["agents"]]


def arts(board: Board) -> list[dict]:
    return board.wait(0)["agents"][0]["arts"]


def test_a_waiting_page_hears_of_a_report_at_once():
    board = Board()
    with ThreadPoolExecutor() as pool:
        waiting = pool.submit(board.wait, board.version, 5)
        board.report(Report("Tiles", "Wall", "working", picture=PICTURE))

        assert waiting.result(1)["agents"][0]["arts"][0]["width"] == 32


def test_a_page_that_saw_everything_waits_and_gets_the_same_again():
    board = Board()

    assert board.wait(board.version, 0.01) == {"version": board.version, "agents": []}


def test_the_art_reported_last_is_the_last_one_and_keeps_its_picture():
    board = Board()
    board.report(Report("Tiles", "Wall", "working", picture=PICTURE))
    board.report(Report("Tiles", "Floor", "working"))
    board.report(Report("Tiles", "Wall", "done"))

    assert [(art["name"], art["state"], art["drawn"]) for art in arts(board)] == [
        ("Floor", "working", 0), ("Wall", "done", 1)]
    assert board.picture(arts(board)[1]["id"]) == b"png"
    assert board.picture(999) is None


def test_it_keeps_only_the_newest_art_and_agents():
    board = Board()
    for number in range(KEPT_ARTS + 3):
        board.report(Report("Tiles", f"Art {number}", "done"))

    assert [art["name"] for art in arts(board)][0] == "Art 3" and len(arts(board)) == KEPT_ARTS

    for number in range(KEPT_AGENTS):
        board.report(Report(f"Agent {number}", "Wall", "done"))

    assert len(names(board)) == KEPT_AGENTS and "Tiles" not in names(board)


def test_an_agent_not_heard_from_for_long_is_forgotten():
    board = Board()
    board.report(Report("Old", "Wall", "done"))
    board.agents["Old"].arts[0].changed -= FORGET_AFTER + 1
    board.report(Report("New", "Wall", "done"))

    assert names(board) == ["New"]


def test_a_report_that_waited_never_replaces_a_newer_one():
    board = Board()
    board.report(Report("Tiles", "Wall", "done"))
    board.report(Report("Tiles", "Wall", "working", at=1000.0))
    board.report(Report("Tiles", "Floor", "working", at=time.time() - 60))

    assert [(art["name"], art["state"]) for art in arts(board)] == [("Wall", "done"), ("Floor", "working")]
