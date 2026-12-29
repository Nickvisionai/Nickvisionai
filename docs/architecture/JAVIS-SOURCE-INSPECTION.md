# JAVIS OS Source Inspection — Vision Humanity AI

Inspection date: 2026-12-29
Archive inspected: `javis-os-main(1).zip`
JAVIS version in archive: `0.814.0`

This is a source-inspection note, not a runtime or penetration-test report. The archive was read without installing or executing JAVIS.

## 1. Confirmed architecture

- Backend is Python with FastAPI (the source creates `FastAPI(title="Javis OS")` in `server/main.py`).
- The project has a large modular `server/` codebase, a web dashboard, a local macOS app bundle, Docker deployment files, and documentation.
- Agent and workflow definitions are stored as Markdown files in a selected brain/vault, according to `docs/en/07-agents-and-workflows.md`.
- Agents have a role, system instructions, skills, model/provider selection and their own memory.
- Workflows chain agent steps and may include verification/retry steps.
- Background work uses a task queue/dispatcher. `server/tasks.py` describes SQLite as the task lifecycle source of truth and workers as independent asyncio tasks.
- `server/main.py` declares routes including `/agents`, `/workflows`, `/runtime/tasks/{task_id}`, `/runtime/tasks/{task_id}/resume`, and agent job routes.

## 2. Authentication facts confirmed in source

- `server/main.py` has an HTTP authentication middleware (`_auth_guard`) and CSRF protection middleware.
- When the login gate is active or the app is exposed on a network, protected routes require a valid session or API token.
- The token validator is `_token_ok`; bearer tokens are verified by `config.verify_api_token`.
- `server/config.py` declares token scopes `full`, `chat`, and `sync`. The sync scope is restricted to `/chat/external`.
- `POST /auth/tokens` creates a token and returns the raw token once; the stored representation is a hash. Token creation requires a browser session when the login gate is active.
- The token creation route defaults to `full` if the supplied scope is not recognized. Therefore VHA must explicitly request a supported least-privilege scope and must not assume an arbitrary custom scope such as `vha` is supported.
- The `full` scope is too broad for an internet-facing VHA integration unless a separate, carefully restricted integration boundary is added and tested.

## 3. Agent and workflow API observations

- The dashboard-facing app exposes agent and workflow management routes, including `GET/POST /agents`, `GET/POST /workflows`, workflow run/history routes and runtime task status/resume routes.
- Agent conversations are handled by routes in `server/inbox_agent_chat.py`.
- Task execution is implemented through internal runtime/queue modules, including `server/tasks.py`, `server/task_store.py`, `server/workflow_runtime.py` and `server/workflow_runs.py`.
- The inspected source does not establish a narrow, documented, third-party VHA endpoint that accepts a simple capability request and returns a bounded result. The visible routes are part of JAVIS's own application and include powerful management/execution surfaces.
- Do not treat the presence of `/agents` or `/runtime/tasks/{task_id}` as proof of a safe public agent API. Their exact per-route permissions, payloads and execution side effects must be audited before any direct use.

## 4. Security-relevant capabilities and risks

- The README describes CLI engines with shell execution and web access; the agent documentation confirms that some provider/engine combinations can have shell and web capabilities.
- MCP tools, plugins, file access, background loops, reminders and integrations expand the effective permissions of an agent.
- JAVIS itself documents that it may run with extensive rights on the host machine; `SECURITY.md` explicitly calls out this security-sensitive operating model.
- Docker compose publishes the service port and includes persistent state and brain volumes. A public deployment must be configured with strong admin credentials, login, HTTPS and network restrictions.
- The code contains CSRF and CORS protections. CORS localhost development access is conditional on `JAVIS_DEV_CORS=1`; do not enable it for production integration.
- This archive review is not a complete security audit and does not prove that every endpoint or plugin is safe.

## 5. Recommended VHA integration decision

**Do not connect the public VHA browser directly to JAVIS. Do not give the VHA frontend a JAVIS bearer token. Do not expose the JAVIS dashboard/control plane to VHA users.**

Recommended next prototype:
1. Keep JAVIS private on localhost or a private network.
2. Put a separate VHA backend/API gateway between the website and JAVIS.
3. Start with a mock adapter and tests; do not invoke live agents yet.
4. If a live connection is later approved, create a dedicated VHA-only JAVIS brain and dedicated agents with no shell, no unrestricted file access, no write-capable MCP tools, and no background Auto/pulse.
5. Use a narrow server-side allow-list mapping VHA capabilities to fixed agent/workflow identifiers. Validate input/output, enforce per-user authorization, quotas and timeouts, and redact logs.
6. Do not use the broad `full` token as a permanent integration credential. First establish whether the installed version supports a genuinely restricted machine token or implement a reviewed adapter boundary. If neither is possible, do not connect remotely.
7. Keep the JAVIS host inaccessible from the public internet; use private networking and TLS between backend services where applicable.
8. Test unauthorized access, cross-user task isolation, prompt injection, malicious uploads, timeouts, replay, tool escalation and outage handling before expanding.

## 6. VHA capability mapping (proposed)

| VHA feature | JAVIS role | Guardrails |
|---|---|---|
| Universal Translator | Translator agent/workflow | Text-only first; input/output limits; no external actions |
| Image / General Decoder | Vision-capable agent if supported by configured provider | Upload validation; evidence-based output; uncertainty |
| Nature / Animal Research | Research agent | Scientific interpretation; no claim of exact animal-language translation |
| Orchestrator | VHA backend routing first; optional agent later | Fixed routing table; cannot grant tools or permissions |

Human-to-animal signal generation remains experimental and welfare-first.

## 7. Open questions before implementation

- Does the user's installed JAVIS runtime match this archive's version `0.814.0`?
- Which provider/model is configured and permitted for VHA tasks?
- Can JAVIS issue a token whose permissions are genuinely limited to a dedicated brain and read/execute-only capability set? The current declared token scopes are only `full`, `chat`, and `sync`; this needs additional verification.
- Which backend framework and hosting environment will serve VHA?
- What user authentication, privacy, retention and consent rules should VHA enforce?

## 8. Inspection outcome

The archive contains a capable agent/workflow runtime, but its existing application API is not yet proven suitable as a safe public integration API. The safest next step is a mock VHA adapter and a deeper route-by-route permission review, followed by a private, least-privilege proof of concept only if the permission model supports it.
