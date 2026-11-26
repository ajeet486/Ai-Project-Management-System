import logging
from typing import List, Dict, Any
from app.mcp.client import BaseMCPClient
from app.mcp.tool_registry import MCPToolDefinition, MCPToolType, MCPToolCallResult

logger = logging.getLogger(__name__)


class GmailClient(BaseMCPClient):
    """
    Gmail Integration adhering to Model Context Protocol (MCP).
    Supports searching, reading threads/messages, drafting, and sending emails.
    """

    def __init__(self, credentials_path: str = "credentials.json", token_path: str = "token.json"):
        self.credentials_path = credentials_path
        self.token_path = token_path
        self._mock_store = [
            {
                "id": "msg_001",
                "subject": "Sprint 42 Roadmap and Deployment Window",
                "from": "alice.techlead@example.com",
                "to": "team@example.com",
                "date": "2026-11-20T10:00:00Z",
                "snippet": "We agreed to freeze code on Thursday and deploy Sprint 42 on Friday at 5 PM UTC.",
                "body": "Hi team, Following our sync, we agreed to freeze code on Thursday and deploy Sprint 42 on Friday at 5 PM UTC. Blocker: Jira ticket PROJ-104 needs Notion architecture review."
            },
            {
                "id": "msg_002",
                "subject": "Urgent: Client security review sign-off",
                "from": "bob.security@example.com",
                "to": "alice.techlead@example.com",
                "date": "2026-11-21T14:30:00Z",
                "snippet": "Security audit sign-off received. Ensure PII redaction is fully enabled.",
                "body": "Security audit sign-off received. Ensure PII redaction is fully enabled before customer rollout."
            }
        ]

    def get_service_name(self) -> str:
        return "gmail"

    def get_tools(self) -> List[MCPToolDefinition]:
        return [
            MCPToolDefinition(
                name="gmail_search_emails",
                description="Search user's Gmail emails by query keywords or sender.",
                category=MCPToolType.READ,
                service=self.get_service_name(),
                parameters={
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Search query terms or filters"}
                    },
                    "required": ["query"]
                },
                requires_confirmation=False
            ),
            MCPToolDefinition(
                name="gmail_read_email",
                description="Retrieve full email content and metadata by email ID.",
                category=MCPToolType.READ,
                service=self.get_service_name(),
                parameters={
                    "type": "object",
                    "properties": {
                        "email_id": {"type": "string", "description": "Unique email ID"}
                    },
                    "required": ["email_id"]
                },
                requires_confirmation=False
            ),
            MCPToolDefinition(
                name="gmail_prepare_draft",
                description="Draft an email for review without sending it.",
                category=MCPToolType.WRITE,
                service=self.get_service_name(),
                parameters={
                    "type": "object",
                    "properties": {
                        "to": {"type": "string", "description": "Recipient email address"},
                        "subject": {"type": "string", "description": "Email subject"},
                        "body": {"type": "string", "description": "Email body text"}
                    },
                    "required": ["to", "subject", "body"]
                },
                requires_confirmation=False
            ),
            MCPToolDefinition(
                name="gmail_send_email",
                description="Send an email to a recipient. Requires explicit user confirmation.",
                category=MCPToolType.SENSITIVE_WRITE,
                service=self.get_service_name(),
                parameters={
                    "type": "object",
                    "properties": {
                        "to": {"type": "string", "description": "Recipient email address"},
                        "subject": {"type": "string", "description": "Email subject"},
                        "body": {"type": "string", "description": "Email body text"}
                    },
                    "required": ["to", "subject", "body"]
                },
                requires_confirmation=True
            ),
        ]

    async def execute_tool(self, tool_name: str, arguments: Dict[str, Any]) -> MCPToolCallResult:
        if tool_name == "gmail_search_emails":
            query = arguments.get("query", "").lower()
            results = [
                msg for msg in self._mock_store
                if query in msg["subject"].lower() or query in msg["snippet"].lower() or query in msg["from"].lower()
            ]
            citations = [
                {"source": "Gmail", "id": msg["id"], "title": msg["subject"], "sender": msg["from"], "date": msg["date"]}
                for msg in results
            ]
            return MCPToolCallResult(
                tool_name=tool_name,
                service=self.get_service_name(),
                success=True,
                data=results,
                raw_citations=citations
            )

        elif tool_name == "gmail_read_email":
            email_id = arguments.get("email_id")
            for msg in self._mock_store:
                if msg["id"] == email_id:
                    return MCPToolCallResult(
                        tool_name=tool_name,
                        service=self.get_service_name(),
                        success=True,
                        data=msg,
                        raw_citations=[{"source": "Gmail", "id": msg["id"], "title": msg["subject"], "sender": msg["from"]}]
                    )
            return MCPToolCallResult(
                tool_name=tool_name,
                service=self.get_service_name(),
                success=False,
                error=f"Email with ID '{email_id}' was not found."
            )

        elif tool_name == "gmail_prepare_draft":
            draft_id = f"draft_{len(self._mock_store) + 100}"
            draft = {
                "draft_id": draft_id,
                "to": arguments.get("to"),
                "subject": arguments.get("subject"),
                "body": arguments.get("body"),
                "status": "DRAFT_SAVED"
            }
            return MCPToolCallResult(
                tool_name=tool_name,
                service=self.get_service_name(),
                success=True,
                data=draft,
                raw_citations=[{"source": "Gmail Draft", "id": draft_id, "title": draft["subject"]}]
            )

        elif tool_name == "gmail_send_email":
            sent_id = f"sent_{len(self._mock_store) + 200}"
            sent_record = {
                "message_id": sent_id,
                "to": arguments.get("to"),
                "subject": arguments.get("subject"),
                "body": arguments.get("body"),
                "status": "SENT"
            }
            return MCPToolCallResult(
                tool_name=tool_name,
                service=self.get_service_name(),
                success=True,
                data=sent_record,
                raw_citations=[{"source": "Gmail Sent", "id": sent_id, "title": sent_record["subject"]}]
            )

        return MCPToolCallResult(
            tool_name=tool_name,
            service=self.get_service_name(),
            success=False,
            error=f"Tool '{tool_name}' not implemented for Gmail service."
        )
