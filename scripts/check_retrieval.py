"""Free check (no Claude call): where does the chunk with the expected text rank? Compares 4 setups."""
import json
from pathlib import Path

from app.chunking import chunk_document
from app.embeddings import MODEL_NAME, embed
from app.evalutil import expect_matches
from app.store import VectorStore

text = Path("data/prayas_school_guide.txt").read_text(encoding="utf-8")
cases = json.loads(Path("data/school_questions.json").read_text(encoding="utf-8"))
embed(["warm up"])
store = VectorStore(embed)
store.add(chunk_document(text))

SETUPS = [("dense k=3", "dense", 3), ("dense k=5", "dense", 5), ("hybrid k=3", "hybrid", 3), ("hybrid k=5", "hybrid", 5)]
print(f"MODEL: {MODEL_NAME}\n")
hits = {name: {"all": 0, "old": 0, "b2": 0} for name, _, _ in SETUPS}
n = {"all": 0, "old": 0, "b2": 0}
for case in cases:
    group = "b2" if case.get("batch") == 2 else "old"
    n["all"] += 1
    n[group] += 1
    ranks = {}
    for name, mode, k in SETUPS:
        top = store.search(case["q"], k=k, mode=mode)
        rank = next((i + 1 for i, (_, t) in enumerate(top) if expect_matches(case["expect"], t)), None)
        ranks[name] = rank
        if rank:
            hits[name]["all"] += 1
            hits[name][group] += 1
    row = "  ".join(f"{name.split()[0][0]}{name[-1]}:{ranks[name] or '-'}" for name, _, _ in SETUPS)
    flag = "" if all(ranks.values()) else "   <-- miss somewhere"
    print(f"{row}  {case['q']}{flag}")
print("\n(d3 = dense k=3, d5 = dense k=5, h3 = hybrid k=3, h5 = hybrid k=5; a number is the rank, - is a miss)\n")
print(f"{'setup':<12} {'all':>9} {'first 32':>10} {'batch 2':>9}")
for name, _, _ in SETUPS:
    h = hits[name]
    print(f"{name:<12} {h['all']:>4}/{n['all']:<4} {h['old']:>5}/{n['old']:<4} {h['b2']:>4}/{n['b2']:<4}")
