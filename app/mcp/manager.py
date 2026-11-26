import logging
from typing import Dict, List, Any, Optional
from app.mcp.client import BaseMCPClient
from app.mcp.tool_registry import MCPToolDefinition, MCPToolCallResult, MCPToolType

logger = logging.getLogger(__name__)


class MCPManager:
    """
    Central coordinator for registering MCP service clients, discovering authorized
    tools, and dispatching tool execution calls.
    """

    def __init__(self):
        self._clients: Dict[str, BaseMCPClient] = {}
        self._tools: Dict[str, MCPToolDefinition] = {}

    def register_client(self, client: BaseMCPClient) -> None:
        """Registers a service client and registers all its exposed tools."""
        service_name = client.get_service_name()
        self._clients[service_name] = client
        
        for tool in client.get_tools():
            self._tools[tool.name] = tool
            logger.info(f"Registered MCP tool: {tool.name} under service: {service_name}")

    def get_tool(self, tool_name: str) -> Optional[MCPToolDefinition]:
        """Lookup tool definition by name."""
        return self._tools.get(tool_name)

    def list_all_tools(self) -> List[MCPToolDefinition]:
        """Returns all registered tool definitions."""
        return list(self._tools.values())

    def get_openai_tools(self) -> List[Dict[str, Any]]:
        """Returns all tools converted to OpenAI/Groq function calling format."""
        return [tool.to_openai_schema() for tool in self._tools.values()]

    async def execute_tool(self, tool_name: str, arguments: Dict[str, Any]) -> MCPToolCallResult:
        """
        Dispatches tool execution to the appropriate client.
        """
        tool = self.get_tool(tool_name)
        if not tool:
            return MCPToolCallResult(
                tool_name=tool_name,
                service="unknown",
                success=False,
                error=f"MCP tool '{tool_name}' is not registered."
            )

        client = self._clients.get(tool.service)
        if not client:
            return MCPToolCallResult(
                tool_name=tool_name,
                service=tool.service,
                success=False,
                error=f"No active client found for service '{tool.service}'."
            )

        try:
            return await client.execute_tool(tool_name, arguments)
        except Exception as exc:
            logger.error(f"Error executing MCP tool {tool_name}: {exc}", exc_info=True)
            return MCPToolCallResult(
                tool_name=tool_name,
                service=tool.service,
                success=False,
                error=f"Execution error in tool {tool_name}: {str(exc)}"
            )
