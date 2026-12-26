from concurrent.futures import ThreadPoolExecutor

import pytest

from pixelize.app.relay import NoWindow, Relay


def test_a_command_goes_to_the_window_and_its_answer_comes_back():
    relay = Relay()
    relay.claim("one")
    with ThreadPoolExecutor() as pool:
        sent = pool.submit(relay.send, {"do": "list"}, 5)
        command = relay.take("one", 5)
        relay.answer(command["number"], {"pictures": []})

        assert command["do"] == "list" and sent.result(5) == {"pictures": []}


def test_the_window_used_last_gets_the_commands():
    relay = Relay()
    relay.claim("old")
    relay.claim("new")
    relay.commands.append({"do": "list"})

    assert relay.take("old", 0.01) is None
    assert relay.take("new", 0.01) == {"do": "list"}


def test_a_window_left_open_takes_over_when_the_other_closes():
    relay = Relay()
    relay.claim("left")
    relay.claim("closed")
    relay.leave("closed")
    relay.commands.append({"do": "list"})

    assert relay.take("closed", 0.01) is None
    assert relay.take("left", 0.01) == {"do": "list"}


def test_without_a_window_it_says_so():
    relay = Relay()
    relay.window_wait = 0.01

    with pytest.raises(NoWindow, match="No Pixelize window"):
        relay.send({"do": "list"})


def test_a_command_waits_for_a_window_that_comes_back_after_a_restart():
    relay = Relay()
    with ThreadPoolExecutor() as pool:
        sent = pool.submit(relay.send, {"do": "list"}, 5)
        relay.answer(relay.take("one", 5)["number"], {"pictures": []})

        # Well under the five seconds it would wait for a window: it is woken, not timed out.
        assert sent.result(1) == {"pictures": []}


def test_a_window_that_does_not_answer_leaves_no_command_behind():
    relay = Relay()
    relay.claim("frozen")

    with pytest.raises(NoWindow, match="did not answer"):
        relay.send({"do": "draw"}, 0.01)

    # A late draw would change the picture after Claude was told that it failed.
    assert relay.commands == [] and relay.answers == {}
