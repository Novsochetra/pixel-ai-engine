from pixelize.mcp.editor import Editor, Shown, title
from pixelize.mcp.tools import changed


def focus_picture(editor: Editor, given: dict) -> Shown:
    answer = editor.ask({"do": "focus", "picture": given["picture"]})

    return f"Showing {title(answer)}", []


def undo_agent(editor: Editor, given: dict) -> Shown:
    command = {"do": "undoAgent", "picture": given["picture"], "agent": editor.agent, "redo": given.get("redo", False),
               "expectedVersion": editor.version(given["picture"], given.get("expected_version"))}

    answer = editor.ask(command)
    text, images = changed(answer)
    skipped = answer.get("skipped", 0)

    return f"{text} {skipped} conflicting pixels were left alone." if skipped else text, images


HANDLERS = {"focus_picture": focus_picture, "undo_agent": undo_agent}
