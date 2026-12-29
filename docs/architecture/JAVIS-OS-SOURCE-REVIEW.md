# JAVIS OS source review for Vision Humanity AI integration

Review basis: uploaded archive `javis-os-main(1).zip`, source version read from `VERSION` as `0.814.0`. This is a static source review only; JAVIS was not installed or executed.

## Findings

### 1. Runtime and framework
- The server is a Python application built on FastAPI/Starlette (see `server/main.py` and `requirements.txt`).
- The application has a substantial server module set, including agents, workflow runtime, task queue, authentication, memory/brain storage and provider adapters.
- Docker Compose exposes the app on container port 7777. The compose file mounts separate persistent volumes for application state and brains.
- The archive includes a macOS app bundle, start/stop command files and installation documentation. Their presence does not establish that the app is signed, installed or safe to launch on this Mac.

### 2. Authentication and access control
- `server/main.py` installs an HTTP authentication middleware (`_auth_guard`) and a CSRF/DNS-rebinding middleware (`_csrf_guard`).
- On network/public requests the app requires a signed-in session or a valid Bearer API token; setup/login/status routes are explicitly allow-listed.
- API tokens are created through `POST /auth/tokens`, returned in raw form only once, and stored as hashes. Token creation requires a browser session when the login gate is active.
- `server/config.py` declares token scopes `full`, `chat` and `sync`; the sync scope is restricted to `/chat/external`. Token verification is path-aware.
- A token with `full` scope is powerful. Do not use a full-scope token for VHA integration.

### 3. Agent and workflow execution surface
- Agent definitions and management routes are implemented in `server/main.py`, including `GET /agents`, `GET /agents/get`, `POST /agents`, and `POST /agents/delete`.
- Workflow definitions and execution/history routes include `GET /workflows`, `POST /workflows`, `GET /workflows/runs`, `GET /workflows/runs/{run_id}`, and `GET /workflows/run`.
- Runtime task status is exposed at `GET /runtime/tasks/{task_id}`; a resume route exists at `POST /runtime/tasks/{task_id}/resume`.
- The background Kanban task engine in `server/tasks.py` uses a SQLite-backed task store and independent asynchronous workers. It can route work to agents and execute workflows.
- Agent documentation says an agent has a role, system instructions, skills, selected model and its own memory. Workflows chain agent steps and may include verification/retries.
- These are application/dashboard routes, not evidence of a separately versioned, stable third-party integration API. Before calling them from VHA, their exact request schemas, access checks, ownership behavior, streaming semantics and compatibility guarantees must be verified.

### 4. Tool permissions and isolation risk
- JAVIS can provide agents with access to brain files, MCP tools and, for some engines, shell and web capabilities.
- The agent documentation distinguishes restricted background execution from broader access. Some modes can still perform significant actions.
- VHA must not receive unrestricted access to the JAVIS dashboard, arbitrary agent IDs, arbitrary workflow IDs, shell, filesystem, MCP tools, GitHub write, or deployment operations.
- A dedicated VHA brain/workspace and a narrowly scoped service identity are required. Verify that the chosen deployment/version can enforce the required isolation before connecting real user data.

### 5. API Gateway distinction
- The inspected API Gateway design document concerns JAVIS calling third-party APIs through its own MCP/API tools.
- It is not, by itself, an inbound API gateway that exposes a safe VHA-to-JAVIS task interface.
- Therefore VHA still needs its own backend adapter and allow-list in front of JAVIS.

## Recommended integration decision

Do not connect the public VHA browser directly to JAVIS. Use:

```text
VHA browser
  -> VHA backend (authentication, validation, quota, audit)
  -> fixed VHA capability adapter
  -> private JAVIS service
  -> one dedicated VHA brain and pre-approved agent/workflow
```

### First prototype
1. Build a mock adapter in the VHA backend; no JAVIS credentials and no live calls.
2. Define only one operation: submit a translator task and receive a normalized result.
3. Verify the actual JAVIS request/response schema and auth behavior in a local test environment before enabling the adapter.
4. Use a dedicated VHA identity/brain and the narrowest supported token scope. If no scope can safely authorize only the required operation, do not use a broad token; add a server-side, fixed-purpose adapter on the JAVIS side or keep the integration disabled.
5. Keep the translator's current VHA implementation as fallback only if the user has explicitly approved that provider/data flow. Never silently forward private content to a different provider.

## Remaining verification before live integration

- Confirm the exact agent chat/task invocation schema, including streaming vs non-streaming behavior.
- Confirm token scope enforcement on each candidate endpoint, not just token creation.
- Confirm per-user/brain isolation for agent chats, task records, files and memory.
- Confirm how to disable shell, web, MCP, background loops and automatic actions for the VHA agent.
- Confirm request size limits, upload handling, timeouts, cancellation, rate limits and audit logging.
- Confirm licensing and deployment requirements for the intended use.
- Run local security tests before exposing any endpoint beyond localhost/private network.

## Review outcome

The archive provides substantial agent/workflow functionality and built-in authentication, but the reviewed materials do not establish a safe, stable, narrow inbound VHA integration API. The architecture should therefore remain backend-mediated and fail closed until endpoint contracts and least-privilege isolation are verified.
