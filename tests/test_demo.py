import numpy as np
from fastapi.testclient import TestClient

import app.demo as demo
import app.main as main
from app.store import VectorStore


def fake_embed(texts):
    return np.array([[len(t) % 7 + 1.0, len(t.split()) + 1.0, 1.0] for t in texts])


def test_home_page_and_guide_loaded_once(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "dry_run")
    main._store = VectorStore(fake_embed)
    demo._loaded = False
    client = TestClient(demo.app)
    assert "PRAYAS Campus Tour Assistant" in client.get("/").text
    first = client.post("/ask", json={"question": "Is the tour free?"})
    assert first.status_code == 200
    n = len(main._store.texts)
    assert n > 10
    client.post("/ask", json={"question": "Who can visit?"})
    assert len(main._store.texts) == n
    main._store = None
