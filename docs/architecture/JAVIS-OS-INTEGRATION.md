# Vision Humanity AI + JAVIS OS Integration Architecture

Status: Phase 2 mock backend prototype committed on `integration/javis-os-architecture`; live JAVIS integration remains disabled.

## 1. Goals

Use JAVIS OS as an optional, self-hosted agent/workflow runtime for Vision Humanity AI (VHA), while keeping VHA usable without JAVIS. Preserve the existing website and its current translator/decoder behavior until each replacement is tested.

Initial VHA capabilities in the current repository:
- Static HTML/CSS website.
- Browser-side language translation through MyMemory.
- Browser speech recognition and speech synthesis.
- Image upload preview; image analysis is currently a placeholder, not an AI inference service.

## 2. Proposed logical architecture

```text
VHA Web UI (browser)
   |
   | HTTPS / same-origin API
   v
VHA Backend / API Gateway
   |-- Authentication + authorization
   |-- Input validation, rate limits, audit events
   |-- Provider adapter (OpenAI initially; swappable)
   |
   | authenticated, allow-listed requests
   v
JAVIS OS Adapter (server-side)
   |-- Agent/workflow invocation
   |-- Task status + result normalization
   |-- Explicit tool allow-list
   |
   v
JAVIS OS (self-hosted, private network)
   |-- Dedicated VHA agents
   |-- Workflows and knowledge/memory scoped to VHA
   |-- Optional MCP tools, disabled by default
   |
   v
External model providers (only when configured/needed)
```

JAVIS OS is not called directly from browser JavaScript. The VHA backend is the trust boundary and owns credentials, authorization, validation, quotas and logging.

## 3. Integration boundaries

- Keep the public VHA website separate from the private JAVIS control plane.
- Never expose JAVIS admin credentials, provider API keys, MCP credentials, or private memory to the browser.
- Do not expose a generic proxy to arbitrary JAVIS routes or tools.
- Start with a narrow adapter contract: health check, submit approved task, poll task status, retrieve normalized result.
- Bind the adapter to a private network or localhost during development. Production requires HTTPS, authentication, network restrictions and explicit origin/CSRF protections.
- Treat all user uploads, agent output, retrieved documents and tool results as untrusted input.
- Do not give agents unrestricted shell, filesystem, browser, GitHub write, or deployment access.

## 4. First agent set

1. **VHA Translator Agent** — translation and language detection; returns source/target language, translated text and uncertainty notes.
2. **VHA General Decoder Agent** — explains user-provided text or images when a supported vision model is configured; returns evidence-based observations and uncertainty.
3. **VHA Nature Research Agent** — provides research-grounded animal/bird sound and behavior interpretations. Must not claim exact human-language translation.
4. **VHA Orchestrator** — routes requests to the above agents; cannot grant tools or permissions.

Human-to-animal signal generation, if later explored, must be clearly marked experimental, species-aware and welfare-first; never claim guaranteed communication.

## 5. API contract (mock prototype implemented; production contract still pending)

All endpoints are on the VHA backend, not exposed directly by JAVIS. The current implementation is a local mock only; it does not contact JAVIS or an external AI provider.

- `GET /api/integrations/javis/health` — returns configured/connected status without leaking internal hostnames or secrets.
- `POST /api/ai/tasks` — accepts `{ "capability": "...", "input": {...} }`; validates capability and payload size, authenticates user, applies rate limits and creates a task.
- `GET /api/ai/tasks/{task_id}` — returns `queued | running | succeeded | failed` and a normalized result/error.
- Responses include a request ID. Never return provider credentials, raw internal traces, secret-bearing environment values or unrestricted tool output.

The adapter must enforce a fixed capability-to-agent mapping. The client cannot choose arbitrary agent IDs, tool names, filesystem paths, URLs or shell commands.

## 6. Data and memory policy

- Separate VHA memory from personal/default JAVIS memory using a dedicated workspace/brain or equivalent supported isolation boundary.
- Store only data required for the feature and define retention/deletion behavior before enabling persistent memory.
- Do not place API keys, passwords, session cookies, or private user uploads in prompts, Markdown memory, logs or Git.
- Redact secrets and minimize personally identifying information in operational logs.
- Obtain user consent before sending uploads or conversation content to an external model provider.
- Keep the existing VHA website functional if JAVIS is offline; show a clear unavailable message and do not silently fall back to an unapproved provider.

## 7. Security rollout gates

Before any production connection:
- Confirm the exact JAVIS version and supported API/authentication mechanism from its installed documentation/source.
- Confirm VHA backend framework and deployment topology.
- Establish service-to-service authentication (short-lived credential or mTLS where supported), TLS, private network access and secret rotation.
- Configure least-privilege agent/tool permissions; MCP disabled until individually reviewed.
- Add request size/time limits, rate limiting, abuse controls and structured audit logs.
- Test authentication failures, cross-user isolation, prompt injection, malicious uploads, SSRF, replay, oversized requests and JAVIS outage behavior.
- Keep deployment and GitHub write operations human-approved.

## 8. Phased implementation

**Phase 0 — Architecture: complete.** Trust boundaries, agent responsibilities, proposed API and security gates are documented.

**Phase 1 — Repository and runtime discovery: initial inspection complete.** The uploaded JAVIS source archive is version `0.814.0`. It contains FastAPI routes, agent/workflow runtimes, a background task queue and API-token scopes (`full`, `chat`, `sync`). The precise supported external task-invocation contract and least-privilege integration path still require verification; no direct JAVIS call has been implemented.

**Phase 2 — Local adapter prototype: initial mock implementation committed.** Added `backend/app/main.py`, `backend/requirements.txt`, `backend/tests/test_api.py` and `backend/README.md`. The API has a fixed capability allow-list, API-key guard, bounded JSON input, mock task submission/status and a mock JAVIS health response. Tests are authored but have not yet been executed in a verified runtime. No production credentials or JAVIS connection are used.

**Phase 3 — Private JAVIS connection:** connect only the translator agent in a local/private environment; verify authentication, isolation, logging and failure handling.

**Phase 4 — Capability expansion:** add decoder and nature research agents one at a time after model capability, consent, accuracy and safety tests.

**Phase 5 — Deployment:** security review, operational monitoring, backup/restore and explicit owner approval before production rollout.

## 9. Acceptance criteria

- Existing VHA website still loads and current features are not regressed.
- No secret or privileged JAVIS endpoint is reachable from browser code.
- An unauthenticated or cross-user request cannot invoke or read another user's tasks.
- Only allow-listed capabilities can be invoked.
- JAVIS outage does not break the public website.
- Tests cover success, invalid input, unauthorized access, timeout, provider failure and task isolation.
- All production credentials remain outside Git and browser bundles.

## 10. Known unknowns to resolve

- The VHA repository now also contains an initial `backend/` mock prototype on this integration branch; deployment topology and production user authentication remain unspecified.
- JAVIS archive README describes a self-hosted agent platform, but its precise stable API/auth contract must be verified against the actual installed version before implementation.
- Hosting domain, backend runtime, user-account model, expected traffic and data-retention requirements are not yet specified.
