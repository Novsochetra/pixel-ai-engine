import io
import urllib.error
import urllib.request

from PIL import Image


def fetch(url: str, body: bytes | None = None, headers: dict | None = None) -> tuple[int, bytes]:
    request = urllib.request.Request(url, data=body, headers=headers or {}, method="POST" if body else "GET")
    try:
        with urllib.request.urlopen(request) as reply:
            return reply.status, reply.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()


def picture_png() -> bytes:
    body = io.BytesIO()
    Image.new("RGB", (64, 64), (200, 40, 40)).resize((512, 512), Image.NEAREST).save(body, "PNG")

    return body.getvalue()
