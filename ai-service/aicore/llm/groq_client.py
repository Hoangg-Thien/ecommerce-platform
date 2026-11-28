import asyncio
import json

import httpx

from aicore.errors import ProviderError, ProviderRateLimit, ProviderTimeout
from aicore.llm.base import LLMClient, LLMResponse, Message, ToolCall, ToolSpec, Usage
from aicore.llm.provider_budget import ProviderBudget

MODEL = "openai/gpt-oss-20b"
BASE_URL = "https://api.groq.com/openai/v1"


def encode_call(call: ToolCall) -> dict:
    return {"id": call.id, "type": "function",
            "function": {"name": call.name, "arguments": json.dumps(call.arguments, ensure_ascii=False)}}


def encode_message(message: Message) -> dict:
    payload = {"role": message.role, "content": message.content}
    if message.tool_calls:
        payload["tool_calls"] = [encode_call(call) for call in message.tool_calls]
        if not message.content:
            payload["content"] = None
    if message.tool_call_id:
        payload["tool_call_id"] = message.tool_call_id
    return payload


def reject_constant(value: str) -> None:
    raise ValueError("Invalid JSON numeric constant")


def decode_completion(payload: dict, allowed_tools: set[str]) -> LLMResponse:
    try:
        choice = payload["choices"][0]
        message = choice["message"]
        reason = choice["finish_reason"]
        if reason not in {"tool_calls", "stop"}:
            raise ProviderError("Groq returned an unusable finish reason")
        if message["role"] != "assistant":
            raise ValueError
        content = message.get("content")
        if content is not None and not isinstance(content, str):
            raise ValueError
        items = message.get("tool_calls")
        if items is None:
            items = []
        if not isinstance(items, list) or len(items) > 8 or bool(items) != (reason == "tool_calls"):
            raise ValueError
        calls = []
        ids = set()
        for item in items:
            function = item["function"]
            name, raw, call_id = function["name"], function["arguments"], item["id"]
            if (item["type"] != "function" or name not in allowed_tools or not isinstance(call_id, str)
                    or not call_id or len(call_id) > 128 or call_id in ids
                    or not isinstance(raw, str) or len(raw) > 8000):
                raise ValueError
            arguments = json.loads(raw, parse_constant=reject_constant)
            if not isinstance(arguments, dict):
                raise TypeError
            ids.add(call_id)
            calls.append(ToolCall(call_id, name, arguments))
        if not calls and not (content and content.strip()):
            raise ValueError
        usage = payload.get("usage") or {}
        tokens = (usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0))
        if any(type(count) is not int or count < 0 for count in tokens):
            raise ValueError
        return LLMResponse(content or "", tuple(calls), Usage(*tokens), "tool_use" if calls else "end")
    except (AttributeError, IndexError, KeyError, TypeError, ValueError, RecursionError):
        raise ProviderError("Malformed Groq chat completion") from None


class GroqClient(LLMClient):
    def __init__(self, http: httpx.AsyncClient, api_key: str, budget: ProviderBudget | None = None):
        self._http = http
        self._key = api_key
        self._budget = budget or ProviderBudget()

    async def complete(self, messages: list[Message], tools: list[ToolSpec] | None = None,
                       *, max_tokens: int, timeout_s: float, tool_choice: str | None = None) -> LLMResponse:
        payload = {
            "model": MODEL,
            "messages": [encode_message(message) for message in messages],
            "reasoning_effort": "low",
            "include_reasoning": False,
            "max_completion_tokens": max_tokens,
        }
        if tools:
            payload["tools"] = [
                {"type": "function", "function": {"name": tool.name, "description": tool.description,
                                                  "parameters": tool.parameters}}
                for tool in tools
            ]
            payload["tool_choice"] = ({"type": "function", "function": {"name": tool_choice}}
                                      if tool_choice else "auto")
        body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode()
        reservation = self._budget.reserve(len(body) // 3 + max_tokens)
        try:
            async with asyncio.timeout(timeout_s):
                response = await self._http.post(
                    "chat/completions", content=body, timeout=timeout_s,
                    headers={"Authorization": f"Bearer {self._key}", "Content-Type": "application/json"},
                )
        except (TimeoutError, httpx.TimeoutException):
            raise ProviderTimeout("Groq timeout") from None
        except httpx.HTTPError:
            raise ProviderError("Groq connection failed") from None
        delay = self._budget.observe(response.headers, throttled=response.status_code == 429)
        if response.status_code == 429:
            raise ProviderRateLimit(delay)
        if not response.is_success:
            raise ProviderError(f"Groq HTTP {response.status_code}")
        try:
            result = decode_completion(response.json(), {tool.name for tool in tools or ()})
        except (ValueError, RecursionError):
            raise ProviderError("Malformed Groq JSON") from None
        actual = result.usage.input_tokens + result.usage.output_tokens
        if actual:
            reservation.tokens = actual
        return result
