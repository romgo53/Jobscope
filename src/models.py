from typing import Any

from pydantic import BaseModel


class ToolCall(BaseModel):
    id: str
    name: str
    args: dict | None


class ToolResult(BaseModel):
    call_id: str
    content: Any
    is_error: bool = False


class ModelResponse(BaseModel):
    text: str
    stop_reason: str
    tool_calls: list[ToolCall] = []
    input_tokens: int
    output_tokens: int
    latency_ms: float = 0.0
    provider: str
    model: str
    assistant_message: list[Any]
    cost_usd: float | None = None
    parsed: BaseModel | Any = (
        None  # the validated output_schema instance, if one was asked for
    )
