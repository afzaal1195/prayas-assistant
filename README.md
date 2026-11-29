# PRAYAS Assistant

A question-answering assistant for schools asking about the PRAYAS RDC (IIT Hyderabad) Campus Tour. It finds the relevant sections of a school guide (chunking, Hugging Face embeddings, in-memory cosine search) and has Claude answer only from them, with citations. When the guide does not cover a question it says so politely, and off-topic requests and prompt-injection attempts are declined. It is integrated into the PRAYAS campus tour platform's request form (see [Integration with the PRAYAS platform](#integration-with-the-prayas-platform)).

Pipeline: question -> top 3 chunks (`BAAI/bge-small-en-v1.5`) -> Claude (`claude-haiku-5-5`) -> answer. Greetings, thanks and goodbyes get fixed replies without calling Claude.

Tested on 86 questions with pass rules written before each run; every experiment, including the rejected ones, is logged in `PROJECT_LOG.md`.

## Setup (Windows PowerShell)

```powershell
cd $HOME\Documents\prayas-assistant
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

If activation is blocked, run once: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

## Run

```powershell
python -m pytest -v
python -m scripts.demo_search
uvicorn app.main:app --reload
```

The default model is `BAAI/bge-small-en-v1.5` (about 130 MB), downloaded from Hugging Face on first use and cached afterwards. Set `$env:EMBED_MODEL` to try another model.

## Evaluate retrieval

```powershell
python -m scripts.evaluate
python -m scripts.evaluate data\my_doc.txt data\my_questions.json
```

Each question in the JSON file has a `q` and an `expect` phrase that must appear exactly once in the document.

## Layout

- `app/chunking.py`: split text into overlapping word chunks
- `app/embeddings.py`: Hugging Face sentence-transformers model
- `app/store.py`: in-memory vector store with cosine search
- `app/main.py`: FastAPI app: `GET /health`, `POST /ingest`, `GET /search`
- `scripts/demo_search.py`: end-to-end demo
- `scripts/compare_chunking.py`: word chunks vs sentence chunks on the same queries
- `tests/`: unit tests (do not need the model)

## Logging

Every evaluation, demo run and API call appends a JSON line to `logs/runs.jsonl`. Read it with `python -m scripts.show_log`. Set `PRAYAS_LOG_DIR` to change the folder.

## Chunk titles experiment

`python -m scripts.evaluate_titles` compares chunks with and without the section title on `data/sample_ops_policy_sections.txt`. Headings are lines starting with `# `.

## Ingest behaviour

`POST /ingest` splits text into chunks of whole sentences (default 40 words). If the text has headings written as lines starting with `# `, chunks stay inside their section and start with the section title.

## Ask (answers with citations)

`POST /ask` with `{"question": "...", "k": 3}` retrieves the top chunks and asks an LLM to answer from them with [1], [2] citations.

```powershell
$env:LLM_PROVIDER = "dry_run"      # default: shows the prompt, calls no LLM, costs nothing
$env:LLM_PROVIDER = "anthropic"    # real answers: also set ANTHROPIC_API_KEY (and optionally ANTHROPIC_MODEL)
```

A Claude Pro subscription does not include API access; the API key comes from the Claude Console and is billed separately. Never put the key in code or commit it.

## Try the API from the command line

With the server running in one window (`uvicorn app.main:app --reload`), in a second window with `.venv` active:

```powershell
python -m scripts.try_api
python -m scripts.try_api "How long are backups kept?"
python -m scripts.try_api "How long are backups kept?" --no-ingest
```

It ingests `data\sample_ops_policy_sections.txt` (skip with `--no-ingest`), asks the question, and prints the answer, the cited sources and, in dry run, the prompt.

## Refusal cutoff experiment

`python -m scripts.evaluate_refusal` compares top scores of answerable questions (`data/eval_questions.json`) and unanswerable ones (`data/unanswerable_questions.json`) and tests score cutoffs.

## Scoring real Claude answers (Experiment 6)
Needs a Claude Console API key (separate from a claude.ai Pro plan). In PowerShell, in the activated .venv:
    $env:LLM_PROVIDER = "anthropic"
    $env:ANTHROPIC_API_KEY = "paste-key-here"
    python -m scripts.evaluate_answers --limit 2
    python -m scripts.evaluate_answers
