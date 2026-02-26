"""Unit tests for LLMClient. Uses respx to mock httpx."""
import pytest
import respx
from httpx import Response

from src.exceptions import LLMError, LLMTimeoutError
from src.services.llm_client import LLMClient


def _json_content(text: str) -> dict:
    return {"content": [{"type": "text", "text": text}]}


@pytest.fixture
def llm_client() -> LLMClient:
    return LLMClient()


@respx.mock
def test_successful_completion(llm_client: LLMClient) -> None:
    """Successful POST returns parsed response text from content[0].text."""
    respx.post("https://api.anthropic.com/v1/messages").mock(
        return_value=Response(200, json=_json_content("Hello, world."))
    )
    result = llm_client.chat_completion("You are helpful.", "Say hello.")
    assert result == "Hello, world."


@respx.mock
def test_timeout_retries_once(llm_client: LLMClient) -> None:
    """On timeout, client retries once; if second succeeds, returns result."""
    import httpx

    call_count = 0

    def side_effect(request):
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            raise httpx.TimeoutException("timeout")
        return Response(200, json=_json_content("After retry"))

    respx.post("https://api.anthropic.com/v1/messages").mock(side_effect=side_effect)
    result = llm_client.chat_completion("Sys", "User")
    assert result == "After retry"
    assert call_count == 2


@respx.mock
def test_timeout_after_retry_raises(llm_client: LLMClient) -> None:
    """If both attempt and retry timeout, raises LLMTimeoutError."""
    import httpx

    respx.post("https://api.anthropic.com/v1/messages").mock(
        side_effect=httpx.TimeoutException("timeout")
    )
    with pytest.raises(LLMTimeoutError):
        llm_client.chat_completion("Sys", "User")


@respx.mock
def test_server_error_retries(llm_client: LLMClient) -> None:
    """On 5xx, retry once; if second succeeds, returns result."""
    respx.post("https://api.anthropic.com/v1/messages").mock(
        side_effect=[
            Response(503, text="Service Unavailable"),
            Response(200, json=_json_content("Recovered")),
        ]
    )
    result = llm_client.chat_completion("Sys", "User")
    assert result == "Recovered"


@respx.mock
def test_server_error_after_retry_raises(llm_client: LLMClient) -> None:
    """If both attempts return 5xx, raises LLMError."""
    respx.post("https://api.anthropic.com/v1/messages").mock(
        return_value=Response(503, text="Unavailable")
    )
    with pytest.raises(LLMError):
        llm_client.chat_completion("Sys", "User")


def test_estimate_tokens(llm_client: LLMClient) -> None:
    """estimate_tokens returns len(text) // 4."""
    assert llm_client.estimate_tokens("") == 0
    assert llm_client.estimate_tokens("1234") == 1
    assert llm_client.estimate_tokens("x" * 40) == 10


@respx.mock
def test_response_format_json_prepends_instruction(llm_client: LLMClient) -> None:
    """When response_format='json', user message is prefixed with JSON instruction."""
    respx.post("https://api.anthropic.com/v1/messages").mock(
        return_value=Response(200, json=_json_content('{"key": "value"}'))
    )
    result = llm_client.chat_completion(
        "Sys", "Return a JSON object.", response_format="json"
    )
    assert result == '{"key": "value"}'
    # Request body should contain the prepended instruction
    req = respx.calls.last.request
    import json as _json
    body = _json.loads(req.content)
    user_content = body["messages"][0]["content"]
    assert "Respond ONLY with valid JSON" in user_content
