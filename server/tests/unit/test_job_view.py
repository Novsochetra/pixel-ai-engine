from pixel_server.job_view import LOG_TAIL, job_view, last_line, progress_of

RUNNING = {
    "id": "20261124-153908",
    "kind": "animate",
    "title": "Animate a dragon",
    "status": "running",
    "started_at": "2026-11-24T08:39:08+00:00",
    "ended_at": None,
}


def test_last_line_skips_blank_lines():
    assert last_line("turning 1 of 3\n  done in 26s\n\n") == "done in 26s"


def test_last_line_of_empty_log():
    assert last_line("") == ""


def test_progress_counts_the_pieces_of_work_done_before_the_one_running():
    assert progress_of("[1/4] next picture\n[3/4] next picture") == 0.5


def test_progress_keeps_the_last_piece_of_work_through_later_lines():
    log = "[2/4] next picture\n  done in 26s\nLoading weights: 100%|██████████| 5/5\nwarnings.warn("

    assert progress_of(log) == 0.25


def test_progress_is_unknown_before_any_work_starts():
    assert progress_of("Loading: 100%|██████████| 5/5\nturning 2 of 3: s0 back...") is None


def test_view_without_a_job():
    assert job_view(None, "") == {"job": None, "progress": None, "step": "", "log": ""}


def test_view_of_a_running_job():
    view = job_view(RUNNING, "[2/4] next picture\nturning 1 of 3: s0 left...")

    assert view["job"]["startedAt"] == RUNNING["started_at"]
    assert view["progress"] == 0.25
    assert view["step"] == "turning 1 of 3: s0 left..."


def test_view_of_a_finished_job_has_no_progress():
    view = job_view({**RUNNING, "status": "done"}, "[2/4] next picture")

    assert view["progress"] is None
    assert view["step"] == ""


def test_progress_reads_the_training_step():
    log = "Loading: 100%|██████████| 5/5\nstep 125/500: loss 0.1234, 12.5% of the data (3.1s per step, ~19 min left)"

    assert progress_of(log) == 0.25


def test_progress_of_a_resumed_run_counts_all_its_steps():
    assert progress_of("Picked up from step-00400\nstep 450/500: loss 0.1, 90.0% of the data") == 0.9


def test_view_reads_progress_from_the_whole_log_and_shows_only_its_tail():
    log = "[3/4] next picture\n" + "warnings.warn(\n" * 1000

    view = job_view(RUNNING, log)

    assert view["progress"] == 0.5
    assert len(view["log"]) == LOG_TAIL
