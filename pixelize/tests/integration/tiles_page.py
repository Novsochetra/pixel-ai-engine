import base64
import io
import json

from PIL import Image
from tile_art import decor, pattern
from web import fetch

PAGE = {"Sec-Fetch-Site": "same-origin"}


def painting(picture: Image.Image, source: str = "bank.png") -> dict:
    body = io.BytesIO()
    picture.save(body, "PNG")

    return {"source": source, "png": base64.b64encode(body.getvalue()).decode()}


def ask(address: str, action: str, headers: dict | None = None, **given) -> tuple[int, dict]:
    status, body = fetch(f"{address}/api/tiles/{action}", json.dumps(given).encode(), headers)

    return status, json.loads(body)


def new_set(address: str, headers: dict | None = None, **given) -> dict:
    paintings = {"pattern": painting(pattern()), "decor": painting(decor())}
    status, tiles = ask(address, "new", headers, **{"name": "Bank", "agent": "Tiles", "paintings": paintings, **given})
    assert status == 200, tiles

    return tiles


def sets_at(address: str) -> list[dict]:
    return json.loads(fetch(address + "/api/tiles")[1])["sets"]
