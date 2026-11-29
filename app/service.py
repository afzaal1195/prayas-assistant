"""The assistant as a backend service, for the school form to call through the Spring Boot backend.

Run:  uvicorn app.service:app --host 127.0.0.1 --port 8001
Differences from the demo page (app/demo.py):
  - only /ask and /health are exposed (no /ingest or /search, so nobody can change the documents);
  - the guide is loaded once at startup, so the first question is not slow;
  - if ASSISTANT_SERVICE_TOKEN is set, /ask needs a matching X-Assistant-Token header, so only the
    Spring Boot backend (which knows the token) can use it and spend Claude credits.
"""
import hmac
import os
from contextlib import asynccontextmanager
from pathlib import Path

os.environ.setdefault("LLM_PROVIDER", "anthropic")

from fastapi import FastAPI  # noqa: E402
from fastapi.responses import JSONResponse  # noqa: E402

from app import main  # noqa: E402
from app.chunking import chunk_document  # noqa: E402

GUIDE = Path(os.environ.get("GUIDE_FILE", "data/prayas_school_guide.txt"))
TOKEN_HEADER = "X-Assistant-Token"


def load_guide() -> int:
    """Put the guide in the store once (does nothing if documents are already loaded)."""
    store = main.get_store()
    if not store.texts:
        store.add(chunk_document(GUIDE.read_text(encoding="utf-8")))
    return len(store.texts)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    load_guide()
    yield


app = FastAPI(title="PRAYAS Assistant service", lifespan=lifespan)


@app.middleware("http")
async def require_service_token(request, call_next):
    expected = os.environ.get("ASSISTANT_SERVICE_TOKEN", "")
    if expected and request.url.path == "/ask":
        given = request.headers.get(TOKEN_HEADER, "")
        if not hmac.compare_digest(given.encode(), expected.encode()):
            return JSONResponse({"detail": "Not allowed."}, status_code=401)
    return await call_next(request)


app.add_api_route("/ask", main.ask, methods=["POST"])
app.add_api_route("/health", main.health, methods=["GET"])
