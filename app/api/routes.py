from fastapi import APIRouter, HTTPException, Depends
from app.api.schemas import ChatRequest, ChatResponse
from app.agents.orchestrator import AgentOrchestrator
from app.agents.chatbot import GroqChatbot
from app.mcp.manager import MCPManager
from app.integrations.gmail import GmailClient
from app.integrations.notion import NotionClient
from app.integrations.jira import JiraClient
from app.config import get_settings

router = APIRouter(prefix="/api/v1", tags=["Assistant"])

# Singleton dependency initialization
_orchestrator: AgentOrchestrator = None


def get_orchestrator() -> AgentOrchestrator:
    global _orchestrator
    if _orchestrator is None:
        settings = get_settings()
        mcp_manager = MCPManager()
        # Register external MCP integrations
        mcp_manager.register_client(GmailClient())
        mcp_manager.register_client(NotionClient())
        mcp_manager.register_client(JiraClient())

        chatbot = GroqChatbot()
        _orchestrator = AgentOrchestrator(mcp_manager=mcp_manager, chatbot=chatbot)
    return _orchestrator


@router.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest, orchestrator: AgentOrchestrator = Depends(get_orchestrator)):
    """
    Main conversational endpoint:
    Runs the full LangGraph orchestration flow with input guardrails,
    MCP retrieval, Groq generation, and output validation.
    """
    try:
        final_state = await orchestrator.run(
            user_query=request.query,
            user_role=request.user_role,
            conversation_id=request.conversation_id,
            human_approved=request.confirm_sensitive_actions
        )

        return ChatResponse(
            conversation_id=request.conversation_id,
            response=final_state.get("final_response", ""),
            citations=final_state.get("retrieved_evidence", []),
            needs_confirmation=final_state.get("needs_human_confirmation", False),
            pending_action=final_state.get("pending_tool_name"),
            warnings=final_state.get("output_warnings", []),
            success=final_state.get("is_valid_input", True)
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Internal assistant error: {str(exc)}")


@router.get("/tools")
async def list_tools(orchestrator: AgentOrchestrator = Depends(get_orchestrator)):
    """Returns all registered MCP tools and their security authorization status."""
    return [tool.model_dump() for tool in orchestrator.mcp_manager.list_all_tools()]
