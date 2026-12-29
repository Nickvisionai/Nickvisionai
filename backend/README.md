# Vision Humanity AI backend (Phase 2 — mock adapter)

This is a **mock-only** FastAPI backend. It does not connect to JAVIS OS, call an AI
provider, or execute tools. Its purpose is to test the VHA API boundary safely.

## Run locally (macOS / Linux)

From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
export VHA_API_KEY="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
uvicorn app.main:app --app-dir backend --reload
```

Open `http://127.0.0.1:8000/docs` for the local API docs.

## Endpoints

- `GET /health` — public liveness only.
- `GET /api/integrations/javis/health` — reports mock status; no JAVIS call.
- `POST /api/ai/tasks` — allow-listed capabilities: `translator`, `general_decoder`, `nature_research`.
- `GET /api/ai/tasks/{task_id}` — read a task created in this process.

Task endpoints require `X-VHA-API-Key`. If `VHA_API_KEY` is missing, task endpoints fail closed.
Tasks are stored in memory and disappear when the process restarts. Do not use this as
a production user-authentication system.

## Tests

From the repository root:

```bash
PYTHONPATH=backend pytest backend/tests -q
```

## Safety boundary

- No browser-side JAVIS credentials.
- No arbitrary JAVIS route proxy.
- No shell, filesystem, MCP, browser, or GitHub tool execution.
- No external model/provider calls.
- No persistent user content or memory.
- Real JAVIS connectivity remains disabled until its exact API/auth contract and
  least-privilege isolation are verified.
