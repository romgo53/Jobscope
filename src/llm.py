import json
import time
from datetime import UTC, datetime

from src.config import Config
from src.constants import cost_table
from src.errors import ModelFormatError, UnsupportedProviderException
from src.models import ModelResponse, ToolResult
from src.providers import AnthropicHandler, ProviderHandler


class CallModel:
    def __init__(self) -> None:
        self.providers: dict[str, ProviderHandler] = {
            "anthropic": AnthropicHandler(),
        }
        self.config = Config()

    def __call__(self, *args, **kwargs):
        return self.call_model(*args, **kwargs)

    def _parse_model(self, model: str) -> tuple[ProviderHandler, str]:
        try:
            provider_name, model_name = model.split(":", maxsplit=1)
        except ValueError:
            raise ModelFormatError(model)

        try:
            provider = self.providers[provider_name]
        except KeyError:
            raise UnsupportedProviderException(provider_name)
        return provider, model_name

    def _compute_cost_usd(
        self, pricing: tuple[float, float], input_tok: int, output_tok: int
    ) -> float:
        return round((input_tok * pricing[0] + output_tok * pricing[1]) / 1000000, 3)

    def _log_call(
        self,
        model: str,
        tag: str | None = None,
        response: ModelResponse | None = None,
        error: Exception | None = None,
    ) -> None:
        """Append one JSON line per call. Leaves out everything the model wrote."""
        record = {
            "timestamp": datetime.now(UTC).isoformat(),
            "requested_model": model,
            "tag": tag,
        }
        if response is not None:
            exclude = {"text", "assistant_message", "parsed"}
            record.update(response.model_dump(mode="json", exclude=exclude))
        if error is not None:
            record["error"] = f"{type(error).__name__}: {error}"
        self.config.log_path.parent.mkdir(parents=True, exist_ok=True)
        with self.config.log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")

    def tool_result_messages(
        self, response: ModelResponse, results: list[ToolResult]
    ) -> list[dict]:
        return self.providers[response.provider].tool_result_messages(response, results)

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
        provider, model_name = self._parse_model(model)
        start_time = time.perf_counter()
        try:
            response: ModelResponse = provider.call_model(
                model=model_name,
                messages=messages,
                stop_seq=stop_seq,
                system=system,
                tools=tools,
                output_schema=output_schema,
                max_tokens=max_tokens,
                tag=tag,
            )

        except Exception as err:
            self._log_call(model=model, tag=tag, error=err)
            raise

        response.latency_ms = (time.perf_counter() - start_time) * 1000
        pricing = cost_table.get(model_name)
        if pricing is not None:
            response.cost_usd = self._compute_cost_usd(
                pricing, response.input_tokens, response.output_tokens
            )
        self._log_call(model=model, tag=tag, response=response)
        return response


if __name__ == "__main__":
    llm = CallModel()
    print(llm("anthropic:claude-haiku-5-5", [{"role": "user", "content": "Say hello"}]))
