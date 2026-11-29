import numpy as np

from app.store import VectorStore

WORDS = ["visitors", "approval", "advance", "groups"]


def fake_embed(texts):
    return np.array([[float(w in t.lower()) for w in WORDS] for t in texts])


def test_search_returns_most_similar_first():
    store = VectorStore(fake_embed)
    store.add(["max 40 visitors per day", "groups need approval", "book in advance"])
    top = store.search("how many visitors", k=2)
    assert top[0][1] == "max 40 visitors per day"
    assert top[0][0] > top[1][0]


def test_empty_store_returns_nothing():
    assert VectorStore(fake_embed).search("anything") == []
