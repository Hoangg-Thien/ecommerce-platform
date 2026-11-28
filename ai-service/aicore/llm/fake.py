import asyncio

from .base import LLMClient, LLMResponse, Message, ToolSpec


class FakeLLMClient(LLMClient):
    """Trả lần lượt các response soạn sẵn (hoặc ném exception) để test không cần mạng."""

    def __init__(self, responses: list[LLMResponse | Exception], *, delay_s: float = 0):
        self._responses = list(responses)
        self._delay_s = delay_s
        self.calls: list[tuple[list[Message], list[ToolSpec] | None]] = []

    async def complete(self, messages, tools=None, *, max_tokens, timeout_s, tool_choice=None):
        self.calls.append((list(messages), tools))
        if self._delay_s:
            await asyncio.sleep(self._delay_s)
        if not self._responses:
            raise AssertionError("FakeLLMClient: hết response soạn sẵn")
        response = self._responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response
