import json
import sys
import time
from pathlib import Path

from app.chunking import chunk_sections
from app.embeddings import MODEL_NAME, embed
from app.evalutil import score
from app.runlog import log_run
from app.store import VectorStore

doc_path = Path(sys.argv[1] if len(sys.argv) > 1 else "data/sample_ops_policy_sections.txt")
qa_path = Path(sys.argv[2] if len(sys.argv) > 2 else "data/eval_questions.json")
text = doc_path.read_text(encoding="utf-8")
cases = json.loads(qa_path.read_text(encoding="utf-8"))

SIZES = {"one sentence": 1, "sentences max 20": 20, "sentences max 40": 40}
MIN_GAIN = 3

started = time.perf_counter()
embed(["warm up"])
print(f"MODEL: {MODEL_NAME} (loaded in {time.perf_counter() - started:.1f}s)")
print(f"document: {doc_path.name} | questions: {len(cases)}\n")
print(f"{'chunks':<20}{'titles':<9}{'n':>4}{'hit@1':>8}{'hit@3':>8}{'MRR':>8}")

results = {}
for label, size in SIZES.items():
    for with_title in (False, True):
        chunks = chunk_sections(text, max_words=size, with_title=with_title)
        t0 = time.perf_counter()
        store = VectorStore(embed)
        store.add(chunks)
        r = score(store, cases)
        secs = time.perf_counter() - t0
        results[(label, with_title)] = r
        tag = "yes" if with_title else "no"
        print(f"{label:<20}{tag:<9}{len(chunks):>4}{r['hit1']:>8.0%}{r['hit3']:>8.0%}{r['mrr']:>8.2f}")
        log_run("evaluate", model=MODEL_NAME, doc=doc_path.name,
                questions=len(cases), strategy=f"{label}, titles {tag}", chunks=len(chunks),
                hit1=round(r["hit1"], 3), hit3=round(r["hit3"], 3), mrr=round(r["mrr"], 3),
                dims=len(store.vectors[0]), seconds=round(secs, 2))

print("\nGain from titles, in questions (with titles minus without):")
tot1 = tot3 = 0
worst = 0
for label in SIZES:
    a, b = results[(label, False)], results[(label, True)]
    g1, g3 = b["h1"] - a["h1"], b["h3"] - a["h3"]
    tot1 += g1
    tot3 += g3
    worst = min(worst, g3)
    print(f"  {label:<20} hit@1 {g1:+d}   hit@3 {g3:+d}")
print(f"  {'total':<20} hit@1 {tot1:+d}   hit@3 {tot3:+d}")

helps = tot3 >= MIN_GAIN and worst >= -1
print(f"\nRule: titles help if hit@3 gains {MIN_GAIN}+ questions in total and no chunk size loses more than 1.")
print("Verdict:", "titles help" if helps else "titles do not clearly help")

print("\nStill not answered at rank 1, with titles:")
for label in SIZES:
    print(f"[{label}]")
    for q, rank, top in results[(label, True)]["missed"] or [("none", "", "")]:
        print(f"  - {q}" + (f" -> ranked {rank}: top was '{top}...'" if q != "none" else ""))
log_run("titles_summary", model=MODEL_NAME, gain_hit1=tot1, gain_hit3=tot3, verdict="help" if helps else "no clear help")
