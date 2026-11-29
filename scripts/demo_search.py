from app.chunking import chunk_words
from app.embeddings import MODEL_NAME, embed
from app.runlog import log_run
from app.store import VectorStore

DOC = (
    "Campus tours run Monday to Friday. Each day allows at most 40 visitors. "
    "Groups above 10 people need approval from the coordinator. "
    "Requests must be submitted 3 days in advance through the public form."
)

QUERIES = [
    "how many visitors are allowed each day",
    "who approves large groups",
    "how many days in advance to request a tour",
]

chunks = chunk_words(DOC, size=12, overlap=4)
print(f"{len(chunks)} chunks")

store = VectorStore(embed)
store.add(chunks)
print(f"vector size: {len(store.vectors[0])}")

for q in QUERIES:
    print(f"\nQUERY: {q}")
    results = store.search(q, k=2)
    for score, text in results:
        print(f"  {score:.3f} | {text}")
    log_run("demo_search", model=MODEL_NAME, query=q, top_score=round(results[0][0], 3), top_text=results[0][1])
