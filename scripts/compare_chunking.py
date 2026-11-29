from app.chunking import chunk_sentences, chunk_words
from app.embeddings import embed
from app.store import VectorStore

DOC = (
    "Campus tours run Monday to Friday. Each day allows at most 40 visitors. "
    "Groups above 10 people need approval from the coordinator. "
    "Requests must be submitted 3 days in advance through the public form."
)

CASES = [
    ("how many visitors are allowed each day", "40 visitors"),
    ("who approves large groups", "need approval"),
    ("how many days in advance to request a tour", "3 days in advance"),
]

from app.embeddings import MODEL_NAME
from app.runlog import log_run

print("MODEL:", MODEL_NAME)

STRATEGIES = {
    "word chunks (12 words)": chunk_words(DOC, size=12, overlap=4),
    "sentence chunks (max 20 words)": chunk_sentences(DOC, max_words=20),
    "one sentence per chunk": chunk_sentences(DOC, max_words=12),
}

for name, chunks in STRATEGIES.items():
    store = VectorStore(embed)
    store.add(chunks)
    print(f"\n===== {name}: {len(chunks)} chunks =====")
    hits = 0
    for query, expected in CASES:
        score, text = store.search(query, k=1)[0]
        ok = expected in text
        hits += ok
        print(f"[{'PASS' if ok else 'FAIL'}] {score:.3f} | {query}\n         -> {text}")
    print(f"hit@1: {hits}/{len(CASES)}")
    log_run("compare_chunking", model=MODEL_NAME, strategy=name, chunks=len(chunks), hit1=hits, questions=len(CASES))
