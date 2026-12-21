import base64

from pixelize.app.access import is_local, let_in


def basic(name: str, password: str) -> str:
    return "Basic " + base64.b64encode(f"{name}:{password}".encode()).decode()


def test_without_a_password_everyone_is_let_in():
    assert let_in(None, "")


def test_the_password_lets_in_with_any_name():
    assert let_in(basic("", "pixel art"), "pixel art")
    assert let_in(basic("sochea", "pixel art"), "pixel art")
    assert let_in(basic("me", "a:b"), "a:b")


def test_a_wrong_or_missing_password_is_turned_away():
    assert not let_in(None, "pixel art")
    assert not let_in(basic("me", "pixel"), "pixel art")
    assert not let_in("Bearer pixel art", "pixel art")
    assert not let_in("Basic not-base64!", "pixel art")
    assert not let_in("Basic " + base64.b64encode(b"\xff\xfe").decode(), "pixel art")


def test_only_this_computer_counts_as_local():
    assert is_local("127.0.0.1") and is_local("localhost") and is_local("::1")
    assert not is_local("0.0.0.0")
