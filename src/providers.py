from abc import ABC, abstractmethod

from anthropic import Anthropic

from src.errors import IncompleteResponseError
from src.models import ModelResponse, ToolCall, ToolResult


class ProviderHandler(ABC):
    @abstractmethod
    def call_model(
        self,
        model: str,
        messages: list[dict],
        stop_seq=None,
        system=None,
        tools=None,
        output_schema=None,
        max_tokens=4096,
        tag=None,
    ) -> ModelResponse: ...

    @abstractmethod
    def tool_result_messages(
        self, response: ModelResponse, results: list[ToolResult]
    ) -> list[dict]:
        """The model's turn and our results, in this provider's message format."""


class AnthropicHandler(ProviderHandler):
    def __init__(self):
        self.client = Anthropic()

    def tool_result_messages(
        self, response: ModelResponse, results: list[ToolResult]
    ) -> list[dict]:
        blocks = [
            {
                "type": "tool_result",
                "tool_use_id": result.call_id,
                "content": result.content,
                "is_error": result.is_error,
            }
            for result in results
        ]
        return [
            {"role": "assistant", "content": response.assistant_message},
            {"role": "user", "content": blocks},
        ]

    def call_model(
        self,
        model: str,
        messages: list[dict],
        stop_seq=None,
        system=None,
        tools=None,
        output_schema=None,
        max_tokens=4096,
        tag=None,
    ) -> ModelResponse:
        params = {"model": model, "max_tokens": max_tokens, "messages": messages}
        if system:
            params["system"] = system
        if stop_seq:
            params["stop_sequences"] = stop_seq
        if tools:
            params["tools"] = tools
        parsed = None
        if output_schema:
            message = self.client.messages.parse(output_format=output_schema, **params)
            parsed = message.parsed_output
        else:
            message = self.client.messages.create(**params)
        if message.stop_reason not in ("end_turn", "stop_sequence", "tool_use"):
            raise IncompleteResponseError(message.stop_reason)
        text = "".join(block.text for block in message.content if block.type == "text")
        tool_calls = [
            ToolCall(id=block.id, name=block.name, args=block.input)
            for block in message.content
            if block.type == "tool_use"
        ]
        return ModelResponse(
            text=text,
            stop_reason=message.stop_reason,
            tool_calls=tool_calls,
            input_tokens=message.usage.input_tokens,
            output_tokens=message.usage.output_tokens,
            provider="anthropic",
            model=model,
            assistant_message=message.content,
            parsed=parsed,
        )
