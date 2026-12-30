from concurrent.futures import ThreadPoolExecutor

from pixelize.app.relay import Relay


def test_targeted_commands_stay_in_the_selected_window():
    relay = Relay()
    relay.claim("first")
    relay.claim("second")
    with ThreadPoolExecutor() as pool:
        sent = pool.submit(relay.send, {"do": "draw", "_page": "first"}, 5)
        assert relay.take("second", 0.05) is None
        command = relay.take("first", 5)
        relay.answer(command["number"], {"ok": True})

        assert sent.result(5) == {"ok": True}


def test_closed_windows_are_removed_from_the_list():
    relay = Relay()
    relay.claim("first")
    relay.see("first", {"protocol": 2})
    relay.leave("first")
    relay.see("first", {"protocol": 2})

    assert relay.open_windows() == []
