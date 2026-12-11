"""Optional MCP v1 stdio server; deliberately exposes only read tools."""
from mcp.server.fastmcp import FastMCP
from .tools import read_tool

mcp=FastMCP("IncidentLens diagnostics")
@mcp.tool()
def logs(incident_id: str)->list[dict]: return read_tool(incident_id,"logs")
@mcp.tool()
def metrics(incident_id: str)->list[dict]: return read_tool(incident_id,"metrics")
@mcp.tool()
def traces(incident_id: str)->list[dict]: return read_tool(incident_id,"traces")
@mcp.tool()
def deployments(incident_id: str)->list[dict]: return read_tool(incident_id,"deployments")
@mcp.tool()
def runbooks(incident_id: str,query: str)->list[dict]: return read_tool(incident_id,"runbooks",query)
if __name__=="__main__": mcp.run(transport="stdio")
