import os
from pathlib import Path


# Each port has its own folder, so a server on trial never touches the work of the one in use.
def home(port: int) -> Path:
    return Path(os.environ.get("PIXELIZE_HOME") or Path.home() / ".pixelize") / str(port)


# Written beside the file and then put in its place, so a stop halfway leaves the old one whole.
def write_whole(path: Path, body: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(f"{path.name}.{os.getpid()}.part")
    part.write_bytes(body)
    part.replace(path)
