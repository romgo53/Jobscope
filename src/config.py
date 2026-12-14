"""Settings for model calls. API keys are not here: the SDK reads them from the environment."""
from pathlib import Path

from pydantic import BaseModel, ConfigDict


class Config(BaseModel):
    model_config = ConfigDict(extra="forbid")  # a typo such as max_token raises

    model: str = "anthropic:claude-haiku-5-5"
    max_tokens: int = 4096
    max_retries: int = 2
    log_path: Path = Path("logs/calls.jsonl")
