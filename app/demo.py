"""Local demo chat page for trying the PRAYAS school assistant by hand.

Run:  uvicorn app.demo:app --port 8000      then open http://127.0.0.1:8000
Loads data/prayas_school_guide.txt on the first question (once), then uses the normal /ask endpoint.
"""
import json
import os
from pathlib import Path

os.environ.setdefault("LLM_PROVIDER", "anthropic")

from fastapi import FastAPI  # noqa: E402
from fastapi.responses import HTMLResponse  # noqa: E402

from app.chunking import chunk_document  # noqa: E402
from app import main  # noqa: E402
from app.greeting import WELCOME  # noqa: E402
from app.main import get_store  # noqa: E402

# A separate app that reuses the real routes, so the demo never changes the main app or its tests.
app = FastAPI(title="PRAYAS Assistant demo")
app.include_router(main.app.router)

GUIDE = Path(os.environ.get("GUIDE_FILE", "data/prayas_school_guide.txt"))
_loaded = False


def ensure_guide_loaded() -> int:
    """Ingest the guide once; later calls do nothing, so chunks are never duplicated."""
    global _loaded
    store = get_store()
    if not _loaded and not store.texts:
        store.add(chunk_document(GUIDE.read_text(encoding="utf-8")))
    _loaded = True
    return len(store.texts)


@app.middleware("http")
async def load_guide_before_ask(request, call_next):
    if request.url.path == "/ask":
        ensure_guide_loaded()
    return await call_next(request)


PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>PRAYAS Assistant (demo)</title>
<style>
  body { font-family: system-ui, sans-serif; background: #f3f4f6; margin: 0; }
  main { max-width: 680px; margin: 0 auto; padding: 16px; }
  h1 { font-size: 1.2rem; }
  #log { background: #fff; border-radius: 8px; padding: 12px; min-height: 320px; max-height: 60vh; overflow-y: auto; }
  .msg { margin: 8px 0; padding: 8px 12px; border-radius: 8px; white-space: pre-wrap; }
  .you { background: #dbeafe; margin-left: 15%; }
  .bot { background: #f3f4f6; margin-right: 15%; }
  .err { background: #fee2e2; }
  details { margin-top: 6px; font-size: 0.8rem; color: #374151; }
  form { display: flex; gap: 8px; margin-top: 12px; }
  input { flex: 1; padding: 10px; font-size: 1rem; }
  button { padding: 10px 16px; font-size: 1rem; }
</style>
</head>
<body>
<main>
  <h1>PRAYAS Campus Tour Assistant (demo)</h1>
  <div id="log"></div>
  <form id="form">
    <input id="q" placeholder="Ask a question about the campus tour" autocomplete="off" required>
    <button id="send">Ask</button>
  </form>
</main>
<script>
const log = document.getElementById("log");
const WELCOME = __WELCOME__;
function add(cls, text) {
  const div = document.createElement("div");
  div.className = "msg " + cls;
  div.textContent = text;
  log.appendChild(div);
  log.scrollTop = log.scrollHeight;
  return div;
}
add("bot", WELCOME);
document.getElementById("form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const input = document.getElementById("q");
  const btn = document.getElementById("send");
  const question = input.value.trim();
  if (!question) return;
  add("you", question);
  input.value = "";
  btn.disabled = true;
  const waiting = add("bot", "Thinking...");
  try {
    const res = await fetch("/ask", {method: "POST", headers: {"Content-Type": "application/json"},
                                     body: JSON.stringify({question})});
    const data = await res.json();
    if (!res.ok) { waiting.className = "msg err"; waiting.textContent = data.detail || "Something went wrong."; }
    else {
      waiting.textContent = data.answer;
      const details = document.createElement("details");
      const summary = document.createElement("summary");
      summary.textContent = "Retrieved sections (cited: " + (data.cited.length ? data.cited.join(", ") : "none") + ")";
      details.appendChild(summary);
      data.sources.forEach((s) => {
        const p = document.createElement("div");
        p.textContent = "[" + s.id + "] (score " + s.score + ") " + s.text;
        details.appendChild(p);
      });
      waiting.appendChild(details);
    }
  } catch (err) {
    waiting.className = "msg err"; waiting.textContent = "Could not reach the server: " + err;
  }
  btn.disabled = false;
  input.focus();
});
</script>
</body>
</html>"""


@app.get("/", response_class=HTMLResponse)
def home() -> str:
    return PAGE.replace("__WELCOME__", json.dumps(WELCOME))
