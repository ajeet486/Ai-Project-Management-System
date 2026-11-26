from enum import Enum
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


class MCPToolType(str, Enum):
    READ = "read"
    WRITE = "write"
    SENSITIVE_WRITE = "sensitive_write"


class MCPToolParameter(BaseModel):
    name: str
    type: str
    description: str
    required: bool = True
    default: Optional[Any] = None


class MCPToolDefinition(BaseModel):
    """
    Standardized tool definition conforming to Model Context Protocol (MCP).
    Includes explicit security classification and metadata.
    """
    name: str = Field(..., description="Unique tool identifier, e.g. 'gmail_search_emails'")
    description: str = Field(..., description="Description of the tool purpose and expected behavior")
    category: MCPToolType = Field(default=MCPToolType.READ, description="Read/Write/Sensitive Write permission category")
    service: str = Field(..., description="External service provider: 'gmail', 'notion', 'jira'")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="JSON Schema parameter specifications")
    requires_confirmation: bool = Field(default=False, description="Whether human-in-the-loop confirmation is required before execution")

    def to_openai_schema(self) -> Dict[str, Any]:
        """Converts MCP tool specification into an OpenAI/Groq function calling schema."""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters
            }
        }


class MCPToolCallResult(BaseModel):
    """
    Standardized result structure returned by MCP tool execution.
    """
    tool_name: str
    service: str
    success: bool
    data: Any = None
    error: Optional[str] = None
    raw_citations: List[Dict[str, Any]] = Field(default_factory=list, description="Extracted references and metadata for citations")
