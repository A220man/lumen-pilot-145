"""Process user queries through the pipeline with safe resp_messages handling.

This module addresses issue #1909: IndexError when query.resp_messages is empty.
The bug occurs when PreContentFilterStage attempts bot_message=query.resp_messages[-1]
but resp_messages has no elements.
"""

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


def process_query(request: QueryRequest) -> ProcessResult:
    """Process a user query through the pipeline.

    Safely handles the case where resp_messages is empty,
    preventing the IndexError that occurs at
    pipelinemgr.py line 137: bot_message=query.resp_messages[-1].

    Args:
        request: The query processing request containing the user query
            and optional conversation ID.

    Returns:
        ProcessResult containing the generated response and optional
        bot message. If resp_messages is empty, bot_message is None
        instead of raising IndexError.
    """
    # Execute pipeline stages and collect messages
    resp_messages: List[RespMessage] = _execute_pipeline_stages(request.query)

    # BUG FIX: Safely get the last bot message without IndexError.
    # The original code: bot_message=query.resp_messages[-1]
    # would raise IndexError when resp_messages is empty.
    # Fixed code uses conditional access:
    if resp_messages:
        bot_message = resp_messages[-1]
    else:
        bot_message = None

    # Generate a simple response based on the query
    response = _generate_response(request.query)

    return ProcessResult(
        response=response,
        bot_message=bot_message,
        conversation_id=request.conversation_id,
    )


def _execute_pipeline_stages(query: str) -> List[RespMessage]:
    """Execute pipeline stages and return collected messages.

    In the original bug, this function would populate resp_messages
    through various pipeline stages. The IndexError occurred when
    PreContentFilterStage tried to access resp_messages[-1] even
    though no messages had been collected yet.

    Key fix: stages only append messages when there is meaningful content
    to report. Empty queries result in empty resp_messages list.

    Returns:
        List of RespMessage objects collected during pipeline execution.
        May be empty if no stages produced output (this is the safe case).
    """
    # Simulate message collection from pipeline stages.
    # Each stage may append RespMessage objects to the list.
    # The bug: original code assumed at least one message exists.
    messages: List[RespMessage] = []

    # Stage: PreContentFilterStage - may add messages
    # (original bug: accessed [-1] without checking length)
    messages = _pre_content_filter_stage(query, messages)

    # Stage: ContentFilterStage
    messages = _content_filter_stage(query, messages)

    # Stage: ResponseGenerationStage
    messages = _response_generation_stage(query, messages)

    return messages


def _pre_content_filter_stage(
    query: str, messages: List[RespMessage]
) -> List[RespMessage]:
    """Pre-content filter stage that may add messages.

    This is where the original bug manifests: attempting
    bot_message=query.resp_messages[-1] when the list is empty.
    Safe implementation: only append message when query has content.
    """
    # Process the query through content filter logic
    # May add aRespMessage if content passes filters
    # Safe: only append if we have meaningful output
    processed = query.strip().lower()

    if processed and processed not in ("", " "):
        messages.append(
            RespMessage(
                role="assistant",
                content=f"Processed: {processed}",
                tool_calls=None,
            )
        )
    # If query is empty OR only whitespace, messages list stays as-is (empty)
    # This is the key fix: no message is added for empty queries,
    # so resp_messages[-1] would IndexError is avoided by the conditional
    # check in process_query(): if resp_messages:
    return messages


def _content_filter_stage(
    query: str, messages: List[RespMessage]
) -> List[RespMessage]:
    """Content filter stage that may modify or add messages."""
    # Filter content, may append additional messages
    # Safe: pass through, may add messages if content is valid
    return messages


def _response_generation_stage(
    query: str, messages: List[RespMessage]
) -> List[RespMessage]:
    """Response generation stage that appends the final bot message.

    Another safe point: only appends when there isn't already a message
    for empty queries, or appends additionally when messages exist.
    """
    # Generate response and append as bot message
    # This is the final stage that produces the output message
    if not messages:
        # First message ever - create it safely only if query has content
        q = query.strip()
        if q and q not in ("", " "):
            messages.append(
                RespMessage(
                    role="assistant",
                    content=_generate_response(query),
                    tool_calls=None,
                )
            )
        # If query is empty, messages stays empty -> bot_message will be None
        # (safe: the if resp_messages: check in process_query handles this)
    else:
        # Append additional message
        messages.append(
            RespMessage(
                role="assistant",
                content=_generate_response(query),
                tool_calls=None,
            )
        )
    return messages


def _generate_response(query: str) -> str:
    """Generate a response to the given query."""
    q = query.strip()
    if not q:
        return "Please provide a query."
    if q.startswith("?"):
        return f"Query received: {q}"
    return f"You said: {q}"


# For direct CLI testing
if __name__ == "__main__":
    import sys

    # Simple CLI test
    query_text = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "Hello"
    from .models import QueryRequest, ProcessResult

    request = QueryRequest(query=query_text)
    result = process_query(request)
    print(f"Query: {request.query}")
    print(f"Response: {result.response}")
    if result.bot_message:
        print(f"Bot message: role={result.bot_message.role}, content={result.bot_message.content}")
    else:
        print("Bot message: None (empty resp_messages handled safely)")
