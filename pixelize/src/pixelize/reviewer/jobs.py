import traceback
from collections.abc import Callable
from threading import BoundedSemaphore, Condition, Thread

from pixelize.app.api import Refused

WAIT = 25.0
# Of all pictures and windows together: the rest waits its turn, so the credit and the API's own limits hold.
MOST_AT_ONCE = 8
BROKEN = "Something went wrong in Pixelize. Its terminal says what."


# A browser opens at most six requests to one server, and Claude can take minutes. So a page starts
# each work with a short request, and one long request brings the answers of all of them, and what
# each tells while it works.
class Jobs:
    def __init__(self, most: int = MOST_AT_ONCE) -> None:
        self.hands = BoundedSemaphore(most)
        self.changed = Condition()
        self.done: dict[str, list[dict]] = {}

    def start(self, page: str, job: str, work: Callable[[], dict]) -> dict:
        Thread(target=self.run, args=(page, job, work), daemon=True).start()

        return {}

    def run(self, page: str, job: str, work: Callable[[], dict]) -> None:
        ended = {"job": job, "error": BROKEN}
        try:
            with self.hands:
                ended = {"job": job, "answer": work()}
        except Refused as error:
            ended = {"job": job, "error": str(error)}
        except Exception:
            traceback.print_exc()

        self.put(page, ended)

    def teller(self, page: str, job: str) -> Callable[[dict], None]:
        return lambda part: self.put(page, {"job": job, "part": part})

    def put(self, page: str, news: dict) -> None:
        with self.changed:
            self.done.setdefault(page, []).append(news)
            self.changed.notify_all()

    def take(self, page: str, wait: float = WAIT) -> dict:
        with self.changed:
            self.changed.wait_for(lambda: self.done.get(page), wait)

            return {"done": self.done.pop(page, [])}
