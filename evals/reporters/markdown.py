"""Markdown eval report over repeated runs: a score table, then expected vs. got.

The posting text is never written, because reports are committed.
"""

from evals.models import EvalReport, EvalResult
from evals.runners.base import SCORERS
from src.extract.tools import normalize_skill


def _skill_diff(expected: list[str], got: list[str]) -> str | None:
    """Missing and extra skills, compared the same way the scorer compares them."""
    exp = {name.lower(): name for name in normalize_skill(expected)}
    out = {name.lower(): name for name in normalize_skill(got)}
    parts = []
    if missing := [exp[k] for k in exp if k not in out]:
        parts.append(f"missing: {', '.join(missing)}")
    if extra := [out[k] for k in out if k not in exp]:
        parts.append(f"extra: {', '.join(extra)}")
    return "; ".join(parts) or None


def _diff_lines(result: EvalResult) -> list[str]:
    if result.error:
        return [f"Error: {result.error}"]

    diffs = []
    # Precision and recall share a field, so list each field once.
    for field in dict.fromkeys(field for field, _ in SCORERS.values()):
        expected, got = result.case.expected[field], result.output[field]
        if field.endswith("_skills"):
            if diff := _skill_diff(expected, got):
                diffs.append(f"- `{field}`: {diff}")
        else:
            failed = [
                d
                for d in result.metadata["scorer_details"]
                if SCORERS[d["name"]][0] == field and not d["passed"]
            ]
            if failed and field == "red_flags":
                reasons = "; ".join(dict.fromkeys(d["reason"] for d in failed))
                diffs.append(f"- `{field}`: {reasons}")
            elif failed:
                diffs.append(f"- `{field}`: expected `{expected}`, got `{got}`")
    return diffs or ["No differences."]


def score_table(reports: list[EvalReport]) -> str:
    """Mean and range of each score over the runs."""
    rows = {"pass_rate": [r.pass_rate for r in reports]}
    for name in reports[0].avg_scores:
        rows[name] = [r.avg_scores[name] for r in reports]
    lines = ["| Score | Mean | Min | Max |", "|---|---|---|---|"]
    for name, values in rows.items():
        mean = sum(values) / len(values)
        lines.append(f"| {name} | {mean:.3f} | {min(values):.3f} | {max(values):.3f} |")
    return "\n".join(lines)


def to_markdown(reports: list[EvalReport]) -> str:
    """One report for several runs of the same model, dataset and prompt."""
    first = reports[0]
    lines = [
        "# Eval report",
        "",
        f"- Model: {first.model}",
        f"- Dataset: {first.dataset_version}",
        f"- Prompt: {first.prompt_version}",
        f"- Runs: {len(reports)}",
        "",
        score_table(reports),
        "",
    ]
    for results in zip(*(r.results for r in reports), strict=True):
        case = results[0].case
        passed = sum(r.passed for r in results)
        lines += [f"## {case.id} ({case.split}): passed {passed}/{len(results)}", ""]
        for number, result in enumerate(results, start=1):
            status = "PASS" if result.passed else "FAIL"
            lines += [f"Run {number}: {status}", "", *_diff_lines(result), ""]
    return "\n".join(lines)
