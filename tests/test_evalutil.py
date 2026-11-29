from app.evalutil import threshold_sweep


def test_threshold_sweep_counts_kept_and_blocked():
    rows = threshold_sweep([0.9, 0.8, 0.6, 0.5], [0.7, 0.4], [0.55, 0.75])
    assert rows[0] == (0.55, 0.75, 0.5)
    assert rows[1] == (0.75, 0.5, 1.0)


def test_expect_matches_accepts_one_phrase_or_a_list():
    from app.evalutil import expect_matches
    assert expect_matches("tracking link", "Use your tracking link now")
    assert expect_matches(["nope", "status"], "shows the status")
    assert not expect_matches(["nope", "zip"], "shows the status")
