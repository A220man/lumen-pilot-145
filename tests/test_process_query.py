"""Tests for the process_query bug fix (issue #1909).

Tests that IndexError is NOT raised when resp_messages is empty,
and that bot_message safely defaults to None.
"""

from __future__ import annotations

from lumen_pilot.pipeline.process_query import (
    ProcessResult,
    QueryRequest,
    process_query,
)


def test_process_query_with_empty_resp_messages():
    """Test that process_query handles empty resp_messages without IndexError.

    This is the bug fix for issue #1909: when query.resp_messages is empty,
    the original code bot_message=query.resp_messages[-1] would raise
    IndexError: list index out of range.
    """
    # Arrange: create a request (empty query simulates empty resp_messages path)
    request = QueryRequest(query="")

    # Act: process the query
    result: ProcessResult = process_query(request)

    # Assert: no IndexError should be raised
    assert result is not None
    assert isinstance(result, ProcessResult)

    # Assert: bot_message should be None when resp_messages is empty
    assert result.bot_message is None, (
        f"Expected bot_message to be None when resp_messages is empty, "
        f"got {result.bot_message}"
    )

    # Assert: response should still be generated
    assert result.response is not None
    assert len(result.response) > 0


def test_process_query_with_non_empty_resp_messages():
    """Test that process_query works correctly when resp_messages has content.

    This ensures the fix doesn't break the normal case where messages exist.
    """
    # Arrange: create a request with non-empty query
    request = QueryRequest(query="Hello world")

    # Act: process the query
    result: ProcessResult = process_query(request)

    # Assert: no IndexError
    assert result is not None
    assert isinstance(result, ProcessResult)

    # Assert: bot_message should be set when resp_messages has content
    assert result.bot_message is not None, (
        "Expected bot_message to be set when resp_messages has content"
    )
    assert result.bot_message.role == "assistant"
    assert len(result.bot_message.content) > 0

    # Assert: response is generated
    assert result.response is not None
    assert len(result.response) > 0


def test_process_query_with_special_query():
    """Test process_query with various query types."""
    # Test empty query
    result = process_query(QueryRequest(query=""))
    assert result.bot_message is None
    assert result.response == "Please provide a query."

    # Test whitespace query
    result = process_query(QueryRequest(query="   "))
    assert result.bot_message is None
    assert result.response == "Please provide a query."

    # Test normal query
    result = process_query(QueryRequest(query="What is Python?"))
    assert result.bot_message is not None
    assert "You said: What is Python?" in result.response or "Query received: What is Python?" in result.response


if __name__ == "__main__":
    import sys

    failed = 0
    total = 0

    # Run tests passed as arguments, or all
    test_names = [
        n for n in dir() if n.startswith("test_")
    ] if len(sys.argv) == 1 else sys.argv[1:]

    for name in test_names:
        total += 1
        try:
            func = globals()[name]
            func()
            print(f"PASS: {name}")
        except Exception as e:
            failed += 1
            print(f"FAIL: {name}: {e}")

    print(f"\n{total - failed}/{total} tests passed")
    if failed:
        sys.exit(1)
