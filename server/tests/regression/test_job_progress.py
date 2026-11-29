from pixel_server.job_view import progress_of

# Training logs "step N/M", not a tqdm bar, so its job showed only a spinner and no share done.
TRAINING_LOG = (
    "4,812 with the export's caption, 0 with an AI label (data/labels)\n"
    "step 1/400: loss 0.2311, 0.3% of the data (31.2s per step, ~207 min left)\n"
    "step 2/400: loss 0.2207, val 0.2150, saved, 0.5% of the data (30.9s per step, ~205 min left)\n"
)


def test_a_training_job_shows_its_share_of_steps_done():
    assert progress_of(TRAINING_LOG) == 0.005


def test_the_share_of_the_data_seen_is_not_read_as_progress():
    assert progress_of("loaded, 45.0% of the data seen so far") is None


# A generate job on a Mac: the sampling bars fill at once, long before the GPU is done, and loading
# draws bars of its own. The job showed 100% for most of its time.
GENERATE_LOG = (
    "== front view: flux2-klein-base-4b, 1024px, 2 seeds\n"
    "Loading weights: 100%|██████████| 398/398 [00:00<00:00, 6061.64it/s]\n"
    "Loading pipeline components...: 100%|██████████| 5/5 [00:00<00:00, 77.59it/s]\n"
    "front view 1 of 2 (seed 0)...\n"
    "[1/8] next picture\n"
    "100%|██████████| 28/28 [00:00<00:00, 60.75it/s]\n"
)


def test_a_sampling_bar_that_filled_early_is_not_read_as_done():
    assert progress_of(GENERATE_LOG) == 0


def test_loading_bars_are_not_read_as_progress():
    assert progress_of(GENERATE_LOG.split("front view 1")[0]) is None
