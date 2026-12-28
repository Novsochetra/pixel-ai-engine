from threading import Barrier, BrokenBarrierError, Lock
from time import sleep

import pytest

from pixelize.app.api import Refused

jobs_module = pytest.importorskip("pixelize.reviewer.jobs")


def finished(jobs, page: str, count: int) -> dict:
    done = {}
    while len(done) < count:
        taken = jobs.take(page, 5)["done"]
        assert taken, "a job never ended"
        done.update({job["job"]: job for job in taken})

    return done


# Each work waits for all the others, so one after the other they would never end.
def test_works_of_a_page_run_at_the_same_time():
    jobs, together = jobs_module.Jobs(), Barrier(jobs_module.MOST_AT_ONCE)
    for number in range(jobs_module.MOST_AT_ONCE):
        jobs.start("page", str(number), lambda number=number: {"number": number, "place": together.wait(5)})

    try:
        done = finished(jobs, "page", jobs_module.MOST_AT_ONCE)
    except BrokenBarrierError:
        pytest.fail("the works ran one after the other")

    assert [done[str(number)]["answer"]["number"] for number in range(8)] == list(range(8))


def test_no_more_than_the_limit_run_at_once():
    jobs, lock = jobs_module.Jobs(3), Lock()
    running = {"now": 0, "most": 0}

    def work() -> dict:
        with lock:
            running["now"] += 1
            running["most"] = max(running["most"], running["now"])

        sleep(0.02)
        with lock:
            running["now"] -= 1

        return {}

    for number in range(12):
        jobs.start("page", str(number), work)

    assert len(finished(jobs, "page", 12)) == 12 and running["most"] == 3


def test_a_page_gets_only_its_own_answers():
    jobs = jobs_module.Jobs()
    jobs.start("other", "1", dict)

    assert finished(jobs, "other", 1) == {"1": {"job": "1", "answer": {}}}
    assert jobs.take("page", 0) == {"done": []}


def refuse() -> dict:
    raise Refused("The credit is used up.")


@pytest.mark.parametrize(("work", "told"), [(refuse, "used up"), (lambda: 1 / 0, "went wrong")])
def test_a_work_that_fails_still_answers(work, told):
    jobs = jobs_module.Jobs()
    jobs.start("page", "1", work)

    assert told in finished(jobs, "page", 1)["1"]["error"]
