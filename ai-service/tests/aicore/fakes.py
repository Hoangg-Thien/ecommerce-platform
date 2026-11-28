from aicore.tools.base import Tool
from pydantic import BaseModel, ConfigDict


class EchoInput(BaseModel):
    model_config = ConfigDict(extra="forbid")  # LLM bịa thêm tham số → báo lỗi

    text: str


class EchoTool(Tool[EchoInput, dict]):
    name = "echo"
    description = "Trả lại chuỗi text"
    Input = EchoInput

    async def run(self, args, ctx):
        return {"echo": args.text, "user_id": ctx.user_id}

