"""LangChain @tool wrappers exposing local outage, history, guide, and ticket tools to LangGraph."""

from typing import Optional
from langchain_core.tools import tool

from tools import incident_tool, outage_tool, retrieval_tool, ticket_tool


@tool
def check_network_status(location: str, service: str) -> dict:
    """Recorded outage status for a location and service."""
    return outage_tool.check_network_status(location, service)


@tool
def search_incident_history(service: str, location: str, symptom: str, limit: int = 3) -> list:
    """Related past incidents."""
    return incident_tool.search_incident_history(service, location, symptom, limit)


@tool
def retrieve_troubleshooting_steps(
    service: str,
    symptom: str,
    operating_system: Optional[str] = None,
    error_code: Optional[str] = None,
) -> list:
    """Guide sections with step IDs and sources."""
    return retrieval_tool.retrieve_troubleshooting_steps(service, symptom, operating_system, error_code)


@tool
def create_ticket(
    employee_id: str,
    location: str,
    issue: str,
    priority: str,
    service: str = "",
    category: str = "general",
    attempted_steps: Optional[list] = None,
    outage_ref: str = "",
) -> dict:
    """Create a ticket, or return the existing open one."""
    return ticket_tool.create_ticket(
        employee_id,
        location,
        issue,
        priority,
        service=service,
        category=category,
        attempted_steps=attempted_steps or [],
        outage_ref=outage_ref,
    )
