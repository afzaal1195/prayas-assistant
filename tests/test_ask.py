import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.llm import LLMConfigError
from app.main import app, get_llm, get_store
from app.store import VectorStore

WORDS = ["purchase", "approve", "travel", "refund"]


def fake_embed(texts):
    return np.array([[float(w in t.lower()) for w in WORDS] for t in texts])


def fake_llm(question, sources):
    return {"answer": f"Answer using [{sources[0]['id']}].", "mode": "fake", "prompt": "P"}


@pytest.fixture
def client():
    store = VectorStore(fake_embed)
    store.add(["Purchasing: approve small purchase with the coordinator", "Travel: refund in 15 days"])
    app.dependency_overrides[get_store] = lambda: store
    app.dependency_overrides[get_llm] = lambda: fake_llm
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_ask_returns_answer_sources_and_citations(client):
    r = client.post("/ask", json={"question": "who can approve a purchase", "k": 2})
    body = r.json()
    assert r.status_code == 200
    assert body["answer"] == "Answer using [1]."
    assert body["cited"] == [1]
    assert body["sources"][0]["text"].startswith("Purchasing")
    assert len(body["sources"]) == 2
    assert "prompt" not in body


def test_show_prompt_flag_adds_prompt(client):
    body = client.post("/ask", json={"question": "purchase", "show_prompt": True}).json()
    assert body["prompt"] == "P"


def test_ask_with_empty_store_is_a_clear_conflict():
    app.dependency_overrides[get_store] = lambda: VectorStore(fake_embed)
    try:
        r = TestClient(app).post("/ask", json={"question": "anything"})
        assert r.status_code == 409
        assert "ingest" in r.json()["detail"]
    finally:
        app.dependency_overrides.clear()


def test_missing_api_key_becomes_503():
    def broken_llm(question, sources):
        raise LLMConfigError("ANTHROPIC_API_KEY is not set.")

    store = VectorStore(fake_embed)
    store.add(["purchase"])
    app.dependency_overrides[get_store] = lambda: store
    app.dependency_overrides[get_llm] = lambda: broken_llm
    try:
        r = TestClient(app).post("/ask", json={"question": "purchase"})
        assert r.status_code == 503
        assert "ANTHROPIC_API_KEY" in r.json()["detail"]
    finally:
        app.dependency_overrides.clear()


def test_ask_rejects_empty_question(client):
    assert client.post("/ask", json={"question": ""}).status_code == 422
