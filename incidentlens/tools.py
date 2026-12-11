"""Read-only tool registry shared by the workflow and optional MCP server."""
from .scenarios import get_incident, runbook_search, TOOLS


def read_tool(incident_id: str, name: str, query: str = "") -> list[dict]:
    if name not in TOOLS:
        raise ValueError("tool not allowlisted")
    incident = get_incident(incident_id)
    if name == "runbooks":
        return runbook_search(query[:4000])
    return incident.streams[name]
