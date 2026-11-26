from enum import Enum
from typing import Set
from app.mcp.tool_registry import MCPToolType


class UserRole(str, Enum):
    VIEWER = "viewer"
    PROJECT_MEMBER = "project_member"
    PROJECT_LEAD = "project_lead"
    ADMIN = "admin"


# Role-Based Access Control matrix
ROLE_PERMISSIONS = {
    UserRole.VIEWER: {MCPToolType.READ},
    UserRole.PROJECT_MEMBER: {MCPToolType.READ, MCPToolType.WRITE},
    UserRole.PROJECT_LEAD: {MCPToolType.READ, MCPToolType.WRITE, MCPToolType.SENSITIVE_WRITE},
    UserRole.ADMIN: {MCPToolType.READ, MCPToolType.WRITE, MCPToolType.SENSITIVE_WRITE},
}


class PermissionManager:
    """
    Enforces authorization and Role-Based Access Control on MCP tool executions.
    Ensures LLM cannot bypass application-level permission checks.
    """

    @staticmethod
    def is_tool_allowed_for_role(tool_category: MCPToolType, user_role: UserRole) -> bool:
        allowed_categories: Set[MCPToolType] = ROLE_PERMISSIONS.get(user_role, set())
        return tool_category in allowed_categories

    @staticmethod
    def requires_human_approval(tool_category: MCPToolType) -> bool:
        """
        Policy: All SENSITIVE_WRITE operations require explicit human confirmation.
        """
        return tool_category == MCPToolType.SENSITIVE_WRITE
