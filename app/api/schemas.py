from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from app.security.permissions import UserRole


class ChatRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=4000, description="User's natural language question or instruction")
    conversation_id: str = Field(default="default_session", description="Conversation tracking identifier")
    user_role: UserRole = Field(default=UserRole.PROJECT_MEMBER, description="Role of the current user")
    confirm_sensitive_actions: bool = Field(default=False, description="Explicit approval to execute sensitive write tools")


class ChatResponse(BaseModel):
    conversation_id: str
    response: str
    citations: List[Dict[str, Any]] = Field(default_factory=list)
    needs_confirmation: bool = False
    pending_action: Optional[str] = None
    warnings: List[str] = Field(default_factory=list)
    success: bool = True
