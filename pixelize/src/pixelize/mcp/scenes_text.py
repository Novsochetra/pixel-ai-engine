from pixelize.scenes.scroll import Lay, places_of, starts_of

MOST_LAYERS = 150
OPEN_COLOURS = "MORE THAN 256 COLOURS: this is no pixel art yet, use pixelize"
FLAGS = {"is_hidden": "hidden", "is_locked": "locked", "is_mirrored": "mirrored", "is_guide": "guide"}

Box = tuple[int, int, int, int]


def listed(scene: dict) -> str:
    folder = f" in {scene['folder']}" if scene["folder"] else ""
    maker = scene["agent"] or "the user"

    return f"Scene {scene['number']}, {scene['name']}{folder}, by {maker}, {scene['layers']} layers."


def pictures_of(scene: dict) -> dict[int, dict]:
    return {picture["id"]: picture for picture in scene["pictures"]}


def box_of(layer: dict, pictures: dict[int, dict]) -> Box:
    picture = pictures[layer["picture"]]

    return layer["x"], layer["y"], layer["x"] + picture["width"], layer["y"] + picture["height"]


def way_of(layer: dict) -> list[str]:
    start = f" from {layer['start']}" if layer["start"] else ""
    speed = [f"speed {layer['speed']}{start}"] if layer["speed"] != 1 else []

    return speed + (["repeated sideways"] if layer["is_repeated"] else [])


def layer_line(layer: dict, scene: dict, pictures: dict[int, dict]) -> str:
    picture = pictures[layer["picture"]]
    copies = sum(other["picture"] == layer["picture"] for other in scene["layers"])
    left, top, right, bottom = box_of(layer, pictures)
    facts = [f"Layer {layer['id']}, {layer['name']}: {picture['width']}x{picture['height']} at {left},{top} "
             f"to {right - 1},{bottom - 1}, picture {picture['id']}{f' (on {copies} layers)' if copies > 1 else ''}"]
    facts += way_of(layer)
    facts += [f"in group {layer['group']}"] if layer["group"] else []
    facts += [word for field, word in FLAGS.items() if layer[field]]
    facts += [OPEN_COLOURS] if picture["colours"] is None else []

    return ", ".join(facts) + "."


def layers_seen(scene: dict, box: Box, scroll: int | None) -> list[dict]:
    pictures = pictures_of(scene)
    lay = Lay(starts_of(scene["layers"]), scene["width"], scroll)
    level = [layer for layer in reversed(scene["layers"])
             if layer["y"] < box[3] and layer["y"] + pictures[layer["picture"]]["height"] > box[1]]

    return [layer for layer in level
            if places_of(layer, pictures[layer["picture"]]["width"], (box[0], box[2]), lay)]


def layer_lines(scene: dict, box: Box, scroll: int | None) -> list[str]:
    pictures, seen = pictures_of(scene), layers_seen(scene, box, scroll)
    lines = [layer_line(layer, scene, pictures) for layer in seen[:MOST_LAYERS]]
    rest = len(seen) - MOST_LAYERS

    return ["Layers here, from the front to the back:" if seen else "No layer lies here.", *lines,
            *([f"And {rest} more: look at a smaller area to read them."] if rest > 0 else [])]


def note_line(note: dict) -> str:
    by = "The reviewer's note" if note["is_review"] else f"Note of {note['by'] or 'the user'}"
    scroll = "" if note["scroll"] is None else f" with scroll {note['scroll']}"
    fix = f" Fix: {note['fix']}" if note["fix"] else ""

    return f"{by}, number {note['id']}, at {note['box']}{scroll}: {note['words']}{fix}"


def told(scene: dict, box: Box, scroll: int | None = None) -> str:
    size = (f"Scene {scene['number']}, {scene['name']}, {scene['width']}x{scene['height']}. The game's screen is "
            f"{scene['frame_width']}x{scene['frame_height']}, now at {scene['frame_x']},{scene['frame_y']}. "
            f"It uses {scene['colours']} colours in all.")
    seen = [] if scroll is None else [f"You see it as the game shows it with the screen's left edge at {scroll}. The "
                                      "places below are where the layers lie."]
    marks = [f"Mark {mark['id']}, {mark['name']}, at x {mark['x']}." for mark in scene["marks"]]
    groups = [f"Group {group['id']}, {group['name']}{', hidden' if group['is_hidden'] else ''}"
              f"{', locked' if group['is_locked'] else ''}." for group in scene["groups"]]
    notes = [note_line(note) for note in scene["notes"] if not note["is_done"]]

    return "\n".join([size, *seen, *marks, *groups, *layer_lines(scene, box, scroll), *notes])
