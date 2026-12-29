import base64
import binascii
import hmac
from urllib.parse import urlsplit

LOOPBACK = {"127.0.0.1", "localhost", "::1"}


def is_local(host: str) -> bool:
    return host in LOOPBACK


# Any name goes with the password, so a phone's browser has only one field to remember.
def let_in(header: str | None, password: str) -> bool:
    if not password:
        return True

    scheme, _, encoded = (header or "").partition(" ")
    if scheme.lower() != "basic":
        return False

    try:
        _, _, given = base64.b64decode(encoded, validate=True).decode().partition(":")
    except (binascii.Error, UnicodeDecodeError):
        return False

    # A near miss takes as long as a far one, so the password cannot be found a letter at a time.
    return hmac.compare_digest(given.encode(), password.encode())


# Only this page may post: another site open in the browser cannot use this server. Without a
# password the host must be this computer too, as a site can point its own name at it.
def is_own_page(host: str, origin: str | None, has_password: bool) -> bool:
    own_host = has_password or urlsplit(f"//{host}").hostname in LOOPBACK

    return own_host and (origin is None or urlsplit(origin).netloc == host)
