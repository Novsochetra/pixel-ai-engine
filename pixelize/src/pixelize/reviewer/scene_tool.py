from pixelize.mcp.catalog import AREA, tool
from pixelize.mcp.editor import Editor, Problem, Shown
from pixelize.mcp.preview import whole_box
from pixelize.mcp.scenes_catalog import SCENE
from pixelize.mcp.scenes_seen import ask, drawn, scene_of, screen_of
from pixelize.reviewer.marked import marked
from pixelize.reviewer.tool import LAST_WORD, in_picture, line, send

REVIEW = tool("review_scene", "Have a fresh reviewer look at an area of a scene for things that float, seams, repeats, "
              "wrong sizes and art that does not fit. Each place becomes a note in the scene, which the user sees too. "
              "It costs the user about 10 cents and sends the area to Anthropic, so call it when you think the area is "
              "done, at most 3 times for one area, then ask the user.", {
                  "scene": SCENE,
                  "area": {**AREA, "description": "[left, top, right, bottom] in the scene. The game's screen if left "
                           "out. One or two screens wide is best"},
                  "scroll": {"type": "integer", "description": "In place of area: the game's screen with its left edge "
                             "there, each layer moved by its own speed"},
              }, ["scene"])
TOOLS = [{**REVIEW, "annotations": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": True}}]


# The area with both ends included, as the tools give it.
def area_in(scene: dict, given: dict) -> tuple[int, int, int, int]:
    if "area" in given and "scroll" not in given:
        return tuple(given["area"])

    left, top, right, bottom = screen_of(scene, given.get("scroll"))

    return left, top, right - 1, bottom - 1


def review_scene(editor: Editor, given: dict) -> Shown:
    scene = scene_of(editor, given["scene"])
    left, top, right, bottom = area_in(scene, given)
    if left > right or top > bottom:
        raise Problem("The area is [left, top, right, bottom].")

    # A guide, such as the hero, is not art of the scene.
    scroll = {"scroll": given["scroll"]} if "scroll" in given else {}
    art = drawn(editor, scene, (left, top, right + 1, bottom + 1), {"guides": 0, **scroll})
    found = send(editor, art, scene["name"], "scene")
    places = [in_picture(place, (left, top, right, bottom)) for place in found["places"]]
    notes = [{"words": place["wrong"], "fix": place["fix"], "box": place["area"]} for place in places]
    edit = {"do": "review", "box": [left, top, right, bottom], "places": notes, **scroll}
    made = ask(editor, "edit", {"scene": scene["number"], "edits": [edit]})["made"]

    lines = [f"{line(number, place)} (note {note})"
             for number, (place, note) in enumerate(zip(places, made, strict=True), 1)]
    count = f"{len(places)} to fix" if places else "nothing to fix"
    text = "\n".join([f"Reviewed {scene['name']}: {count}. About {found['cents']} cents.", *lines,
                      f"Keep: {found['keep']}", LAST_WORD, "When you mended one, say so with answer_note."])

    return text, [marked(art, whole_box(art), found["places"])]


HANDLERS = {"review_scene": review_scene}
