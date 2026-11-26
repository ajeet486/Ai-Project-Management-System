import logging
from typing import List, Dict, Any
from app.mcp.client import BaseMCPClient
from app.mcp.tool_registry import MCPToolDefinition, MCPToolType, MCPToolCallResult

logger = logging.getLogger(__name__)


class JiraClient(BaseMCPClient):
    """
    Jira Integration adhering to Model Context Protocol (MCP).
    Supports searching issues, reading status/blockers, creating issues, and updating issues.
    """

    def __init__(self, instance_url: str = "", user_email: str = "", api_token: str = ""):
        self.instance_url = instance_url or "https://jira.example.atlassian.net"
        self.user_email = user_email
        self.api_token = api_token
        self._mock_issues = [
            {
                "key": "PROJ-101",
                "summary": "Implement LangGraph state machine with Groq",
                "status": "In Progress",
                "priority": "High",
                "assignee": "alex.dev@example.com",
                "duedate": "2026-11-25",
                "description": "Set up nodes for input validation, tool discovery, execution, evidence collection, and output validation.",
                "blockers": []
            },
            {
                "key": "PROJ-104",
                "summary": "Security audit: Human confirmation for sensitive MCP write actions",
                "status": "To Do",
                "priority": "Highest",
                "assignee": "bob.security@example.com",
                "duedate": "2026-11-24",
                "description": "Ensure any tool categorized as SENSITIVE_WRITE halts for human approval before invocation.",
                "blockers": ["Requires architecture review"]
            }
        ]

    def get_service_name(self) -> str:
        return "jira"

    def get_tools(self) -> List[MCPToolDefinition]:
        return [
            MCPToolDefinition(
                name="jira_search_issues",
                description="Search Jira project issues by JQL or keyword query.",
                category=MCPToolType.READ,
                service=self.get_service_name(),
                parameters={
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Search keyword, issue key, or JQL query"}
                    },
                    "required": ["query"]
                },
                requires_confirmation=False
            ),
            MCPToolDefinition(
                name="jira_get_issue_details",
                description="Retrieve full details, status, assignee, and blockers for a specific Jira issue key.",
                category=MCPToolType.READ,
                service=self.get_service_name(),
                parameters={
                    "type": "object",
                    "properties": {
                        "issue_key": {"type": "string", "description": "Jira issue key, e.g. PROJ-101"}
                    },
                    "required": ["issue_key"]
                },
                requires_confirmation=False
            ),
            MCPToolDefinition(
                name="jira_create_issue",
                description="Create a new Jira issue/task in the project.",
                category=MCPToolType.WRITE,
                service=self.get_service_name(),
                parameters={
                    "type": "object",
                    "properties": {
                        "summary": {"type": "string", "description": "Issue summary/title"},
                        "description": {"type": "string", "description": "Issue description"},
                        "priority": {"type": "string", "enum": ["Lowest", "Low", "Medium", "High", "Highest"], "default": "Medium"}
                    },
                    "required": ["summary", "description"]
                },
                requires_confirmation=False
            ),
            MCPToolDefinition(
                name="jira_update_issue_status",
                description="Update the status or resolve a Jira issue. Classified as sensitive write.",
                category=MCPToolType.SENSITIVE_WRITE,
                service=self.get_service_name(),
                parameters={
                    "type": "object",
                    "properties": {
                        "issue_key": {"type": "string", "description": "Issue key, e.g. PROJ-101"},
                        "new_status": {"type": "string", "enum": ["To Do", "In Progress", "Done", "Blocked"]}
                    },
                    "required": ["issue_key", "new_status"]
                },
                requires_confirmation=True
            ),
        ]

    async def execute_tool(self, tool_name: str, arguments: Dict[str, Any]) -> MCPToolCallResult:
        if tool_name == "jira_search_issues":
            query = arguments.get("query", "").lower()
            results = [
                iss for iss in self._mock_issues
                if query in iss["key"].lower() or query in iss["summary"].lower() or query in iss["description"].lower()
            ]
            citations = [
                {"source": "Jira", "id": iss["key"], "title": iss["summary"], "status": iss["status"], "assignee": iss["assignee"]}
                for iss in results
            ]
            return MCPToolCallResult(
                tool_name=tool_name,
                service=self.get_service_name(),
                success=True,
                data=results,
                raw_citations=citations
            )

        elif tool_name == "jira_get_issue_details":
            issue_key = arguments.get("issue_key", "").upper()
            for iss in self._mock_issues:
                if iss["key"].upper() == issue_key:
                    return MCPToolCallResult(
                        tool_name=tool_name,
                        service=self.get_service_name(),
                        success=True,
                        data=iss,
                        raw_citations=[{"source": "Jira", "id": iss["key"], "title": iss["summary"], "status": iss["status"]}]
                    )
            return MCPToolCallResult(
                tool_name=tool_name,
                service=self.get_service_name(),
                success=False,
                error=f"Jira issue '{issue_key}' was not found."
            )

        elif tool_name == "jira_create_issue":
            next_num = len(self._mock_issues) + 105
            new_key = f"PROJ-{next_num}"
            new_issue = {
                "key": new_key,
                "summary": arguments.get("summary"),
                "description": arguments.get("description"),
                "priority": arguments.get("priority", "Medium"),
                "status": "To Do",
                "assignee": "unassigned@example.com",
                "duedate": "TBD",
                "blockers": []
            }
            self._mock_issues.append(new_issue)
            return MCPToolCallResult(
                tool_name=tool_name,
                service=self.get_service_name(),
                success=True,
                data=new_issue,
                raw_citations=[{"source": "Jira", "id": new_key, "title": new_issue["summary"]}]
            )

        elif tool_name == "jira_update_issue_status":
            issue_key = arguments.get("issue_key", "").upper()
            new_status = arguments.get("new_status")
            for iss in self._mock_issues:
                if iss["key"].upper() == issue_key:
                    iss["status"] = new_status
                    return MCPToolCallResult(
                        tool_name=tool_name,
                        service=self.get_service_name(),
                        success=True,
                        data={"key": issue_key, "status": new_status, "updated": True},
                        raw_citations=[{"source": "Jira", "id": issue_key, "title": iss["summary"], "status": new_status}]
                    )
            return MCPToolCallResult(
                tool_name=tool_name,
                service=self.get_service_name(),
                success=False,
                error=f"Jira issue '{issue_key}' does not exist to update."
            )

        return MCPToolCallResult(
            tool_name=tool_name,
            service=self.get_service_name(),
            success=False,
            error=f"Tool '{tool_name}' not implemented for Jira service."
        )
