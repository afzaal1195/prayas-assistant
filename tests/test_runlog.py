import json

from app.runlog import log_run


def test_log_run_appends_json_lines(tmp_path):
    log_run("evaluate", model="m", hit1=0.5)
    log_run("search", query="q")
    lines = (tmp_path / "logs" / "runs.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    first = json.loads(lines[0])
    assert first["kind"] == "evaluate" and first["model"] == "m" and "time" in first
