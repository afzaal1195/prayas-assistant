import os
from typing import Callable

import numpy as np


class VectorStore:
    """Tiny in-memory vector database: add texts, search by cosine similarity."""

    def __init__(self, embed_fn: Callable[[list[str]], np.ndarray]):
        self.embed_fn = embed_fn
        self.texts: list[str] = []
        self.vectors: list[np.ndarray] = []

    def add(self, texts: list[str]) -> None:
        if not texts:
            return
        for text, vec in zip(texts, self.embed_fn(texts)):
            self.texts.append(text)
            self.vectors.append(np.asarray(vec, dtype=float))

    def search(self, query: str, k: int = 3, mode: str | None = None) -> list[tuple[float, str]]:
        """mode 'dense' (default) or 'hybrid' (embeddings + BM25 keywords); env RETRIEVAL_MODE sets the default."""
        if not self.vectors:
            return []
        matrix = np.vstack(self.vectors)
        q = np.asarray(self.embed_fn([query])[0], dtype=float)
        norms = np.linalg.norm(matrix, axis=1) * np.linalg.norm(q)
        scores = (matrix @ q) / np.where(norms == 0, 1, norms)
        dense_order = [int(i) for i in np.argsort(scores)[::-1]]
        if (mode or os.environ.get("RETRIEVAL_MODE", "dense")) == "hybrid":
            from app.hybrid import bm25_scores, fuse

            kw = bm25_scores(query, self.texts)
            kw_order = [i for i in sorted(range(len(kw)), key=lambda i: kw[i], reverse=True) if kw[i] > 0]
            best = fuse([dense_order, kw_order])[:k]
        else:
            best = dense_order[:k]
        return [(float(scores[i]), self.texts[i]) for i in best]
