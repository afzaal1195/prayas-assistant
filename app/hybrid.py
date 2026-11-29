"""Keyword search (BM25) and a way to blend it with the embedding ranking."""
import math
import re

STOP = {
    "a", "an", "the", "is", "are", "was", "be", "do", "does", "did", "can", "could", "will", "would", "should",
    "we", "our", "you", "your", "i", "my", "to", "of", "in", "on", "for", "at", "and", "or", "if", "it", "this",
    "that", "how", "what", "who", "when", "where", "which", "with", "any", "have", "has", "from", "by", "as",
}


def tokens(text: str) -> list[str]:
    """Lowercase words without stop words; a trailing plural 's' is removed so 'colleges' matches 'college'."""
    out = []
    for word in re.findall(r"[a-z0-9]+", text.lower()):
        if word in STOP:
            continue
        if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
            word = word[:-1]
        out.append(word)
    return out


def bm25_scores(query: str, docs: list[str], k1: float = 1.5, b: float = 0.75) -> list[float]:
    """BM25 score of every document for the query (0.0 when no query word appears)."""
    doc_tokens = [tokens(d) for d in docs]
    n = len(docs)
    if n == 0:
        return []
    avg_len = (sum(len(t) for t in doc_tokens) / n) or 1.0
    q_terms = set(tokens(query))
    scores = []
    for toks in doc_tokens:
        score = 0.0
        for term in q_terms:
            tf = toks.count(term)
            if tf == 0:
                continue
            df = sum(1 for other in doc_tokens if term in other)
            idf = math.log(1 + (n - df + 0.5) / (df + 0.5))
            score += idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * len(toks) / avg_len))
        scores.append(score)
    return scores


def fuse(rankings: list[list[int]], rrf_k: int = 60) -> list[int]:
    """Reciprocal rank fusion: blend several best-first lists of document indexes into one."""
    blended: dict[int, float] = {}
    for ranking in rankings:
        for rank, idx in enumerate(ranking):
            blended[idx] = blended.get(idx, 0.0) + 1.0 / (rrf_k + rank + 1)
    return sorted(blended, key=lambda i: blended[i], reverse=True)
