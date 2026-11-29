import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.main import app, get_store
from app.store import VectorStore

WORDS = ["visitors", "approval", "advance", "groups"]
DOC = (
    "Each day allows at most 40 visitors. "
    "Groups above 10 people need approval from the coordinator. "
    "Requests must be submitted 3 days in advance."
)


def fake_embed(texts):
    return np.array([[float(w in t.lower()) for w in WORDS] for t in texts])


@pytest.fixture
def client():
    store = VectorStore(fake_embed)
    app.dependency_overrides[get_store] = lambda: store
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_ingest_then_search(client):
    r = client.post("/ingest", json={"text": DOC, "max_words": 8})
    assert r.status_code == 200
    assert r.json()["chunks_added"] >= 3

    r = client.get("/search", params={"q": "how many visitors", "k": 1})
    assert r.status_code == 200
    assert "visitors" in r.json()["results"][0]["text"]


def test_ingest_rejects_empty_text(client):
    assert client.post("/ingest", json={"text": ""}).status_code == 422


def test_search_validates_k(client):
    assert client.get("/search", params={"q": "x", "k": 0}).status_code == 422


def test_api_calls_are_logged(client, tmp_path):
    client.post("/ingest", json={"text": DOC, "max_words": 8})
    client.get("/search", params={"q": "visitors"})
    lines = (tmp_path / "logs" / "runs.jsonl").read_text(encoding="utf-8").splitlines()
    kinds = [__import__("json").loads(line)["kind"] for line in lines]
    assert kinds == ["ingest", "search"]


SECTIONED_DOC = """# Visitors
Visitors from outside the institute need a written invitation from a faculty member.

# Purchasing
Purchase requests above 50,000 rupees need quotations from three vendors.
"""


def test_ingest_uses_titles_for_sectioned_text(client):
    r = client.post("/ingest", json={"text": SECTIONED_DOC, "max_words": 20})
    assert r.json()["used_titles"] is True
    hit = client.get("/search", params={"q": "visitors invitation", "k": 1}).json()["results"][0]["text"]
    assert hit.startswith("Visitors: ")


def test_ingest_without_headings_has_no_titles(client):
    r = client.post("/ingest", json={"text": DOC})
    assert r.json()["used_titles"] is False
    hit = client.get("/search", params={"q": "visitors", "k": 1}).json()["results"][0]["text"]
    assert ": " not in hit.split(" ")[0]
