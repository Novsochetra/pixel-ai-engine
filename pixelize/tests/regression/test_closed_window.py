import socket
import struct
import threading
import time

from pixelize.app.server import serve

RESET_ON_CLOSE = struct.pack("ii", 1, 0)


def wait_for_page(relay, page: str) -> None:
    deadline = time.monotonic() + 5
    while relay.page != page:
        assert time.monotonic() < deadline, "the server never took the request"
        time.sleep(0.01)


def test_a_window_closed_while_it_waits_for_claude_prints_no_error(capsys):
    # Regression: the page always has one request waiting for Claude, so each reload or closed tab
    # could print a BrokenPipeError traceback in the terminal.
    with serve(0) as server:
        relay = server.RequestHandlerClass.relay
        browser = socket.create_connection(server.server_address)
        browser.sendall(b"POST /api/claude/next?page=one HTTP/1.1\r\nHost: 127.0.0.1\r\nContent-Length: 2\r\n\r\n{}")
        answering = threading.Thread(target=server.process_request_thread, args=server.get_request())
        answering.start()
        wait_for_page(relay, "one")

        browser.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, RESET_ON_CLOSE)
        browser.close()
        relay.leave("one")
        answering.join(5)

    assert not answering.is_alive()
    assert capsys.readouterr().err == ""


def test_a_real_fault_is_still_printed(capsys):
    with serve(0) as server:
        try:
            raise ValueError("a real fault")
        except ValueError:
            server.handle_error(None, ("127.0.0.1", 1))

    assert "a real fault" in capsys.readouterr().err
