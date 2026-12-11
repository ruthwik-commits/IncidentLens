# Engineering decisions

- **Bounded state machine:** finite diagnostic tools and explicit termination prevent repeated calls or uncontrolled agent loops. Optional LangGraph implementation replaces only the planner/collector loop. Native and graph paths share functions.
- **Role separation:** model-driven planner chooses tools; analyst returns a typed cause and citations; reviewer challenges the result. The deterministic policy, not the reviewer, authorizes a proposal. Demo mode does not call a model or simulate independent LLM agents.
- **Tool boundary:** only diagnostic reads are available to models. The registry rejects unknown tools and restricts incident IDs. Runbook search treats log text as search data. Separate MCP stdio adapter provides read tools to external clients.
- **Approval boundary:** FastAPI checks the operator key, and SQLite uses a write transaction to reject conflicting approvals and make identical repeated requests idempotent. The only write effect is a sandbox database transition. No model-generated commands or shell calls are accepted.
- **Observability:** stage events, decisions, selected tools, evidence, support results, durations, token counts, and approval outcomes are persisted. This does not expose private model chain-of-thought.
- **Data:** deterministic, synthetic service telemetry; no real customer information or external infrastructure credentials.

## Upgrade path

1. Run and document the full live-model benchmark; add disjoint held-out examples and evaluate abstention.
2. Replace fixtures with read-only Prometheus and OpenTelemetry data from a disposable local microservices app. Implement safe fault injection with independently observed recovery probes.
3. Build a real MCP client transport and compare registry and MCP execution results. Add authentication and per-tool scopes before remote use.
4. Add persistent LangGraph checkpointing, retries, and cancellation; integrate structured distributed traces and a CI regression threshold for real-model experiments.
5. Add dense retrieval and compare it with lexical retrieval on independently labelled runbook questions. Add deployment and load tests only when required.
