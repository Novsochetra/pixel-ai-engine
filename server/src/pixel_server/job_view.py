import re

from pixel_data.dashboard.jobs import LOG_TAIL

__all__ = ["LOG_TAIL", "job_view", "last_line", "progress_of"]

# pixel-train starts each piece of work with "[n/total]". A sampling bar can't say how far a job
# has got: on a Mac it fills long before the GPU is done, and loading draws bars of its own.
WORK = re.compile(r"^\[(\d+)/(\d+)\]")
# Training writes a line a step: "step 125/500: loss ...".
TRAINING_STEP = re.compile(r"^step (\d+)/(\d+):")


def last_line(log: str) -> str:
    lines = [line.strip() for line in log.splitlines() if line.strip()]

    return lines[-1] if lines else ""


def share(done: int, total: int) -> float | None:
    return min(done / total, 1.0) if total else None


def line_progress(line: str) -> float | None:
    work = WORK.match(line)
    if work:
        return share(int(work[1]) - 1, int(work[2]))

    step = TRAINING_STEP.match(line)

    return share(int(step[1]), int(step[2])) if step else None


# The last line that says how far the job has got, however many lines came after it.
def progress_of(log: str) -> float | None:
    for line in reversed(log.splitlines()):
        progress = line_progress(line.strip())
        if progress is not None:
            return progress

    return None


def job_view(job: dict | None, log: str) -> dict:
    if job is None:
        return {"job": None, "progress": None, "step": "", "log": ""}

    running = job["status"] == "running"
    tail = log[-LOG_TAIL:]

    return {
        "job": {
            "id": job["id"],
            "kind": job["kind"],
            "title": job["title"],
            "status": job["status"],
            "stopping": bool(job.get("stopping")),
            "startedAt": job["started_at"],
            "endedAt": job["ended_at"],
        },
        "progress": progress_of(log) if running else None,
        "step": last_line(tail) if running else "",
        "log": tail,
    }
