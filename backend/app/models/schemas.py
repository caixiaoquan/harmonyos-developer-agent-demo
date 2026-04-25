"""Pydantic models for API request/response schemas."""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


class MessageType(str, Enum):
    """Message type enumeration."""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class Message(BaseModel):
    """Chat message model."""
    role: MessageType
    content: str
    timestamp: datetime = Field(default_factory=datetime.now)


class ChatRequest(BaseModel):
    """Chat request model."""
    message: str = Field(..., description="User message content")
    conversation_id: Optional[str] = Field(None, description="Conversation ID for context")
    stream: bool = Field(True, description="Whether to stream the response")


class ChatResponse(BaseModel):
    """Chat response model."""
    conversation_id: str
    message: str
    sources: Optional[List[Dict[str, Any]]] = None
    skills_used: Optional[List[str]] = None


class Conversation(BaseModel):
    """Conversation model for history."""
    id: str
    title: str
    messages: List[Message]
    created_at: datetime
    updated_at: datetime


class ConversationSummary(BaseModel):
    """Conversation summary for list display."""
    id: str
    title: str
    created_at: datetime
    updated_at: datetime
    message_count: int


class SkillInfo(BaseModel):
    """Skill information model."""
    name: str
    description: str
    enabled: bool = True


class KnowledgeUploadResponse(BaseModel):
    """Response for knowledge upload."""
    filename: str
    chunks: int
    status: str
    message: str
