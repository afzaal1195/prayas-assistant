import json
import sys
import time
from pathlib import Path

from app.chunking import chunk_sentences, chunk_words
from app.embeddings import MODEL_NAME, embed
from app.runlog import log_run
from app.store import VectorStore

doc_path = Path(sys.argv[1] if len(sys.argv) > 1 else "data/sample_ops_policy.txt")
qa_path = Path(sys.argv[2] if len(sys.argv) > 2 else "data/eval_questions.json")

text = doc_path.read_text(encoding="utf-8")
cases = json.loads(qa_path.read_text(encoding="utf-8"))

STRATEGIES = {
    "words 30/overlap 8": chunk_words(text, size=30, overlap=8),
    "sentences max 20": chunk_sentences(text, max_words=20),
    "sentences max 40": chunk_sentences(text, max_words=40),
    "one sentence each": chunk_sentences(text, max_words=1),
}

print(f"MODEL: {MODEL_NAME}")
print(f"document: {doc_path.name} | questions: {len(cases)}\n")
print(f"{'strategy':<22}{'chunks':>7}{'hit@1':>8}{'hit@3':>8}{'MRR':>8}")

failures = {}
for name, chunks in STRATEGIES.items():
    started = time.perf_counter()
    store = VectorStore(embed)
    store.add(chunks)
    h1 = h3 = 0
    rr = 0.0
    missed = []
    for case in cases:
        results = store.search(case["q"], k=10)
        rank = next((i + 1 for i, (_, t) in enumerate(results) if case["expect"] in t), None)
        if rank == 1:
            h1 += 1
        if rank and rank <= 3:
            h3 += 1
        if rank:
            rr += 1 / rank
        else:
            missed.append((case["q"], "not in top 10"))
        if rank and rank > 1:
            missed.append((case["q"], f"ranked {rank}: top was '{results[0][1][:60]}...'"))
    n = len(cases)
    seconds = time.perf_counter() - started
    print(f"{name:<22}{len(chunks):>7}{h1 / n:>8.0%}{h3 / n:>8.0%}{rr / n:>8.2f}")
    log_run("evaluate", model=MODEL_NAME, doc=doc_path.name, questions=n, strategy=name,
            chunks=len(chunks), hit1=round(h1 / n, 3), hit3=round(h3 / n, 3), mrr=round(rr / n, 3),
            dims=len(store.vectors[0]), seconds=round(seconds, 2))
    failures[name] = missed

print("\nQuestions not answered at rank 1:")
for name, missed in failures.items():
    print(f"\n[{name}]")
    for q, why in missed or [("none", "")]:
        print(f"  - {q} {('-> ' + why) if why else ''}")
