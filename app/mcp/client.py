from abc import ABC, abstractmethod
from typing import Dict, Any, List
from app.mcp.tool_registry import MCPToolDefinition, MCPToolCallResult


class BaseMCPClient(ABC):
    """
    Abstract Base Class for external application MCP clients.
    All integration clients (Gmail, Notion, Jira) derive from this interface.
    """

    @abstractmethod
    def get_service_name(self) -> str:
        """Returns the unique name of the integrated service."""
        pass

    @abstractmethod
    def get_tools(self) -> List[MCPToolDefinition]:
        """Returns the list of MCP tool definitions provided by this client."""
        pass

    @abstractmethod
    async def execute_tool(self, tool_name: str, arguments: Dict[str, Any]) -> MCPToolCallResult:
        """
        Executes a named MCP tool with validated arguments.
        Must handle errors gracefully and return structured MCPToolCallResult.
        """
        pass
