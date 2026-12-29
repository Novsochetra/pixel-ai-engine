import json
import urllib.error
import urllib.request
from urllib.parse import urlencode

from PIL import Image

from pixelize.mcp.catalog import AREA, PICTURE, tool
from pixelize.mcp.editor import Editor, Problem, Shown, image_of, title
from pixelize.mcp.look import area_in
from pixelize.mcp.preview import Box
from pixelize.reviewer.marked import marked
from pixelize.reviewer.prompt import png_of

TIMEOUT = 600
OFF = ("Reviews are off. Only the user turns them on: stop Pixelize, then start it with `uv run --extra reviewer "
       "pixelize-app --reviewer`. Go on without a review.")
LAST_WORD = "Look at each place yourself: the reviewer can be wrong. The user has the last word on the art."

REVIEW = tool("review", "Have a fresh reviewer compare a picture, or one area of it, with art the user already likes. "
              "It marks the places to fix and says how. It costs the user about 10 cents and sends the picture to "
              "Anthropic, so call it when you think the art is done, at most 3 times for one art, then ask the user.",
              {"picture": PICTURE, "area": AREA,
               "what": {"type": "string", "description": "What it is and where it is seen, such as \"wall tile, far "
                        "behind the fight\""}}, ["picture", "what"])
TOOLS = [{**REVIEW, "annotations": {"readOnlyHint": True, "destructiveHint": False, "openWorldHint": True}}]


def send(editor: Editor, art: Image.Image, what: str, kind: str = "") -> dict:
    query = urlencode({"what": what, "kind": kind})
    request = urllib.request.Request(f"{editor.address}/api/reviewer?{query}", data=png_of(art),
                                     headers={"Content-Type": "image/png"}, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as reply:
            return json.load(reply)
    except urllib.error.HTTPError as error:
        raise Problem(OFF if error.code == 404 else editor.reason(error)) from None


def line(number: int, place: dict) -> str:
    return f"{number}. {place['area']} {place['wrong']} Fix: {place['fix']}"


def in_picture(place: dict, box: Box) -> dict:
    left, top, right, bottom = place["area"]

    return {**place, "area": [left + box[0], top + box[1], right + box[0], bottom + box[1]]}


def review(editor: Editor, given: dict) -> Shown:
    answer = editor.ask({"do": "read", "picture": given["picture"], "agent": editor.agent, "does": "has this reviewed",
                         "area": given.get("area")})
    image = image_of(answer["png"])
    box = area_in(image, given.get("area"))
    found = send(editor, image.crop(box), given["what"])

    places = [in_picture(place, box) for place in found["places"]]
    editor.tell({"do": "reviewed", "picture": given["picture"], "agent": editor.agent, "places": places,
                 "area": [box[0], box[1], box[2] - 1, box[3] - 1],
                 **{name: found[name] for name in ("keep", "cents", "by")}})
    lines = [line(number, place) for number, place in enumerate(places, 1)]
    count = f"{len(places)} to fix" if places else "nothing to fix"
    editor.report(answer["name"], "working", None, f"Reviewed: {count}")
    text = "\n".join([f"{title(answer)} Reviewed: {count}. About {found['cents']} cents.", *lines,
                      f"Keep: {found['keep']}", LAST_WORD])

    return text, [marked(image, box, places)]


HANDLERS = {"review": review}
