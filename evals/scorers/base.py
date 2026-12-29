from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel

from evals.models import ScoreType


class ScoreResult(BaseModel):
    name: str
    score: float
    passed: bool
    reason: str = ""
    raw_value: Any = None


class Scorer(ABC):
    @property
    @abstractmethod
    def name(self) -> str: ...

    @property
    def score_type(self) -> ScoreType:
        return ScoreType.BINARY

    @property
    def threshold(self) -> float:
        return 0.5

    @abstractmethod
    def score(
        self, output: Any, expected: Any = None, **kwargs: Any
    ) -> ScoreResult: ...

    def score_batch(
        self, outputs: list[Any], expecteds: list[Any], **kwargs: Any
    ) -> list[ScoreResult]:
        return [self.score(o, e, **kwargs) for o, e in zip(outputs, expecteds)]
