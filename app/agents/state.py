from typing import TypedDict, List, Dict, Any, Optional
from app.security.permissions import UserRole


class AgentState(TypedDict, total=False):
    """
    Structured state managed by LangGraph across the orchestration lifecycle.
    """
    # User Request Input
    user_query: str
    user_role: UserRole
    conversation_id: str

    # Guardrails
    is_valid_input: bool
    input_validation_error: Optional[str]

    # Analysis & Decomposition
    intent: Optional[str]
    identified_services: List[str]

    # Tool Execution
    pending_tool_name: Optional[str]
    pending_tool_args: Optional[Dict[str, Any]]
    needs_human_confirmation: bool
    human_approved: bool

    # Evidence & Citations
    tool_results: List[Dict[str, Any]]
    retrieved_evidence: List[Dict[str, Any]]

    # Response Generation
    draft_response: Optional[str]
    final_response: Optional[str]
    citations_markdown: Optional[str]
    output_warnings: List[str]
