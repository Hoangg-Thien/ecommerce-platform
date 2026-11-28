from collections.abc import Iterable

from ..errors import ToolError
from ..llm.base import ToolSpec
from .base import Tool


class ToolRegistry:
    """Quản lý các tool, cung cấp spec và tìm tool theo tên.

    - specs(): trả về danh sách spec của các tool, dùng để gửi cho LLM
    - get(name): tìm tool theo tên, ném ToolError nếu không tìm thấy
    """
    def __init__(self, tools: Iterable[Tool]):
        self._tools: dict[str, Tool] = {}
        for tool in tools:
            if tool.name in self._tools:
                raise ValueError(f"Duplicate tool: {tool.name}")
            self._tools[tool.name] = tool

    def specs(self) -> list[ToolSpec]:
        return [tool.spec() for tool in self._tools.values()]

    def get(self, name: str) -> Tool:
        try:
            return self._tools[name]
        except KeyError:
            raise ToolError(f"There isn't tool's name{name!r}") from None