"""Free re-grade of a saved answers file with the current answer keys (no Claude call).

Usage: python -m scripts.regrade_answers logs\\answers_YYYYMMDD_HHMMSS.jsonl
Re-runs the (deterministic) top-3 search to know which chunk each [n] pointed to, then grades again.
"""
import json
import sys
from pathlib import Path

from app.chunking import chunk_document
from app.embeddings import embed
from app.evalutil import expect_matches, has_key
from app.store import VectorStore

if len(sys.argv) < 2:
    sys.exit("Give the path of an answers_*.jsonl file.")
records = [json.loads(line) for line in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines() if line.strip()]
text = Path("data/prayas_school_guide.txt").read_text(encoding="utf-8")
cases = {c["q"]: c for c in json.loads(Path("data/school_questions.json").read_text(encoding="utf-8"))}
embed(["warm up"])
store = VectorStore(embed)
store.add(chunk_document(text))

cite = fact = total = 0
changes = []
for rec in records:
    if rec["kind"] != "answerable" or rec["q"] not in cases:
        continue
    case = cases[rec["q"]]
    sources = [t for _, t in store.search(rec["q"], k=3, mode="dense")]
    new_cite = any(expect_matches(case["expect"], sources[i - 1]) for i in rec["cited"] if 1 <= i <= len(sources))
    new_fact = (not rec["refused"]) and has_key(rec["answer"], case["keys"])
    total += 1
    cite += new_cite
    fact += new_fact
    if (new_cite, new_fact) != (rec["cite_ok"], rec["fact_ok"]):
        changes.append(f"  {rec['q']}: cite {rec['cite_ok']} -> {new_cite}, fact {rec['fact_ok']} -> {new_fact}")
print(f"Re-graded {total} answerable questions with the current answer keys")
print(f"  right source cited: {cite}/{total} ({cite / total:.0%})")
print(f"  key fact present:   {fact}/{total} ({fact / total:.0%})")
print("Changed grades:" if changes else "No grades changed.")
print("\n".join(changes))
