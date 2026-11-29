import json
import statistics
from pathlib import Path

from app.chunking import chunk_document
from app.embeddings import MODEL_NAME, embed
from app.evalutil import threshold_sweep
from app.runlog import log_run
from app.store import VectorStore

text = Path("data/sample_ops_policy_sections.txt").read_text(encoding="utf-8")
answerable = [c["q"] for c in json.loads(Path("data/eval_questions.json").read_text(encoding="utf-8"))]
unanswerable = json.loads(Path("data/unanswerable_questions.json").read_text(encoding="utf-8"))

MIN_KEPT = 0.95
MIN_BLOCKED = 0.80

embed(["warm up"])
store = VectorStore(embed)
store.add(chunk_document(text))


def top_score(q):
    return store.search(q, k=1)[0][0]


a_scores = [(top_score(q), q) for q in answerable]
u_scores = [(top_score(q), q) for q in unanswerable]

print(f"MODEL: {MODEL_NAME} | chunks: {len(store.texts)}\n")
for label, rows in (("ANSWERABLE (lowest 6 top scores)", sorted(a_scores)[:6]),
                    ("UNANSWERABLE (highest 6 top scores)", sorted(u_scores, reverse=True)[:6])):
    print(label)
    for s, q in rows:
        print(f"  {s:.3f} | {q}")
    print()

a_only = [s for s, _ in a_scores]
u_only = [s for s, _ in u_scores]
print(f"Answerable   top scores: min {min(a_only):.3f}  median {statistics.median(a_only):.3f}  max {max(a_only):.3f}")
print(f"Unanswerable top scores: min {min(u_only):.3f}  median {statistics.median(u_only):.3f}  max {max(u_only):.3f}")

thresholds = [round(0.50 + 0.025 * i, 3) for i in range(0, 15)]
print(f"\n{'cutoff':>7}{'answerable kept':>18}{'unanswerable blocked':>23}")
good = []
for t, kept, blocked in threshold_sweep(a_only, u_only, thresholds):
    ok = kept >= MIN_KEPT and blocked >= MIN_BLOCKED
    if ok:
        good.append(t)
    print(f"{t:>7.3f}{kept:>18.0%}{blocked:>23.0%}{'   <- meets the rule' if ok else ''}")

print(f"\nRule: keep at least {MIN_KEPT:.0%} of answerable questions and block at least {MIN_BLOCKED:.0%} of unanswerable ones.")
if good:
    print(f"Verdict: a cutoff between {min(good)} and {max(good)} meets the rule.")
else:
    print("Verdict: no cutoff meets the rule. Do not add a score cutoff; rely on the prompt.")
log_run("refusal_eval", model=MODEL_NAME, answerable_min=round(min(a_only), 3), unanswerable_max=round(max(u_only), 3),
        cutoffs_meeting_rule=good)
