from typing import List, Dict, Any, Optional
from app.mcp.manager import MCPManager
from app.retrieval.evidence import EvidenceCollector, EvidenceItem


class ProjectRetriever:
    """
    Coordinates context retrieval across Gmail, Notion, and Jira.
    Ensures that only authorized read tools are invoked during the retrieval stage.
    """

    def __init__(self, mcp_manager: MCPManager):
        self.mcp_manager = mcp_manager

    async def retrieve_context(self, keywords: List[str]) -> List[EvidenceItem]:
        """
        Queries registered tools across all 3 services using extracted keywords.
        """
        collector = EvidenceCollector()
        query = " ".join(keywords)

        # 1. Search Gmail
        gmail_res = await self.mcp_manager.execute_tool("gmail_search_emails", {"query": query})
        if gmail_res.success:
            collector.add_tool_result("gmail_search_emails", "gmail", gmail_res.data, gmail_res.raw_citations)

        # 2. Search Notion
        notion_res = await self.mcp_manager.execute_tool("notion_search_pages", {"query": query})
        if notion_res.success:
            collector.add_tool_result("notion_search_pages", "notion", notion_res.data, notion_res.raw_citations)

        # 3. Search Jira
        jira_res = await self.mcp_manager.execute_tool("jira_search_issues", {"query": query})
        if jira_res.success:
            collector.add_tool_result("jira_search_issues", "jira", jira_res.data, jira_res.raw_citations)

        return collector.get_all()
