import pytest
from aicore.context import RequestContext
from aicore.errors import ToolError
from aicore.tools.registry import ToolRegistry

from tests.aicore.fakes import EchoTool

CTX = RequestContext(request_id="r1", user_id=7)


async def test_valid_args_run():
    assert await EchoTool()({"text": "hi"}, CTX) == {"echo": "hi", "user_id": 7}


@pytest.mark.parametrize("raw", [{}, {"text": 1}, {"text": "hi", "user_id": 1}])
async def test_invalid_args_raise_tool_error(raw):
    with pytest.raises(ToolError):
        await EchoTool()(raw, CTX)


def test_spec_uses_input_schema():
    spec = EchoTool().spec()
    assert spec.parameters["required"] == ["text"]
    assert spec.parameters["additionalProperties"] is False


def test_registry_lookup():
    registry = ToolRegistry([EchoTool()])
    assert [spec.name for spec in registry.specs()] == ["echo"]
    assert isinstance(registry.get("echo"), EchoTool)


def test_registry_unknown_tool():
    with pytest.raises(ToolError):
        ToolRegistry([EchoTool()]).get("nope")


def test_registry_duplicate_name():
    with pytest.raises(ValueError):
        ToolRegistry([EchoTool(), EchoTool()])
