import json
import os
from datetime import datetime
from pathlib import Path


def log_run(kind: str, **fields) -> None:
    """Append one JSON line to logs/runs.jsonl (folder can be changed with PRAYAS_LOG_DIR)."""
    log_dir = Path(os.environ.get("PRAYAS_LOG_DIR", "logs"))
    log_dir.mkdir(parents=True, exist_ok=True)
    record = {"time": datetime.now().isoformat(timespec="seconds"), "kind": kind, **fields}
    with open(log_dir / "runs.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
