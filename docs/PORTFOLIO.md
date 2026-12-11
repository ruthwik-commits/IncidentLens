# Portfolio and resume guidance

This is an implementation starter, not evidence of the candidate's personal experience. Read the code, make meaningful changes, run it independently and explain the design and limitations. Keep employment experience distinct from personal projects.

## Resume entry after personal verification

**IncidentLens | Agentic AI Incident Investigation Sandbox**  
Python, FastAPI, Pydantic, SQLite, Docker, GitHub Actions; add LangGraph, MCP and Ollama only after personally verifying the relevant integration and describe the MCP adapter accurately.

- Implemented an adaptive incident investigation workflow with bounded diagnostic tool selection, structured evidence citations and a deterministic approval policy.
- Built a role-separated local LLM workflow for planning, diagnosis and review, with structured response validation and fail-closed recovery proposals (only after live-model verification).
- Created a reproducible benchmark across 40 synthetic incident fixtures, comparing raw-log, fixed-collection and adaptive-collection workflows and recording accuracy, evidence support and latency.
- Developed an approval-gated simulated recovery API with SQLite-backed audit history, idempotent decisions and automated security regression tests.

Use measured live results only after running them. Do not claim production deployment, real incident remediation, real customer impact or model accuracy from the deterministic benchmark. Add a GitHub link and a short recorded demo after you own and verify the implementation.

## Interview preparation

Explain why a deterministic policy is stronger than relying solely on a reviewer LLM; why the fixed baseline also succeeds; how untrusted evidence is isolated from control flow; why the system abstains on missing/conflicting evidence; how SQLite transactions prevent approval races; and how to validate recovery without fixture gold labels in a live environment.
