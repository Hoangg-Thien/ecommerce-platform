import asyncio
import json

import httpx
import pytest
from aicore.errors import ProviderError, ProviderRateLimit, ProviderTimeout
from aicore.llm.base import Message, ToolCall, ToolSpec
from aicore.llm.groq_client import GroqClient


def choice(reason="stop", **message):
    return {"choices": [{"finish_reason": reason, "message": {"role": "assistant", **message}}],
            "usage": {"prompt_tokens": 15, "completion_tokens": 30}}


def call(id, arguments):
    return {"type": "function", "id": id, "function": {"name": "lookup", "arguments": arguments}}


async def test_chat_roles_tools_ids_usage_and_multiple_calls():
    def provider(request):
        assert request.url == "https://api.groq.com/openai/v1/chat/completions"
        assert request.headers["authorization"] == "Bearer mock-key"
        payload = json.loads(request.content)
        assert payload["model"] == "openai/gpt-oss-20b"
        assert payload["reasoning_effort"] == "low" and payload["max_completion_tokens"] == 650
        assert [m["role"] for m in payload["messages"]] == ["system", "user", "assistant", "tool"]
        assert payload["messages"][-1]["tool_call_id"] == "first"
        assert payload["messages"][2]["tool_calls"] == [call("first", '{"key": "one"}')]
        assert payload["tools"][0]["function"]["parameters"] == {"type": "object"}
        return httpx.Response(200, json=choice("tool_calls", content=None, tool_calls=[
            call("second", '{"key": "two"}'), call("third", '{"key": "three"}'),
        ]))

    async with httpx.AsyncClient(base_url="https://api.groq.com/openai/v1/", transport=httpx.MockTransport(provider)) as http:
        llm = GroqClient(http, "mock-key")
        result = await llm.complete([
            Message("system", "Fixture"), Message("user", "Find it"),
            Message("assistant", tool_calls=(ToolCall("first", "lookup", {"key": "one"}),)),
            Message("tool", "found one", tool_call_id="first"),
        ], [ToolSpec("lookup", "Find item", {"type": "object"})], max_tokens=650, timeout_s=1)
    assert result.stop_reason == "tool_use"
    assert [(item.id, item.arguments["key"]) for item in result.tool_calls] == [("second", "two"), ("third", "three")]
    assert (result.usage.input_tokens, result.usage.output_tokens) == (15, 30)


@pytest.mark.parametrize("status", [400, 401, 403, 404, 500, 503])
async def test_http_errors_do_not_surface_provider_body(status):
    async with httpx.AsyncClient(base_url="https://api.groq.com/openai/v1/",
                                 transport=httpx.MockTransport(lambda _: httpx.Response(status, text="private input"))) as http:
        with pytest.raises(ProviderError, match=str(status)) as error:
            await GroqClient(http, "mock-key").complete([], max_tokens=128, timeout_s=1)
        assert "private input" not in str(error.value)


async def test_provider_429_cools_down_without_retries():
    requests = []
    def provider(request):
        requests.append(request)
        return httpx.Response(429, headers={"retry-after": "25"})

    async with httpx.AsyncClient(base_url="https://api.groq.com/openai/v1/", transport=httpx.MockTransport(provider)) as http:
        llm = GroqClient(http, "mock-key")
        for _ in range(2):
            with pytest.raises(ProviderRateLimit) as exc:
                await llm.complete([], max_tokens=128, timeout_s=1)
            assert 24 <= exc.value.retry_after <= 25
    assert len(requests) == 1


@pytest.mark.parametrize("payload", [{}, choice("length", content="truncated"), choice("tool_calls", tool_calls=[
    call("bad", "[1,2]")]), choice("tool_calls", tool_calls=[call("same", "{}"), call("same", "{}")])])
async def test_malformed_or_unusable_groq_response(payload):
    async with httpx.AsyncClient(base_url="https://api.groq.com/openai/v1/",
                                 transport=httpx.MockTransport(lambda _: httpx.Response(200, json=payload))) as http:
        with pytest.raises(ProviderError):
            await GroqClient(http, "mock-key").complete([], max_tokens=128, timeout_s=1)


async def test_groq_timeout_cancels_http_operation():
    cancelled = asyncio.Event()
    async def provider(_):
        try:
            await asyncio.sleep(10)
        finally:
            cancelled.set()

    async with httpx.AsyncClient(base_url="https://api.groq.com/openai/v1/", transport=httpx.MockTransport(provider)) as http:
        with pytest.raises(ProviderTimeout):
            await GroqClient(http, "mock-key").complete([], max_tokens=128, timeout_s=.01)
    assert cancelled.is_set()
