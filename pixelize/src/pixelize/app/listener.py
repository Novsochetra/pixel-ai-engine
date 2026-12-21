import sys
from http.server import ThreadingHTTPServer


class Listener(ThreadingHTTPServer):
    # A page that reloads or closes hangs up on the request it keeps waiting for Claude. Nobody is
    # left to answer, so that is no fault to print.
    def handle_error(self, request, client_address) -> None:
        if not isinstance(sys.exception(), ConnectionError):
            super().handle_error(request, client_address)
