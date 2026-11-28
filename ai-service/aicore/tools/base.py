from abc import ABC, abstractmethod
from typing import Any, ClassVar

from pydantic import BaseModel, ValidationError

from ..context import RequestContext
from ..errors import ToolError
from ..llm.base import ToolSpec


class Tool[InT: BaseModel, OutT](ABC):
    """Template Method: __call__() validate parameter, gọi _run() và validate kết quả trả về.
    InT: kiểu dữ liệu của input, kế thừa BaseModel
    OutT: kiểu dữ liệu của output, kế thừa BaseModel

    - name: tên tool, dùng để gửi cho LLM
    - description: mô tả tool, dùng để gửi cho LLM
    - Input: kiểu dữ liệu của input, kế thừa BaseModel
    - read_only: mặc định True; tool ghi dữ liệu đặt False và agent sẽ từ chối khi LLM gọi

    - spec(): trả về mô tả tool gửi cho LLM
    - __call__(raw_args, context): validate raw_args, gọi _run() và validate kết quả trả về
    - run(args, context): gọi tool với args đã được validate
    """
    name: ClassVar[str]  # tên tool, dùng để gửi cho LLM
    description: ClassVar[str]  # mô tả tool, dùng để gửi cho LLM
    Input: ClassVar[type[BaseModel]]  # kiểu dữ liệu của input, kế thừa BaseModel
    read_only: ClassVar[bool] = True  # False = tool ghi dữ liệu; agent từ chối khi LLM gọi (AI chỉ đọc)

    def spec(self) -> ToolSpec:
        """Trả về mô tả tool gửi cho LLM."""
        return ToolSpec(
            name=self.name,
            description=self.description,
            parameters=self.Input.model_json_schema(),
        )

    async def __call__(self, raw_args: dict[str, Any], context: RequestContext) -> OutT:
        """Validate raw_args, gọi _run() và validate kết quả trả về."""
        try:
            args = self.Input.model_validate(raw_args)
        except ValidationError as exc:
            detail = exc.errors(include_url=False, include_context=False, include_input=False)
            raise ToolError(f"{self.name}: parameter invalid: {detail}") from exc
        return await self.run(args, context)

    @abstractmethod
    async def run(self, args: InT, context: RequestContext) -> OutT: ...
