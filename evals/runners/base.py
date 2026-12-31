"""evalkit/runners/base.py — Evaluation runner."""

import time
from collections.abc import Callable

from evals.datasets.loader import Dataset
from evals.models import EvalCase, EvalReport, EvalResult
from evals.scorers.base import Scorer, ScoreResult
from evals.scorers.deterministic import (
    ExactMatch,
    QuoteScorer,
    RedFlagScorer,
    SkillScorer,
)
from src.models import ModelResponse

SystemFn = Callable[[str], ModelResponse]

# score name -> (Posting field, scorer)
SCORERS: dict[str, tuple[str, Scorer]] = {
    "seniority": ("seniority", ExactMatch()),
    "work_mode": ("work_mode", ExactMatch()),
    "education": ("education", ExactMatch()),
    "min_years": ("min_years", ExactMatch()),
    "company": ("company", ExactMatch()),
    "salary": ("salary", ExactMatch()),
    "red_flag_quotes": ("red_flags", QuoteScorer()),
    "red_flag_precision": ("red_flags", RedFlagScorer("precision")),
    "red_flag_recall": ("red_flags", RedFlagScorer("recall")),
    "required_precision": ("required_skills", SkillScorer("precision")),
    "required_recall": ("required_skills", SkillScorer("recall")),
    "nice_precision": ("nice_to_have_skills", SkillScorer("precision")),
    "nice_recall": ("nice_to_have_skills", SkillScorer("recall")),
}

# If one of these fails, the case fails whatever its average score is.
MUST_PASS = frozenset({"seniority", "work_mode", "required_recall"})


class Runner:
    def __init__(
        self,
        system: SystemFn,
        scorers: dict[str, tuple[str, Scorer]] = SCORERS,
        pass_threshold: float = 0.5,
        must_pass: frozenset[str] = MUST_PASS,
    ):
        # A misspelled name would otherwise never be checked.
        if unknown := must_pass - scorers.keys():
            raise ValueError(f"must_pass names with no scorer: {sorted(unknown)}")
        self.system = system
        self.scorers = scorers
        self.pass_threshold = pass_threshold
        self.must_pass = must_pass

    def run_case(self, case: EvalCase) -> EvalResult:
        start = time.perf_counter()
        output = None
        error = None
        try:
            output = self.system(case.input).parsed.model_dump()
        except Exception as e:
            error = f"{type(e).__name__}: {e}"
        latency_ms = (time.perf_counter() - start) * 1000

        if case.expected is None:
            raise ValueError(f"{case.id} has no expected labels")

        results: dict[str, ScoreResult] = {}
        for name, (field, scorer) in self.scorers.items():
            # A label without this field is a dataset bug, so let the KeyError out.
            expected = case.expected[field]
            if output is None:
                # A failed call scores 0, so it still counts in the averages.
                results[name] = ScoreResult(
                    name=name, score=0.0, passed=False, reason="No output"
                )
                continue
            try:
                results[name] = scorer.score(
                    output=output[field],
                    expected=expected,
                    input=case.input,
                    metadata=case.metadata,
                )
            except Exception as e:
                results[name] = ScoreResult(
                    name=name, score=0.0, passed=False, reason=f"Scorer error: {e}"
                )

        scores = {name: r.score for name, r in results.items()}
        avg_score = sum(scores.values()) / len(scores) if scores else 0.0
        must_pass_ok = all(results[name].passed for name in self.must_pass)
        passed = must_pass_ok and avg_score >= self.pass_threshold and error is None

        return EvalResult(
            case=case,
            output=output,
            scores=scores,
            passed=passed,
            latency_ms=latency_ms,
            error=error,
            metadata={
                "scorer_details": [
                    {
                        "name": name,
                        "score": r.score,
                        "passed": r.passed,
                        "reason": r.reason,
                    }
                    for name, r in results.items()
                ]
            },
        )

    def run(self, dataset: Dataset, model: str, prompt_version: str) -> EvalReport:
        results = []
        for i, case in enumerate(dataset):
            print(f"  [{i + 1}/{len(dataset)}] {case.input[:60]}...", end=" ")
            result = self.run_case(case)
            status = "PASS" if result.passed else "FAIL"
            print(f"{status} ({result.latency_ms:.0f}ms)")
            results.append(result)

        return EvalReport(
            name=dataset.name,
            model=model,
            dataset_version=dataset.name,
            prompt_version=prompt_version,
            results=results,
        )
