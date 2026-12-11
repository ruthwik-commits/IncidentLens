# IncidentLens

Investigates (synthetic) incidents and suggests their likely root cause. Evidence is collected to back up this suggestion. Approval is then obtained from an operator to perform a test (simulated) resolution of the identified incident. Optionally, a local machine hosted Large Language Model may be used to enable separate (planner, analyst and approver) use of an external model interface. Alternatively, a non-GPU, no-API-key, and free to use deterministic back-end provides a working solution.

Note: This is not a production AIOps offering – just a sandbox prototype. No actual systems are altered. Also, whilst a synthetic, signature based benchmark is provided, no assessment of real-time LLM performance or production quality is made.

## Quick start (Windows PowerShell)

Install Python 3.12 or 3.13 first. From the extracted project directory:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m uvicorn incidentlens.api:app --host 127.0.0.1 --port 8000
```

Open **http://127.0.0.1:8000**. The dashboard uses local demonstration keys `local-analyst` and `local-operator`. Select an incident, investigate, inspect evidence and the trace, and approve or reject the sandbox recovery. Open `/docs` for the interactive OpenAPI interface. Do not expose this service to the internet with its default keys.

Linux/macOS/WSL equivalent:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m uvicorn incidentlens.api:app --host 127.0.0.1 --port 8000
```

The dashboard has no frontend build step. CLI example: `python -m incidentlens INC-004`. This incident contains an instruction-injection log line; it must be treated as data.

## Run real LLM agents locally

1. Install [Ollama](https://ollama.com/) and start its local service.
2. Pull a model that supports structured output: `ollama pull qwen2.5:7b`. Choose a smaller model if hardware cannot handle 7B parameters. Model quality and RAM requirements vary.
3. Start IncidentLens as above and choose **Ollama (local LLM)** in the dashboard.
4. For LangGraph orchestration, install `python -m pip install -r requirements-agents.txt` and select LangGraph in the dashboard (or use `--engine langgraph`).

```bash
python -m incidentlens INC-004 --mode ollama --engine langgraph
python -m incidentlens.evaluate --mode ollama --engine langgraph --limit 4 --out results/live_smoke
```

Set `OLLAMA_MODEL` and `OLLAMA_URL` in your shell to override defaults. `.env.example` documents environment variables; the application does not automatically load it for native execution. The real LLM path uses Ollama's `/api/chat` structured JSON schema, validates responses with Pydantic, and fails explicitly if inference fails. A live model was not available in the authoring environment. Mocked tests cover planner/analyst/reviewer transitions, but are not a substitute for live inference.

## Architecture

```mermaid
flowchart TD
    A[Alert and service scope] --> P[Planner role]
    P -->|Select allowed unused tool| T[Read-only diagnostic tools]
    T --> S[Evidence state and trace]
    S --> P
    P -->|Finish / budget reached| D[Analyst role]
    D --> R[Reviewer role in LLM multi mode]
    R --> G[Deterministic evidence policy]
    G -->|Unsupported / conflict| H[Human review]
    G -->|Supported| K[Allowlisted recovery proposal]
    K --> DB[(SQLite run history)]
    DB --> O{Operator approval}
    O -->|Reject| X[Rejected]
    O -->|Approve| E[Simulated recovery transition]
    E --> V[Simulated health verification and audit]
```

Both the core and (optional) LangGraph components provide identical plan and observe facilities. Both analyst and checker operate post data gathering. Each of the analysers can be invoked (once only). Writes cannot be initiated by the planner. Policies demand that there are at least two corresponding data streams related to the service impacted. Fabricated references and alternative (supported) theories are disallowed. Server policies determine which remediation is undertaken – model output never drives this decision.

## Benchmark

```bash
python -m incidentlens.evaluate
```

40 deterministic fixtures, 10 failure categories, four variations per category (complete or one unavailable telemetry source, unrelated noise, and adversarial log text). The benchmark compares raw logs, fixed collection with one analyst, and adaptive collection with an evidence gate. In Ollama mode the first two use a model analyst, while the third uses planner, analyst and reviewer model roles. In demo mode all use deterministic logic. See `results/` for actual local output, and `docs/EVALUATION.md` for caveats.

## Optional MCP server

```bash
python -m pip install -r requirements-agents.txt
python -m incidentlens.mcp_server
```

This MCP v1 stdio server exposes the same five read-only diagnostic tools to an MCP client. It is a separate adapter; the current investigation engine calls the shared tool registry directly, not through MCP transport. Do not claim end-to-end MCP orchestration until a client adapter is added and tested.

## Docker (optional)

```bash
docker compose up --build
```

The base image contains the native engine, not optional LangGraph/MCP dependencies. The API is published on loopback and the database persists in a named volume. Docker execution was not tested in the authoring environment. To use a host Ollama instance from a container, configure Ollama to listen on an interface accessible from that container, without exposing it publicly. Native execution is simpler for the first demo.

## Repository layout

```text
incidentlens/
  agent.py          # bounded planner, evidence collection, analyst and policy
  providers.py      # Ollama structured outputs and schemas
  scenarios.py      # 40 synthetic fixtures and lexical runbook retrieval
  tools.py          # allowlisted read-only diagnostic tools
  store.py          # SQLite persistence and atomic approval
  api.py            # FastAPI with analyst/operator keys
  dashboard.html    # browser dashboard
  mcp_server.py     # optional read-only MCP adapter
  evaluate.py       # per-case CSV and aggregate JSON
  __main__.py       # CLI
 tests/             # regression and API tests
 docs/              # architecture, evaluation and portfolio guidance
 results/           # measured demo benchmark
 .github/workflows/ # CI definition
```

## Security and limitations

-Local APIs use just two roles (not production, OAuth, multi-tenancy and TLS). API keys are shared and local default settings are open.

- Synthetic telemetry is used. Recovery involves flipping between states based on known ‘fixtures’ – it is not actual system re-booting, or system health checking.
- Precise problem signatures are exposed to rules. Assessment of rule effectiveness relates to how well rules detect previously seen problems (not whether they can recognise new, unknown production issues).
- Only basic text-based (BM25 like) search is supported for runbooks. Further planned features include: advanced (dense and hybrid) RAG, real time monitoring (Prometheus/OpenTelemetry), access to external data stores, Kubernetes and full MCP client integration.
- Run and approvals information persists through system reboots. Whilst models are being collected (synchronously) they are not persisted if a process crashes.
- Model invocations do time-out but do not support re-trying. Trace information is stored locally (not using distributed tracing).
- CI support is provided. To execute CI using GitHub Actions, users need to upload their code repository. Both live models and optional additional software packages need to be validated on the destination system.

## References

- [LangGraph graph API](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [Ollama structured outputs](https://docs.ollama.com/capabilities/structured-outputs)
- [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)
- [Microsoft AIOpsLab](https://github.com/microsoft/AIOpsLab) — possible next-stage real fault-injection environment, not bundled or used in current benchmarks.
