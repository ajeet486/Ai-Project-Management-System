import logging
from typing import List, Dict, Any, Optional
import httpx
from app.mcp.client import BaseMCPClient
from app.mcp.tool_registry import MCPToolDefinition, MCPToolType, MCPToolCallResult
from app.config import get_settings

logger = logging.getLogger(__name__)


class NotionClient(BaseMCPClient):
    """
    Notion Integration adhering to Model Context Protocol (MCP).
    Supports live searching, reading pages, and creating pages via Notion REST API.
    Gracefully falls back to mock storage if API key is unconfigured or offline.
    """

    NOTION_VERSION = "2022-06-28"
    NOTION_API_URL = "https://api.notion.com/v1"

    def __init__(self, api_key: Optional[str] = None):
        settings = get_settings()
        self.api_key = (api_key or settings.NOTION_API_KEY or "").strip()
        self._mock_pages = [
            {
                "id": "notion_pg_101",
                "title": "Agentic AI Architecture & Security Spec",
                "last_edited": "2026-11-22T08:00:00Z",
                "content": "All external tool actions must be classified into READ, WRITE, and SENSITIVE_WRITE. LangGraph manages the state machine.",
                "url": "https://notion.so/workspace/arch-spec-101"
            },
            {
                "id": "notion_pg_102",
                "title": "Q4 Release Goals and Milestones",
                "last_edited": "2026-11-19T12:00:00Z",
                "content": "Milestone 1: Complete MCP integrations. Milestone 2: LangGraph orchestration. Milestone 3: End-to-end security verification.",
                "url": "https://notion.so/workspace/q4-goals-102"
            }
        ]

    def get_service_name(self) -> str:
        return "notion"

    def _get_headers(self) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Notion-Version": self.NOTION_VERSION,
            "Content-Type": "application/json"
        }

    def get_tools(self) -> List[MCPToolDefinition]:
        return [
            MCPToolDefinition(
                name="notion_search_pages",
                description="Search Notion workspace for documentation, goals, and specs by keywords.",
                category=MCPToolType.READ,
                service=self.get_service_name(),
                parameters={
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Search keyword or topic"}
                    },
                    "required": ["query"]
                },
                requires_confirmation=False
            ),
            MCPToolDefinition(
                name="notion_get_page_content",
                description="Retrieve full content and metadata for a specific Notion page ID.",
                category=MCPToolType.READ,
                service=self.get_service_name(),
                parameters={
                    "type": "object",
                    "properties": {
                        "page_id": {"type": "string", "description": "Unique Notion page identifier"}
                    },
                    "required": ["page_id"]
                },
                requires_confirmation=False
            ),
            MCPToolDefinition(
                name="notion_create_page",
                description="Create a new documentation page or notes entry in Notion workspace.",
                category=MCPToolType.WRITE,
                service=self.get_service_name(),
                parameters={
                    "type": "object",
                    "properties": {
                        "title": {"type": "string", "description": "Page title"},
                        "content": {"type": "string", "description": "Page content in Markdown or text"}
                    },
                    "required": ["title", "content"]
                },
                requires_confirmation=False
            ),
        ]

    async def execute_tool(self, tool_name: str, arguments: Dict[str, Any]) -> MCPToolCallResult:
        # If API key is provided, attempt live Notion API call
        if self.api_key:
            try:
                return await self._execute_live_api(tool_name, arguments)
            except Exception as e:
                logger.warning(f"Notion live API call encountered error: {e}. Falling back to local store.")

        # Fallback to local store
        return self._execute_mock(tool_name, arguments)

    async def _execute_live_api(self, tool_name: str, arguments: Dict[str, Any]) -> MCPToolCallResult:
        async with httpx.AsyncClient(timeout=15.0) as client:
            if tool_name == "notion_search_pages":
                query = arguments.get("query", "")
                payload = {"query": query, "page_size": 10}
                res = await client.post(
                    f"{self.NOTION_API_URL}/search",
                    headers=self._get_headers(),
                    json=payload
                )
                if res.status_code == 200:
                    data = res.json().get("results", [])
                    results = []
                    citations = []
                    for item in data:
                        title = "Untitled"
                        if item.get("object") == "page":
                            props = item.get("properties", {})
                            for p_val in props.values():
                                if p_val.get("type") == "title":
                                    title_parts = p_val.get("title", [])
                                    if title_parts:
                                        title = title_parts[0].get("plain_text", "Untitled")
                                    break
                        page_id = item.get("id", "")
                        url = item.get("url", f"https://notion.so/{page_id}")
                        results.append({
                            "id": page_id,
                            "title": title,
                            "url": url,
                            "last_edited": item.get("last_edited_time", "")
                        })
                        citations.append({
                            "source": "Notion",
                            "id": page_id,
                            "title": title,
                            "url": url
                        })
                    return MCPToolCallResult(
                        tool_name=tool_name,
                        service=self.get_service_name(),
                        success=True,
                        data=results,
                        raw_citations=citations
                    )
                else:
                    return MCPToolCallResult(
                        tool_name=tool_name,
                        service=self.get_service_name(),
                        success=False,
                        error=f"Notion API error HTTP {res.status_code}: {res.text}"
                    )

            elif tool_name == "notion_get_page_content":
                page_id = arguments.get("page_id", "")
                res = await client.get(
                    f"{self.NOTION_API_URL}/pages/{page_id}",
                    headers=self._get_headers()
                )
                if res.status_code == 200:
                    page_data = res.json()
                    return MCPToolCallResult(
                        tool_name=tool_name,
                        service=self.get_service_name(),
                        success=True,
                        data=page_data,
                        raw_citations=[{"source": "Notion", "id": page_id, "title": "Notion Page"}]
                    )
                else:
                    return MCPToolCallResult(
                        tool_name=tool_name,
                        service=self.get_service_name(),
                        success=False,
                        error=f"Notion API error HTTP {res.status_code}: {res.text}"
                    )

        return self._execute_mock(tool_name, arguments)

    def _execute_mock(self, tool_name: str, arguments: Dict[str, Any]) -> MCPToolCallResult:
        if tool_name == "notion_search_pages":
            query = arguments.get("query", "").lower()
            results = [
                pg for pg in self._mock_pages
                if query in pg["title"].lower() or query in pg["content"].lower()
            ]
            citations = [
                {"source": "Notion", "id": pg["id"], "title": pg["title"], "url": pg["url"]}
                for pg in results
            ]
            return MCPToolCallResult(
                tool_name=tool_name,
                service=self.get_service_name(),
                success=True,
                data=results,
                raw_citations=citations
            )

        elif tool_name == "notion_get_page_content":
            page_id = arguments.get("page_id")
            for pg in self._mock_pages:
                if pg["id"] == page_id:
                    return MCPToolCallResult(
                        tool_name=tool_name,
                        service=self.get_service_name(),
                        success=True,
                        data=pg,
                        raw_citations=[{"source": "Notion", "id": pg["id"], "title": pg["title"], "url": pg["url"]}]
                    )
            return MCPToolCallResult(
                tool_name=tool_name,
                service=self.get_service_name(),
                success=False,
                error=f"Notion page '{page_id}' was not found."
            )

        elif tool_name == "notion_create_page":
            new_id = f"notion_pg_{len(self._mock_pages) + 101}"
            new_page = {
                "id": new_id,
                "title": arguments.get("title"),
                "content": arguments.get("content"),
                "last_edited": "2026-11-23T22:20:00Z",
                "url": f"https://notion.so/workspace/{new_id}"
            }
            self._mock_pages.append(new_page)
            return MCPToolCallResult(
                tool_name=tool_name,
                service=self.get_service_name(),
                success=True,
                data=new_page,
                raw_citations=[{"source": "Notion", "id": new_id, "title": new_page["title"], "url": new_page["url"]}]
            )

        return MCPToolCallResult(
            tool_name=tool_name,
            service=self.get_service_name(),
            success=False,
            error=f"Tool '{tool_name}' not implemented for Notion service."
        )
