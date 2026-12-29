from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field


class ScoreType(Enum):
    BINARY = "binary"
    NUMERIC = "numeric"
    LIKERT = "likert"
    CATEGORICAL = "categorical"


class EvalCase(BaseModel):
    id: str
    split: Literal["dev", "held_out"]
    input: str
    expected: dict | None
    metadata: dict[str, Any] = Field(default_factory=dict)
    tags: list[str] = Field(default_factory=list)


class EvalResult(BaseModel):
    case: EvalCase
    output: dict | None
    scores: dict[str, float]
    passed: bool
    metadata: dict[str, Any] = Field(default_factory=dict)
    latency_ms: float = 0.0
    error: str | None = None


class EvalReport(BaseModel):
    name: str
    model: str
    dataset_version: str
    prompt_version: str
    results: list[EvalResult]
    total: int = 0
    passed: int = 0
    failed: int = 0
    pass_rate: float = 0.0
    avg_scores: dict[str, float] = Field(default_factory=dict)
    avg_latency_ms: float = 0.0

    def model_post_init(self, context: Any) -> None:
        self.total = len(self.results)
        self.passed = sum(1 for r in self.results if r.passed)
        self.failed = self.total - self.passed
        self.pass_rate = self.passed / self.total if self.total > 0 else 0.0

        scores: dict[str, list[float]] = {}
        for result in self.results:
            for name, value in result.scores.items():
                scores.setdefault(name, []).append(value)
        self.avg_scores = {name: sum(v) / len(v) for name, v in scores.items()}

        if self.results:
            self.avg_latency_ms = sum(r.latency_ms for r in self.results) / self.total

    def summary(self) -> str:
        lines = [
            f"Eval: {self.name}",
            f"  Model: {self.model}",
            f"  Dataset: {self.dataset_version}",
            f"  Prompt: {self.prompt_version}",
            f"  Total: {self.total}",
            f"  Passed: {self.passed}",
            f"  Failed: {self.failed}",
            f"  Pass rate: {self.pass_rate}",
        ]
        for name, avg in self.avg_scores.items():
            lines.append(f" Avg {name}: {avg: .3f}")
        if self.avg_latency_ms:
            lines.append(f" Avg latency: {self.avg_latency_ms:.0f}ms")
        return "\n".join(lines)
