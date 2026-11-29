import numpy as np
from fastapi.testclient import TestClient

import app.main as main
import app.service as service
from app.store import VectorStore


def fake_embed(texts):
    return np.array([[len(t) % 7 + 1.0, len(t.split()) + 1.0, 1.0] for t in texts])


def fake_llm(question, sources):
    return {"answer": f"Answer [{sources[0]['id']}].", "mode": "fake", "prompt": "P"}


def make_client(monkeypatch, token=None):
    if token is None:
        monkeypatch.delenv("ASSISTANT_SERVICE_TOKEN", raising=False)
    else:
        monkeypatch.setenv("ASSISTANT_SERVICE_TOKEN", token)
    store = VectorStore(fake_embed)
    store.add(["Cost: the tour is free."])
    service.app.dependency_overrides[main.get_store] = lambda: store
    service.app.dependency_overrides[main.get_llm] = lambda: fake_llm
    return TestClient(service.app)


def teardown_function():
    service.app.dependency_overrides.clear()


def test_only_ask_and_health_are_exposed(monkeypatch):
    client = make_client(monkeypatch)
    paths = {route.path for route in service.app.routes}
    assert {"/ask", "/health"} <= paths
    assert "/ingest" not in paths and "/search" not in paths
    assert client.get("/health").json() == {"status": "ok"}


def test_ask_works_without_a_token_when_none_is_configured(monkeypatch):
    client = make_client(monkeypatch)
    r = client.post("/ask", json={"question": "Is it free?"})
    assert r.status_code == 200 and r.json()["answer"] == "Answer [1]."


def test_ask_needs_the_right_token_when_configured(monkeypatch):
    client = make_client(monkeypatch, token="s3cret")
    assert client.post("/ask", json={"question": "Is it free?"}).status_code == 401
    wrong = client.post("/ask", json={"question": "Is it free?"}, headers={"X-Assistant-Token": "nope"})
    assert wrong.status_code == 401
    ok = client.post("/ask", json={"question": "Is it free?"}, headers={"X-Assistant-Token": "s3cret"})
    assert ok.status_code == 200


def test_health_needs_no_token(monkeypatch):
    client = make_client(monkeypatch, token="s3cret")
    assert client.get("/health").status_code == 200


def test_overlong_question_is_rejected(monkeypatch):
    client = make_client(monkeypatch)
    assert client.post("/ask", json={"question": "x" * 1001}).status_code == 422


def test_load_guide_loads_once(monkeypatch):
    main._store = VectorStore(fake_embed)
    first = service.load_guide()
    assert first > 10
    assert service.load_guide() == first
    main._store = None
