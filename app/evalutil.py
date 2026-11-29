def score(store, cases, k: int = 10) -> dict:
    """Run every question against the store; return hit@1, hit@3, MRR and the questions not answered at rank 1."""
    h1 = h3 = 0
    rr = 0.0
    missed = []
    for case in cases:
        results = store.search(case["q"], k=k)
        rank = next((i + 1 for i, (_, t) in enumerate(results) if case["expect"] in t), None)
        if rank == 1:
            h1 += 1
        if rank and rank <= 3:
            h3 += 1
        if rank:
            rr += 1 / rank
        if rank != 1:
            top = results[0][1][:60] if results else ""
            missed.append((case["q"], rank, top))
    n = len(cases)
    return {"n": n, "h1": h1, "h3": h3, "hit1": h1 / n, "hit3": h3 / n, "mrr": rr / n, "missed": missed}


def threshold_sweep(answerable: list[float], unanswerable: list[float], thresholds: list[float]) -> list[tuple[float, float, float]]:
    """For each cutoff return (cutoff, share of answerable scores kept, share of unanswerable scores blocked).
    A question is kept when its top score is at or above the cutoff."""
    rows = []
    for t in thresholds:
        kept = sum(1 for s in answerable if s >= t) / len(answerable)
        blocked = sum(1 for s in unanswerable if s < t) / len(unanswerable)
        rows.append((t, kept, blocked))
    return rows


def is_refusal(answer: str) -> bool:
    """True when the answer is the 'I can't find this in the documents' refusal (apostrophe style ignored)."""
    text = answer.lower().replace("’", "'")
    return "find this in the documents" in text or "don't have an answer to that" in text


def has_key(answer: str, keys: list[str]) -> bool:
    """True when any of the key phrases appears in the answer (case-insensitive)."""
    text = answer.lower()
    return any(k.lower() in text for k in keys)


def expect_matches(expect, text: str) -> bool:
    """expect is one phrase or a list of acceptable phrases; true when any appears in the text."""
    phrases = [expect] if isinstance(expect, str) else list(expect)
    return any(p in text for p in phrases)
