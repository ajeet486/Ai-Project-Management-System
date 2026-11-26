import json
import logging
from typing import Dict, Any, List
from langgraph.graph import StateGraph, END
from app.agents.state import AgentState
from app.agents.chatbot import GroqChatbot
from app.mcp.manager import MCPManager
from app.mcp.tool_registry import MCPToolType
from app.security.guardrails import InputGuardrail
from app.security.permissions import PermissionManager, UserRole
from app.security.output_validator import OutputValidator
from app.retrieval.evidence import EvidenceCollector, EvidenceItem
from app.retrieval.citations import CitationFormatter

logger = logging.getLogger(__name__)


class AgentOrchestrator:
    """
    LangGraph-based state machine coordinating the secure project management workflow:
    1. Input Validation
    2. Intent Decomposition & Service Detection
    3. Tool Calling & Permission Enforcement
    4. Human Approval Gateway (for SENSITIVE_WRITE)
    5. Evidence Collection
    6. Grounded Groq Generation
    7. Output Validation & PII Redaction
    """

    def __init__(self, mcp_manager: MCPManager, chatbot: GroqChatbot):
        self.mcp_manager = mcp_manager
        self.chatbot = chatbot
        self.workflow = self._build_workflow()

    def _build_workflow(self) -> StateGraph:
        graph = StateGraph(AgentState)

        # Register nodes
        graph.add_node("validate_input", self.node_validate_input)
        graph.add_node("decompose_query", self.node_decompose_query)
        graph.add_node("execute_tools", self.node_execute_tools)
        graph.add_node("generate_response", self.node_generate_response)
        graph.add_node("validate_output", self.node_validate_output)

        # Set entry point
        graph.set_entry_point("validate_input")

        # Define conditional transitions
        graph.add_conditional_edges(
            "validate_input",
            self.router_after_validation,
            {
                "valid": "decompose_query",
                "invalid": END,
            }
        )

        graph.add_conditional_edges(
            "decompose_query",
            self.router_after_decomposition,
            {
                "execute_tools": "execute_tools",
                "direct_generate": "generate_response"
            }
        )

        graph.add_edge("execute_tools", "generate_response")
        graph.add_edge("generate_response", "validate_output")
        graph.add_edge("validate_output", END)

        return graph.compile()

    # --- Router Conditions ---

    def router_after_validation(self, state: AgentState) -> str:
        return "valid" if state.get("is_valid_input", True) else "invalid"

    def router_after_decomposition(self, state: AgentState) -> str:
        # If pending tool or detected services require lookup
        if state.get("pending_tool_name") or state.get("identified_services"):
            return "execute_tools"
        return "direct_generate"

    # --- Node Implementations ---

    async def node_validate_input(self, state: AgentState) -> Dict[str, Any]:
        """Guardrail check for prompt injections, empty inputs, or credentials."""
        query = state.get("user_query", "")
        is_valid, msg = InputGuardrail.validate_input(query)
        if not is_valid:
            return {
                "is_valid_input": False,
                "input_validation_error": msg,
                "final_response": f"Security Alert: {msg}"
            }
        return {"is_valid_input": True, "input_validation_error": None}

    async def node_decompose_query(self, state: AgentState) -> Dict[str, Any]:
        """Uses Groq to decide which MCP tools or services should be invoked."""
        query = state.get("user_query", "")
        available_tools = self.mcp_manager.get_openai_tools()

        system_prompt = (
            "You are a project management assistant dispatcher. Analyze the user question and select "
            "the appropriate tool to gather facts from Gmail, Notion, or Jira. "
            "If the user is asking about status, emails, or project docs, call the search tool. "
            "Never invent facts."
        )

        try:
            tool_choice_msg = self.chatbot.generate_with_tools(
                messages=[{"role": "user", "content": query}],
                tools=available_tools,
                system_prompt=system_prompt
            )

            # Check if LLM picked a tool
            if hasattr(tool_choice_msg, "tool_calls") and tool_choice_msg.tool_calls:
                call = tool_choice_msg.tool_calls[0]
                tool_name = call.function.name
                raw_args = getattr(call.function, "arguments", "{}")
                if isinstance(raw_args, dict):
                    tool_args = raw_args
                elif isinstance(raw_args, str):
                    tool_args = json.loads(raw_args or "{}")
                else:
                    tool_args = {}

                # Verify tool category & authorization
                tool_def = self.mcp_manager.get_tool(tool_name)
                needs_conf = tool_def.requires_confirmation if tool_def else False

                return {
                    "pending_tool_name": tool_name,
                    "pending_tool_args": tool_args,
                    "needs_human_confirmation": needs_conf,
                    "identified_services": [tool_def.service if tool_def else "unknown"]
                }
        except Exception as e:
            logger.warning(f"Tool discovery fallback: {e}")

        # Fallback keyword-based detection
        identified = []
        lower = query.lower()
        if "mail" in lower or "email" in lower:
            identified.append("gmail")
        if "notion" in lower or "spec" in lower or "doc" in lower:
            identified.append("notion")
        if "jira" in lower or "issue" in lower or "ticket" in lower or "proj" in lower:
            identified.append("jira")

        # If keyword matched specific service, set default search tool
        pending_tool = None
        pending_args = None
        if "jira" in identified:
            pending_tool = "jira_search_issues"
            pending_args = {"query": query}
        elif "gmail" in identified:
            pending_tool = "gmail_search_emails"
            pending_args = {"query": query}
        elif "notion" in identified:
            pending_tool = "notion_search_pages"
            pending_args = {"query": query}

        return {
            "pending_tool_name": pending_tool,
            "pending_tool_args": pending_args,
            "needs_human_confirmation": False,
            "identified_services": identified
        }

    async def node_execute_tools(self, state: AgentState) -> Dict[str, Any]:
        """Executes authorized tools while enforcing RBAC and Human Confirmation."""
        user_role = state.get("user_role", UserRole.VIEWER)
        pending_tool = state.get("pending_tool_name")
        pending_args = state.get("pending_tool_args") or {}
        collector = EvidenceCollector()
        tool_results = []

        if pending_tool:
            tool_def = self.mcp_manager.get_tool(pending_tool)
            if not tool_def:
                return {"tool_results": [{"error": f"Tool '{pending_tool}' not registered."}]}

            # 1. RBAC check
            if not PermissionManager.is_tool_allowed_for_role(tool_def.category, user_role):
                return {
                    "tool_results": [{"error": f"Permission Denied: Role {user_role} cannot execute {tool_def.name}."}],
                    "final_response": f"Permission Denied: Your role ({user_role.value}) is not authorized to execute '{tool_def.name}'."
                }

            # 2. Human confirmation check
            if tool_def.requires_confirmation and not state.get("human_approved", False):
                return {
                    "needs_human_confirmation": True,
                    "final_response": f"⚠️ Action Required: Executing '{tool_def.name}' modifies project state. Please confirm approval to proceed."
                }

            # Execute tool
            res = await self.mcp_manager.execute_tool(pending_tool, pending_args)
            tool_results.append(res.model_dump())
            if res.success and res.raw_citations:
                collector.add_tool_result(res.tool_name, res.service, res.data, res.raw_citations)

        # Also search active services if relevant
        for svc in state.get("identified_services", []):
            if svc == "gmail" and pending_tool != "gmail_search_emails":
                gres = await self.mcp_manager.execute_tool("gmail_search_emails", {"query": state.get("user_query", "")})
                if gres.success:
                    collector.add_tool_result(gres.tool_name, "gmail", gres.data, gres.raw_citations)
            elif svc == "jira" and pending_tool != "jira_search_issues":
                jres = await self.mcp_manager.execute_tool("jira_search_issues", {"query": state.get("user_query", "")})
                if jres.success:
                    collector.add_tool_result(jres.tool_name, "jira", jres.data, jres.raw_citations)
            elif svc == "notion" and pending_tool != "notion_search_pages":
                nres = await self.mcp_manager.execute_tool("notion_search_pages", {"query": state.get("user_query", "")})
                if nres.success:
                    collector.add_tool_result(nres.tool_name, "notion", nres.data, nres.raw_citations)

        return {
            "tool_results": tool_results,
            "retrieved_evidence": collector.to_citation_list()
        }

    async def node_generate_response(self, state: AgentState) -> Dict[str, Any]:
        """Prompts Groq with grounded evidence and strict citation instructions."""
        if state.get("final_response"):
            return {}  # Guardrail or confirmation already supplied message

        query = state.get("user_query", "")
        evidence_list = state.get("retrieved_evidence", [])
        tool_results = state.get("tool_results", [])

        # Build grounded context
        context_parts = []
        for ev in evidence_list:
            context_parts.append(
                f"- [Source: {ev['source']} ID: {ev['reference_id']}] Title: {ev['title']} | Snippet: {ev['content_snippet']}"
            )
        evidence_text = "\n".join(context_parts) if context_parts else "No relevant records found."

        system_prompt = (
            "You are a secure, factual project management assistant. "
            "Answer the user's question accurately using ONLY the provided verified evidence. "
            "Cite sources explicitly using tags like [Source: Gmail msg_001] or [Source: Jira PROJ-101]. "
            "Never invent details or extrapolate beyond the retrieved facts. "
            "If information is missing, explicitly say so."
        )

        user_content = f"Question: {query}\n\nVerified Evidence:\n{evidence_text}\n\nTool Results:\n{json.dumps(tool_results, default=str)}"

        draft = self.chatbot.generate_chat_response(
            messages=[{"role": "user", "content": user_content}],
            system_prompt=system_prompt
        )

        return {"draft_response": draft}

    async def node_validate_output(self, state: AgentState) -> Dict[str, Any]:
        """Validates output against PII leaks, unsupported claims, and formats citations."""
        if state.get("final_response"):
            return {}

        draft = state.get("draft_response", "")
        evidence_list = state.get("retrieved_evidence", [])

        # Convert dict evidence back to EvidenceItem
        evidence_items = [
            EvidenceItem(
                source=ev.get("source", "Unknown"),
                reference_id=str(ev.get("reference_id", "")),
                title=ev.get("title", "Reference"),
                content_snippet=ev.get("content_snippet", ""),
                metadata=ev.get("metadata", {})
            )
            for ev in evidence_list
        ]

        # Sanitize and validate
        passed, sanitized_text, warnings = OutputValidator.validate_and_sanitize(
            output_text=draft,
            retrieved_evidence=evidence_list,
            require_citation_check=False
        )

        # Append structured markdown citations block
        citations_md = CitationFormatter.format_citations_markdown(evidence_items)
        final_with_citations = f"{sanitized_text}{citations_md}"

        return {
            "final_response": final_with_citations,
            "citations_markdown": citations_md,
            "output_warnings": warnings
        }

    async def run(self, user_query: str, user_role: UserRole = UserRole.PROJECT_MEMBER, conversation_id: str = "default", human_approved: bool = False) -> AgentState:
        """Runs the LangGraph orchestration flow end-to-end."""
        initial_state: AgentState = {
            "user_query": user_query,
            "user_role": user_role,
            "conversation_id": conversation_id,
            "human_approved": human_approved,
            "is_valid_input": True,
            "retrieved_evidence": [],
            "tool_results": [],
            "output_warnings": []
        }

        result_state = await self.workflow.ainvoke(initial_state)
        return result_state
