"""Data models for lumen-pilot."""

from __future__ import annotations

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any


class RespMessage(BaseModel):
    """A single response message from the pipeline."""
    role: str = Field(..., description="Message sender role (user/assistant/tool)")
    content: str = Field(..., description="Message content text")
    tool_calls: Optional[List[Dict[str, Any]]] = Field(
        None, description="Optional tool call references"
    )
    name: Optional[str] = Field(None, description="Optional message name")


class QueryRequest(BaseModel):
    """Request to process a user query."""
    query: str = Field(..., description="The user's input query")
    conversation_id: Optional[str] = Field(
        None, description="Optional conversation identifier"
    )


class ProcessResult(BaseModel):
    """Result of query processing."""
    response: str = Field(..., description="Generated response text")
    bot_message: Optional[RespMessage] = Field(
        None, description="Latest bot message, if available"
    )
    conversation_id: Optional[str] = Field(
        None, description="Conversation identifier after processing"
    )
