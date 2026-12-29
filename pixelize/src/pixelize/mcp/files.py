from pathlib import Path

from pixelize.mcp.editor import Problem


# Files are never written over others by mistake.
def write_files(folder: Path, bodies: dict[str, bytes], may_replace: bool) -> None:
    there = [name for name in bodies if (folder / name).exists()]
    if there and not may_replace:
        raise Problem(f"{folder} already has {', '.join(there)}. Choose another folder, or set overwrite if the user "
                      "agreed.")

    for name, body in bodies.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
