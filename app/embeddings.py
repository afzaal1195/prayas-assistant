import os
from functools import lru_cache

import numpy as np

MODEL_NAME = os.environ.get("EMBED_MODEL", "BAAI/bge-small-en-v1.5")


@lru_cache(maxsize=1)
def _model():
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(MODEL_NAME)


def embed(texts: list[str]) -> np.ndarray:
    """Turn a list of texts into an array of unit-length vectors (one row per text)."""
    return _model().encode(texts, normalize_embeddings=True)
