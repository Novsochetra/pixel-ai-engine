from pixelize.mcp.editor import Editor, Shown
from pixelize.mcp.tools import changed


def frame_command(editor: Editor, given: dict, action: str) -> Shown:
    fields = {key: given[key] for key in ("picture", "columns", "rows", "column", "row", "steps", "ms") if key in given}
    command = {"do": action, **fields, "agent": editor.agent,
               "expectedVersion": editor.version(given["picture"], given.get("expected_version"))}

    answer = editor.ask(command)
    if action == "frameDuration":
        return f"Picture {given['picture']}: frame duration set to {answer.get('ms')} ms.", []

    return changed(answer)


def edit_frame(editor: Editor, given: dict) -> Shown:
    return frame_command(editor, given, "editFrame")


def duplicate_frame(editor: Editor, given: dict) -> Shown:
    return frame_command(editor, given, "duplicateFrame")


def set_frame_duration(editor: Editor, given: dict) -> Shown:
    return frame_command(editor, given, "frameDuration")


HANDLERS = {"set_frame_duration": set_frame_duration, "edit_frame": edit_frame, "duplicate_frame": duplicate_frame}
