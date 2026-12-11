# Validation performed in the authoring environment

- Python 3.13.5; FastAPI 0.128.2, Pydantic 2.13.5, HTTPX 0.28.1, pytest 9.0.2.
- `python -m pytest -q`: 50 passed, 1 skipped (optional LangGraph missing).
- `python -m incidentlens.evaluate`: 120/120 deterministic investigations completed; measured output included under `results/`.
- The FastAPI test client exercised authentication, valid and invalid investigations, operator approval and HTML route. Browser visual rendering was not tested.
- Live Ollama inference, LangGraph optional execution, MCP transport, Docker and remote GitHub Actions were not run here. Mocked model tests exercise role transitions but do not measure model capability.
