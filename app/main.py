from fastapi import Depends, FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

from app.chunking import chunk_document, has_headings
from app.greeting import canned_reply
from app.greeting import canned_reply
from app.llm import LLMConfigError, answer_question, extract_citations
from app.runlog import log_run
from app.store import VectorStore

app = FastAPI(title="PRAYAS Assistant", version="0.4.0")

_store: VectorStore | None = None


def get_store() -> VectorStore:
    global _store
    if _store is None:
        from app.embeddings import embed

        _store = VectorStore(embed)
    return _store


class IngestRequest(BaseModel):
    text: str = Field(min_length=1)
    max_words: int = Field(default=40, ge=5, le=200)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/ingest")
def ingest(req: IngestRequest, store: VectorStore = Depends(get_store)) -> dict:
    chunks = chunk_document(req.text, max_words=req.max_words)
    store.add(chunks)
    used_titles = has_headings(req.text)
    log_run("ingest", chunks_added=len(chunks), total_chunks=len(store.texts), max_words=req.max_words, used_titles=used_titles)
    return {"chunks_added": len(chunks), "total_chunks": len(store.texts), "used_titles": used_titles}


@app.get("/search")
def search(
    q: str = Query(min_length=1),
    k: int = Query(default=3, ge=1, le=10),
    store: VectorStore = Depends(get_store),
) -> dict:
    results = [{"score": round(score, 3), "text": text} for score, text in store.search(q, k=k)]
    log_run("search", query=q, k=k, top_score=results[0]["score"] if results else None)
    return {"query": q, "results": results}


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    k: int = Field(default=3, ge=1, le=10)
    show_prompt: bool = False


def get_llm():
    return answer_question


@app.post("/ask")
def ask(req: AskRequest, store: VectorStore = Depends(get_store), llm=Depends(get_llm)) -> dict:
    canned = canned_reply(req.question)
    if canned:
        log_run("ask", question=req.question, mode="greeting")
        return {"question": req.question, "answer": canned, "mode": "greeting", "cited": [], "sources": []}
    canned = canned_reply(req.question)
    if canned:
        return {"question": req.question, "answer": canned, "mode": "greeting", "cited": [], "sources": []}
    if not store.texts:
        raise HTTPException(status_code=409, detail="No documents ingested yet. Call POST /ingest first.")
    hits = store.search(req.question, k=req.k)
    sources = [{"id": i + 1, "score": round(score, 3), "text": text} for i, (score, text) in enumerate(hits)]
    try:
        result = llm(req.question, sources)
    except LLMConfigError as err:
        raise HTTPException(status_code=503, detail=str(err))
    cited = extract_citations(result["answer"], len(sources))
    log_run("ask", question=req.question, k=req.k, mode=result["mode"], cited=cited,
            top_score=sources[0]["score"], answer_chars=len(result["answer"]))
    response = {"question": req.question, "answer": result["answer"], "mode": result["mode"],
                "cited": cited, "sources": sources}
    if req.show_prompt or result["mode"] == "dry_run":
        response["prompt"] = result["prompt"]
    return response
