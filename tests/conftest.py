import pytest


@pytest.fixture(autouse=True)
def isolated_log_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("PRAYAS_LOG_DIR", str(tmp_path / "logs"))
