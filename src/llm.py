from collections.abc import Callable

from anthropic import Anthropic

from src.config import Config
from src.errors import (
    IncompleteResponseError,
    ModelFormatError,
    UnsupportedProviderException,
)


class CallModel:
    def __init__(self) -> None:
        self.providers: dict[str, Callable] = {"anthropic": self._call_anthropic}
        self.ant_client = Anthropic()
        self.config = Config()

    def __call__(self, *args, **kwargs):
        return self.call_model(*args, **kwargs)

    def _parse_model(self, model: str) -> tuple[Callable, str]:
        try:
            provider_name, model_name = model.split(":", maxsplit=1)
        except ValueError:
            raise ModelFormatError(model)

        try:
            provider_func = self.providers[provider_name]
        except KeyError:
            raise UnsupportedProviderException(provider_name)
        return provider_func, model_name

    def call_model(
        self,
        model: str,
        messages: list[str],
        stop_seq=None,
        system=None,
        tools=None,
        output_schema=None,
        max_tokens=4096,
        tag=None,
    ):
        provider_func, model_name = self._parse_model(model)
        return provider_func(
            model=model_name,
            max_tokens=max_tokens,
            messages=messages,
            system=system,
            stop_seq=stop_seq,
        )

    def _call_anthropic(
        self,
        model: str,
        max_tokens: int,
        messages: list[str],
        system=None,
        stop_seq=None,
    ):
        params = {"model": model, "max_tokens": max_tokens, "messages": messages}
        if system:
            params["system"] = system
        if stop_seq:
            params["stop_sequences"] = stop_seq
        message = self.ant_client.messages.create(**params)
        if message.stop_reason not in ("end_turn", "stop_sequence"):
            raise IncompleteResponseError(message.stop_reason)
        return "".join(block.text for block in message.content if block.type == "text")


if __name__ == "__main__":
    llm = CallModel()
    print(llm("anthropic:claude-haiku-5-5", [{"role": "user", "content": "Say hello"}]))
