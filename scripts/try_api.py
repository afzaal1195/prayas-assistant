import sys
from pathlib import Path

import httpx

import os
BASE = os.environ.get("API_URL", "http://127.0.0.1:8000")
args = [a for a in sys.argv[1:] if not a.startswith("--")]
question = args[0] if args else "Who can approve a small purchase?"
skip_ingest = "--no-ingest" in sys.argv

doc = Path("data/sample_ops_policy_sections.txt").read_text(encoding="utf-8")

try:
    with httpx.Client(base_url=BASE, timeout=180) as client:
        if not skip_ingest:
            r = client.post("/ingest", json={"text": doc})
            r.raise_for_status()
            print("INGEST:", r.json(), "\n")
        r = client.post("/ask", json={"question": question, "k": 3})
        if r.status_code != 200:
            sys.exit(f"ASK failed ({r.status_code}): {r.json().get('detail', r.text)}")
        body = r.json()
except httpx.ConnectError:
    sys.exit(f"Cannot reach {BASE}. Start the server in another PowerShell window first: uvicorn app.main:app --reload")

print("QUESTION:", body["question"])
print("MODE:    ", body["mode"])
print("ANSWER:  ", body["answer"])
print("CITED:   ", body["cited"])
print("\nSOURCES:")
for s in body["sources"]:
    print(f"  [{s['id']}] {s['score']:.3f} | {s['text'][:110]}...")
if "prompt" in body:
    print("\nPROMPT SENT TO THE LLM:\n" + "-" * 60)
    print(body["prompt"])
