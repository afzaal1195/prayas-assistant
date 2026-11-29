import numpy as np

from app.hybrid import bm25_scores, fuse, tokens
from app.store import VectorStore


def test_tokens_drop_stop_words_and_plural_s():
    assert tokens("Can the colleges visit?") == ["college", "visit"]


def test_bm25_prefers_the_document_with_the_query_word():
    docs = ["The tour is free of cost.", "Bring a water bottle and an ID card."]
    scores = bm25_scores("is there any water bottle rule", docs)
    assert scores[1] > scores[0] == 0.0


def test_fuse_puts_agreement_first():
    assert fuse([[2, 0, 1], [2, 1, 0]])[0] == 2


def test_store_hybrid_mode_returns_k_results_and_dense_default(monkeypatch):
    def embed(texts):
        return np.array([[1.0, 0.0] if "tour" in t.lower() else [0.0, 1.0] for t in texts])

    store = VectorStore(embed)
    store.add(["tour is free", "bring water bottle", "contact the head"])
    assert len(store.search("water bottle", k=2, mode="hybrid")) == 2
    assert store.search("water bottle", k=1, mode="hybrid")[0][1] == "bring water bottle"
    monkeypatch.setenv("RETRIEVAL_MODE", "hybrid")
    assert len(store.search("water", k=3)) == 3