If the model name is rejected: $env:ANTHROPIC_MODEL = "claude-sonnet-5-5"
Never put the key in a file. It lasts only for that PowerShell window.

## School guide test (Experiment 7)
    python -m scripts.evaluate_answers --set school --limit 2
    python -m scripts.evaluate_answers --set school
Same key setup as above. Data: data/prayas_school_guide.txt, data/school_questions.json, data/school_unanswerable.json.

## Experiment 8
    python -m scripts.check_retrieval          (free, no Claude call)
    python -m scripts.evaluate_answers --set school

## Experiment 9 (retrieval comparison, then answers)
    python -m scripts.check_retrieval
    $env:RETRIEVAL_MODE = "hybrid"   # or dense (default)
    $env:RETRIEVAL_K = "5"           # default 3
    python -m scripts.evaluate_answers --set school

## Saving the API key once (so you do not paste it every time)
In PowerShell (the key is typed once and never goes into the project or into OneDrive):
    New-Item -ItemType Directory -Force "$HOME\.secrets" | Out-Null
    Read-Host "Paste your key" | Set-Content "$HOME\.secrets\claude-api-key" -NoNewline
    cls
The code reads C:\Users\<you>\.secrets\claude-api-key automatically when ANTHROPIC_API_KEY is not set.
evaluate_answers now defaults to the real Claude, so no environment variables are needed.

## Experiment 10 (final check)
    python -m scripts.evaluate_answers --set school
Refusals now end with: For help, please call the Campus Tour Head on <number>. (REFUSAL_CONTACT env var overrides; keep it in sync with the guide.)

## Demo chat page (try the assistant by hand)
```
$env:HF_HUB_OFFLINE = "1"
uvicorn app.demo:app --port 8000
```
Open http://127.0.0.1:8000. It loads the school guide on the first question and uses Claude (key from `~/.secrets/claude-api-key`). Set `LLM_PROVIDER=dry_run` first to try the page without calling Claude. Stop with Ctrl+C.

## Running as a service (for the school form)
```
$env:HF_HUB_OFFLINE = "1"
$env:ASSISTANT_SERVICE_TOKEN = "choose-a-long-random-string"
uvicorn app.service:app --host 127.0.0.1 --port 8001
```
Only `/ask` and `/health` are exposed. The guide loads at startup. When `ASSISTANT_SERVICE_TOKEN` is set, `/ask` needs the same value in an `X-Assistant-Token` header; the Spring Boot backend sends it. Leave it unset only for local experiments.

## Integration with the PRAYAS platform

In production use this service is not called by the browser. The PRAYAS Spring Boot backend sits in front of it:

```
School's browser -> Spring Boot backend -> this service (/ask) -> Claude API
 (React chat box)   POST /api/v1/public/assistant/ask
```

- The backend sends `POST /ask` with `{"question": "..."}` and, when `ASSISTANT_SERVICE_TOKEN` is set, the `X-Assistant-Token` header. Use the same token value on both sides and set it only in the environment, never in code.
- The backend applies the public rate limits (30 questions per IP per hour, 1000 per day site-wide), removes the `[n]` citation markers from the answer, and shows "The assistant is not available right now" if this service is down.
- The backend talks to it over plain HTTP/1.1 at `http://127.0.0.1:8001` (`ASSISTANT_BASE_URL`). Java's default HTTP/2 upgrade handshake makes uvicorn drop the request body (422), so the client is pinned to HTTP/1.1.
- Replies to schools are written in a friendly voice. The model replies internally with a fixed marker when it has no answer, and the code replaces it with: "Sorry, I don't have an answer to that. I can help with questions about the PRAYAS Campus Tour, like who can visit, how to apply, timings and lunch." followed by the contact line (`REFUSAL_CONTACT`).
- The platform with this service included (in its `assistant-service/` folder) is the repository `PRAYAS-with-Integrated-Assistant`; its `INTEGRATION.md` explains how to run all three parts. Keep the two copies of this code in sync.
