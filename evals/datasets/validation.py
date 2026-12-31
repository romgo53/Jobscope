"""Dataset quality checks: python -m evals.datasets.validation golden_v3"""

import sys
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, TypeAdapter, ValidationError

from evals.datasets.loader import Dataset
from evals.models import EvalCase
from src.extract.schema import Posting
from src.extract.tools import normalize_skill

HERE = Path(__file__).parent

# The summary is free text, so labels hold summary_facts in its place.
LABEL_FIELDS = {
    name: TypeAdapter(field.annotation)
    for name, field in Posting.model_fields.items()
    if name != "summary"
}


class ValidationIssue(BaseModel):
    severity: Literal["error", "warning"]
    case_id: str | None  # None for an issue with the dataset as a whole
    message: str


def _check_case(case: EvalCase) -> list[ValidationIssue]:
    issues = []

    def add(severity: Literal["error", "warning"], message: str) -> None:
        issues.append(
            ValidationIssue(severity=severity, case_id=case.id, message=message)
        )

    if not case.input.strip():
        add("error", "Empty posting text")

    expected = case.expected or {}
    valid = {}
    for name, adapter in LABEL_FIELDS.items():
        if name not in expected:
            add("error", f"Missing field '{name}'")
            continue
        try:
            # strict, so that "5" is not accepted where a number belongs
            valid[name] = adapter.validate_python(expected[name], strict=True)
        except ValidationError as e:
            add("error", f"Invalid '{name}': {e.errors()[0]['msg']}")

    required = {s.lower() for s in normalize_skill(valid.get("required_skills", []))}
    nice = {s.lower() for s in normalize_skill(valid.get("nice_to_have_skills", []))}
    if both := sorted(required & nice):
        add("error", f"Skills both required and nice to have: {', '.join(both)}")

    salary = valid.get("salary")
    if salary and None not in (salary.min, salary.max) and salary.min > salary.max:
        add("error", f"Salary min {salary.min} is above max {salary.max}")

    for flag in valid.get("red_flags", []):
        if flag.quote not in case.input:
            add("error", f"Red flag quote is not in the posting: '{flag.quote}'")

    facts = expected.get("summary_facts")
    if not (
        isinstance(facts, list)
        and facts
        and all(isinstance(f, str) and f.strip() for f in facts)
    ):
        add("warning", "No usable 'summary_facts'")

    if unknown := sorted(set(expected) - set(LABEL_FIELDS) - {"summary_facts"}):
        add("warning", f"Unknown fields: {', '.join(unknown)}")

    return issues


def validate_dataset(dataset: Dataset) -> list[ValidationIssue]:
    """Run quality checks on a dataset. Returns a list of issues."""

    def add(severity: Literal["error", "warning"], case_id: str | None, msg: str):
        issues.append(
            ValidationIssue(severity=severity, case_id=case_id, message=msg)
        )

    issues: list[ValidationIssue] = []
    if len(dataset) == 0:
        add("error", None, "Dataset is empty")
        return issues

    seen_ids: set[str] = set()
    seen_inputs: dict[str, str] = {}
    for case in dataset:
        if case.id in seen_ids:
            add("error", case.id, "Duplicate id")
        seen_ids.add(case.id)

        text = " ".join(case.input.split()).lower()
        if text in seen_inputs:
            add("error", case.id, f"Same posting text as {seen_inputs[text]}")
        else:
            seen_inputs[text] = case.id

        issues += _check_case(case)

    for split in ("dev", "held_out"):
        if not any(case.split == split for case in dataset):
            add("warning", None, f"No '{split}' cases")

    return issues


def print_validation_report(issues: list[ValidationIssue]) -> None:
    if not issues:
        print("Dataset validation: PASSED (no issues)")
        return

    errors = [i for i in issues if i.severity == "error"]
    print(
        f"Dataset validation: {len(errors)} errors, "
        f"{len(issues) - len(errors)} warnings\n"
    )
    for issue in sorted(issues, key=lambda i: i.severity):  # errors first
        where = issue.case_id or "dataset"
        print(f"  {issue.severity.upper()} [{where}]: {issue.message}")


if __name__ == "__main__":
    found = validate_dataset(Dataset.from_jsonl(HERE / f"{sys.argv[1]}.jsonl"))
    print_validation_report(found)
    sys.exit(1 if any(i.severity == "error" for i in found) else 0)
