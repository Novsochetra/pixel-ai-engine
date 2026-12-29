import base64
import io
import json

from PIL import Image
from web import fetch

PAGE = {"Sec-Fetch-Site": "same-origin"}
RED, BLUE, GREEN = (200, 30, 30, 255), (30, 60, 200, 255), (30, 160, 60, 255)


def block(colour: tuple, size: tuple[int, int] = (10, 20)) -> Image.Image:
    return Image.new("RGBA", size, colour)


def png(picture: Image.Image) -> str:
    body = io.BytesIO()
    picture.save(body, "PNG")

    return base64.b64encode(body.getvalue()).decode()


def ask(address: str, action: str, headers: dict | None = None, **given) -> tuple[int, dict]:
    status, body = fetch(f"{address}/api/scenes/{action}", json.dumps(given).encode(), headers)

    return status, json.loads(body)


# An edit of the user's, unless an agent is named.
def edit(address: str, *edits: dict, agent: str = "", scene: int = 1) -> dict:
    status, told = ask(address, "edit", None if agent else PAGE, scene=scene, edits=list(edits), agent=agent)
    assert status == 200, told

    return told


def added(name: str, colour: tuple, *places: list[int], **more) -> dict:
    return {"do": "add", "name": name, "png": png(block(colour)), "places": list(places or ([0, 0],)), **more}


def names_of(scene: dict) -> list[str]:
    return [layer["name"] for layer in scene["layers"]]


def layer_of(scene: dict, name: str) -> dict:
    return next(layer for layer in scene["layers"] if layer["name"] == name)


def seen(address: str, box: str = "0,0,60,40", **more) -> Image.Image:
    query = "&".join(f"{name}={value}" for name, value in {"scene": 1, "box": box, **more}.items())

    return Image.open(io.BytesIO(fetch(f"{address}/api/scenes/look?{query}")[1])).convert("RGBA")
