import json

import pytest
from PIL import Image

claude = pytest.importorskip("pixelize.reviewer.claude")


# Reviews were sometimes done by Opus 5.5, as a stand-in the API chose; the user wants Opus 5.6 only.
def test_no_other_model_steps_in(monkeypatch):
    asked = {}

    class Client:
        class messages:
            create = staticmethod(lambda **request: asked.update(request))

    from pixelize.reviewer.ask import ask
    from pixelize.reviewer.sent import enlarged

    monkeypatch.setattr(claude, "signed_in", lambda: Client)
    ask(enlarged(Image.new("RGB", (8, 8))), "tile")

    assert asked["model"] == "claude-opus-5-6" and asked["output_config"]["effort"] == "high"
    assert "fallback" not in json.dumps(sorted(asked))
