"""evalkit/scorers/deterministic.py — Deterministic scorers."""

import re
from collections.abc import Callable
from typing import Any, Literal

from evals.models import ScoreType
from evals.scorers.base import Scorer, ScoreResult
from src.extract.tools import normalize_skill


def precision_recall(predicted: list[str], expected: list[str]) -> tuple[float, float]:
    clean_pred = {name.lower() for name in normalize_skill(predicted)}
    clean_exp = {name.lower() for name in normalize_skill(expected)}
    if clean_exp == clean_pred:
        return (1.0, 1.0)
    # An empty side has nothing to get wrong (precision) or to miss (recall): 1.0
    if not clean_exp:
        return (0.0, 1.0)
    if not clean_pred:
        return (1.0, 0.0)
    correct = len(clean_pred & clean_exp)
    return (correct / len(clean_pred), correct / len(clean_exp))


class ExactMatch(Scorer):
    def __init__(
        self,
        case_sensitive: bool = False,
        strip: bool = True,
        normalizer: Callable | None = None,
        ignore_dups: bool = False,
    ):
        self._case_sensitive = case_sensitive
        self._strip = strip
        self._normalizer = normalizer
        self._ignore_dups = ignore_dups

    @property
    def name(self) -> str:
        return "exact_match"

    def _clean(self, value: Any) -> Any:
        """Only strings are cleaned; numbers and None are compared as they are."""
        if not isinstance(value, str):
            return value
        value = value.strip() if self._strip else value
        return value if self._case_sensitive else value.lower()

    def score(self, output: Any, expected: Any = None, **kwargs: Any) -> ScoreResult:
        # None is a real label ("the posting doesn't say"), so it must match None.
        match = self._clean(output) == self._clean(expected)
        return ScoreResult(
            name=self.name,
            score=1.0 if match else 0.0,
            passed=match,
            reason="" if match else f"Expected '{expected}', got '{output}'",
        )


class Contains(Scorer):
    def __init__(self, case_sensitive: bool = False):
        self._case_sensitive = case_sensitive

    @property
    def name(self) -> str:
        return "contains"

    def score(
        self, output: str, expected: str | None = None, **kwargs: Any
    ) -> ScoreResult:
        if expected is None:
            return ScoreResult(
                name=self.name, score=0.0, passed=False, reason="No expected value"
            )
        a = output if self._case_sensitive else output.lower()
        b = expected if self._case_sensitive else expected.lower()
        found = b in a
        return ScoreResult(
            name=self.name,
            score=1.0 if found else 0.0,
            passed=found,
            reason="" if found else f"'{expected}' not found in output",
        )


class RegexMatch(Scorer):
    def __init__(self, pattern: str, flags: int = 0):
        self._pattern = re.compile(pattern, flags)
        self._pattern_str = pattern

    @property
    def name(self) -> str:
        return f"regex({self._pattern_str})"

    def score(
        self, output: str, expected: str | None = None, **kwargs: Any
    ) -> ScoreResult:
        match = bool(self._pattern.search(output))
        return ScoreResult(
            name=self.name,
            score=1.0 if match else 0.0,
            passed=match,
            reason="" if match else f"Pattern /{self._pattern_str}/ not found",
        )


class QuoteScorer(Scorer):
    """Share of red flag quotes found in the posting. Needs no label."""

    @property
    def name(self) -> str:
        return "red_flag_quotes"

    @property
    def score_type(self) -> ScoreType:
        return ScoreType.NUMERIC

    def score(
        self, output: list[dict], expected: Any = None, **kwargs: Any
    ) -> ScoreResult:
        def clean(text: str) -> str:
            # Line breaks and capitals don't make a quote invented.
            return " ".join(text.split()).lower()

        posting = clean(kwargs["input"])
        quotes = [flag["quote"] for flag in output]
        invented = [q for q in quotes if not clean(q) or clean(q) not in posting]
        value = 1.0 - len(invented) / len(quotes) if quotes else 1.0
        return ScoreResult(
            name=self.name,
            score=value,
            passed=not invented,
            reason="" if not invented else f"Not in the posting: {invented}",
        )


class RedFlagScorer(Scorer):
    """Precision or recall of the red flag categories. Quotes are not compared."""

    def __init__(self, metric: Literal["precision", "recall"]) -> None:
        self._metric = metric

    @property
    def name(self) -> str:
        return f"red_flag_{self._metric}"

    @property
    def score_type(self) -> ScoreType:
        return ScoreType.NUMERIC

    def score(
        self, output: list[dict], expected: list[dict] | None = None, **kwargs: Any
    ) -> ScoreResult:
        got = {flag["category"] for flag in output}
        want = {flag["category"] for flag in expected or []}
        # As for skills: an empty side has nothing to get wrong or to miss.
        relevant = got if self._metric == "precision" else want
        value = len(got & want) / len(relevant) if relevant else 1.0
        return ScoreResult(
            name=self.name,
            score=value,
            passed=value == 1.0,
            reason=""
            if value == 1.0
            else f"expected {sorted(want)}, got {sorted(got)}",
        )


class SkillScorer(Scorer):
    """Precision or recall of a skill list, compared after normalize_skill."""

    def __init__(
        self, metric: Literal["precision", "recall"], threshold: float = 0.8
    ) -> None:
        self._metric = metric
        self._threshold = threshold

    @property
    def name(self) -> str:
        return f"skill_{self._metric}"

    @property
    def score_type(self) -> ScoreType:
        return ScoreType.NUMERIC

    @property
    def threshold(self) -> float:
        return self._threshold

    def score(
        self, output: list[str], expected: list[str] | None = None, **kwargs: Any
    ) -> ScoreResult:
        if expected is None:
            return ScoreResult(
                name=self.name, score=0.0, passed=False, reason="No expected value"
            )
        precision, recall = precision_recall(output, expected)
        value = precision if self._metric == "precision" else recall
        passed = value >= self.threshold
        return ScoreResult(
            name=self.name,
            score=value,
            passed=passed,
            reason="" if passed else f"Expected {expected}, got {output}",
        )
