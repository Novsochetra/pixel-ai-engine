import io
import sys

from fastapi.testclient import TestClient
from PIL import Image
from pixel_data.dashboard.jobs import Jobs

from pixel_server.app import create_app


def test_a_chatgpt_sheet_wider_than_animate_uploads_is_taken(tmp_path):
    # ChatGPT's six-effect sheet is 2172 x 724, over the 2048 pixels Animate's uploads allow, and
    # Krea saves WebP: pictures to pixelize have their own, larger limit and take both.
    jobs = Jobs(tmp_path / "jobs", tmp_path, command=[sys.executable, "-c", "pass"], cwd=tmp_path)
    client = TestClient(create_app(jobs), headers={"sec-fetch-site": "same-origin"})
    body = io.BytesIO()
    Image.new("RGB", (2172, 724), (20, 20, 30)).save(body, "WEBP")

    added = client.post("/api/pixelize/pictures?name=effects.webp", content=body.getvalue(),
                        headers={"content-type": "image/webp"})

    assert added.status_code == 200
    assert added.json()["picture"]["label"] == "effects"
