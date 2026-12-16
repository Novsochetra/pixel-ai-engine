import io
import sys

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from pixel_data.dashboard.jobs import Jobs

from pixel_server.app import create_app

SAME_SITE = {"sec-fetch-site": "same-origin"}


def sprite_png(scale: int = 8) -> bytes:
    sprite = Image.new("RGB", (16, 16), (255, 255, 255))
    sprite.paste((40, 80, 200), (4, 4, 12, 14))
    sprite.paste((240, 190, 150), (5, 1, 11, 4))
    sprite.putpixel((6, 2), (40, 200, 60))
    body = io.BytesIO()
    sprite.resize((16 * scale, 16 * scale), Image.NEAREST).save(body, "PNG")

    return body.getvalue()


@pytest.fixture
def client(tmp_path):
    jobs = Jobs(tmp_path / "jobs", tmp_path, command=[sys.executable, "-c", "pass"], cwd=tmp_path)

    return TestClient(create_app(jobs), headers=SAME_SITE)


def add(client, body: bytes, name: str = "hero.png", kind: str = "image/png"):
    return client.post(f"/api/pixelize/pictures?name={name}", content=body, headers={"content-type": kind})


def test_a_picture_is_added_pixelized_listed_and_served(client):
    picture = add(client, sprite_png()).json()["picture"]

    made = client.post("/api/pixelize", json={"picture": picture["value"], "colours": "8"})

    assert made.status_code == 200
    result = made.json()["pixelized"]
    assert (result["width"], result["height"], result["pixel"]) == (16, 16, 8.0)
    assert result["colours"] <= 8
    assert [shown["label"] for shown in result["pictures"]] == ["Pixel art", "Original"]
    assert client.get("/api/pixelized").json()["pixelized"][0]["folder"] == result["folder"]
    assert client.get("/api/pixelize/pictures").json()["pictures"] == [picture]

    pixel = client.get(result["pictures"][0]["src"])
    assert pixel.status_code == 200 and Image.open(io.BytesIO(pixel.content)).size == (16, 16)


def test_pixelizing_again_keeps_the_first_result(client):
    picture = add(client, sprite_png()).json()["picture"]["value"]

    first = client.post("/api/pixelize", json={"picture": picture}).json()["pixelized"]
    second = client.post("/api/pixelize", json={"picture": picture, "palette": "pico-8"}).json()["pixelized"]

    assert second["folder"] == f"{first['folder']}-2"
    assert len(client.get("/api/pixelized").json()["pixelized"]) == 2


def test_a_result_is_deleted_whole_and_brought_back(client):
    picture = add(client, sprite_png()).json()["picture"]["value"]
    folder = client.post("/api/pixelize", json={"picture": picture}).json()["pixelized"]["folder"]

    trashed = client.post("/api/pixelized/trash", json={"folder": folder}).json()
    assert client.get("/api/pixelized").json()["pixelized"] == []

    client.post("/api/pixelized/restore", json=trashed)
    assert client.get("/api/pixelized").json()["pixelized"][0]["folder"] == folder


def test_refusals_say_what_to_do(client):
    assert add(client, b"GIF89a", kind="image/gif").status_code == 415
    assert add(client, b"not a picture").json()["detail"].startswith("The file is not a picture")

    refused = client.post("/api/pixelize", json={"picture": "nothing.png"})
    assert (refused.status_code, refused.json()["detail"]) == (400, "Choose a picture, or add one.")
