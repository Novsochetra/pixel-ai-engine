import json
from types import SimpleNamespace

import pytest
from PIL import Image

claude = pytest.importorskip("pixelize.reviewer.claude")


# Reviews were sometimes done by Opus 5.5, as a stand-in the API chose; the user wants Opus 5.6 only.
def test_no_other_model_steps_in(monkeypatch):
    asked = {}

    class Stream(list):
        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

        def get_final_message(self):
            return None

    def stream(**request) -> Stream:
        asked.update(request)

        return Stream()

    class Client:
        messages = SimpleNamespace(stream=stream)

    from pixelize.reviewer.ask import ask
    from pixelize.reviewer.sent import enlarged

    monkeypatch.setattr(claude, "signed_in", lambda: Client)
    ask(enlarged(Image.new("RGB", (8, 8))), "tile", False, print)

    assert asked["model"] == "claude-opus-5-6" and asked["output_config"]["effort"] == "high"
    assert "fallback" not in json.dumps(sorted(asked))
