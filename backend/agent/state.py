"""Shared LangGraph conversation state schema for one incident thread."""

from typing import TypedDict


class State(TypedDict, total=False):
    # Conversation turn history and agent response
    messages: list
    message: str
    reply: str
    stage: str

    # Extracted user & incident context
    employee_id: str
    location: str
    service: str
    symptom: str
    operating_system: str
    error_code: str

    # Outage check results
    outage_status: str
    outage_reference: str
    outage_update: str
    outage_last_updated: str
    outage_warnings: list

    # History lookup & RAG retrieval
    incident_history: list
    retrieved_chunks: list
    retrieval_relevance: bool
    query_rewrite_count: int
    query: str

    # Troubleshooting step tracking
    suggested_steps: list
    attempted_steps: list
    successful_steps: list
    failed_steps: list
    skipped_steps: list
    attempt_count: int
    current_step: dict
    tried_text: str
    resolved: bool

    # Escalation & ticket creation
    priority: str
    ticket_id: str
    ticket_status: str
    want_ticket: bool
    urgent: bool

    # Clarification & retry counters
    asks: int
    detail_asks: int
    clarified: bool
