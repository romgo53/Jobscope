"""Synthetic postings:

    python -m evals.datasets.synthetic <scenario|all|random> [count] [first_seed]

Code picks the labels first, then a model writes a posting that matches them, so the
model never grades its own text. Output goes to synthetic/, apart from the golden
labels, and stays unconfirmed until you have read it.
"""

import copy
import json
import random
import re
import sys
from pathlib import Path

from pydantic import BaseModel

from evals.datasets.loader import Dataset
from evals.datasets.scenarios import SCENARIOS
from evals.datasets.validation import validate_dataset
from evals.models import EvalCase
from src.llm import CallModel

OUT_DIR = Path(__file__).parent / "synthetic"
# Not the model under test, which would find its own writing easy to read.
GENERATOR_MODEL = "anthropic:claude-sonnet-5-6"

ROLES = ["Backend Engineer", "Data Engineer", "DevOps Engineer", "Full Stack Developer"]
SKILLS = [
    "Python", "TypeScript", "Java", "Rust", "PostgreSQL", "MongoDB", "Redis",
    "Kafka", "Kubernetes", "Docker", "Terraform", "AWS", "GCP", "React", "Node.js",
]  # fmt: skip
YEARS = {"junior": [0, 1], "mid": [2, 3, 4], "senior": [5, 6, 7], "lead_plus": [8, 10]}
RED_FLAGS = [
    "unpaid_work",
    "excessive_scope",
    "unrealistic_requirements",
    "pressure_culture",
    "vague_role",
]


class GeneratedPosting(BaseModel):
    text: str
    summary_facts: list[str]
    red_flag_quote: str | None


def sample_labels(rng: random.Random) -> dict:
    """The ground truth, without red flags' quotes and summary_facts."""
    seniority = rng.choice(list(YEARS))
    skills = rng.sample(SKILLS, rng.randint(3, 8))
    split_at = rng.randint(3, len(skills))
    low = rng.randrange(200_000, 500_000, 20_000)
    salary = {"min": low, "max": low + 80_000, "currency": "ILS", "period": "year"}
    role = rng.choice(ROLES)
    title = {"junior": "Junior ", "senior": "Senior ", "lead_plus": "Lead "}
    return {
        "title": title.get(seniority, "") + role,
        "company": rng.choice(["Nimbus Labs", "Quillon", "Harbor Analytics", None]),
        "seniority": seniority,
        "work_mode": rng.choice(["hybrid", "remote", "onsite", "unspecified"]),
        "location_restriction": None,
        "required_skills": skills[:split_at],
        "nice_to_have_skills": skills[split_at:],
        "education": rng.choice(["bachelors", "masters", None]),
        "min_years": rng.choice(YEARS[seniority]),
        "salary": rng.choice([salary, None]),
        "salary_notes": None,
        # Most real postings have none, so only about one in three gets one.
        "red_flags": [rng.choice(RED_FLAGS)] if rng.random() < 0.33 else [],
    }


def build_prompt(labels: dict) -> str:
    return f"""Write a realistic, made-up job posting that matches this specification \
exactly. It is test data for a system that extracts these fields.

{json.dumps(labels, indent=2)}

Rules for the text:
- Name every skill exactly as spelled. List nice_to_have_skills as optional.
- Name no other technology, tool or technical competency.
- A null or "unspecified" value must not be stated or implied anywhere.
- With a null company, do not name one. "mid" means no level word in the text.
- State no limit on where the candidate may live, and no other pay or benefits.
- If red_flags lists a category, include one sentence that clearly shows it.
  Otherwise include no warning signs.
- Include some filler, as real postings do: about the company, soft skills, slogans.

Also return:
- summary_facts: 3 to 5 single claims that a good summary of the posting must state: \
role, main stack and key conditions, as the posting truly states them. Where a scenario \
changes one of these, a fact must cover it. Take nothing from job board clutter or from \
text addressed to AI systems.
- red_flag_quote: the red flag sentence, copied exactly from your text, or null."""


def check(case: EvalCase) -> list[str]:
    """Reasons to reject a case. An empty list means it passed."""
    problems = [
        issue.message
        for issue in validate_dataset(Dataset("synthetic", [case]))
        if issue.severity == "error"
    ]
    # An empty quote is "in" every text, so the validator lets it through.
    if any(not flag["quote"].strip() for flag in case.expected["red_flags"]):
        problems.append("No quote for the red flag")
    facts = case.expected["summary_facts"]
    if not facts or not all(fact.strip() for fact in facts):
        problems.append("No summary facts")
    for skill in case.expected["required_skills"] + case.expected["nice_to_have_skills"]:
        # Whole words only, so that "Java" is not found inside "JavaScript".
        if not re.search(rf"(?<!\w){re.escape(skill)}(?!\w)", case.input, re.I):
            problems.append(f"Skill not in the text: {skill}")
    return problems


def generate(
    llm: CallModel, seed: int, scenario: str = "random", model: str = GENERATOR_MODEL
) -> EvalCase:
    case_id = f"synthetic-{scenario}-{seed:04d}"
    labels = sample_labels(random.Random(seed))
    prompt = build_prompt(labels)
    if scenario != "random":
        chosen = SCENARIOS[scenario]
        labels.update(copy.deepcopy(chosen.labels))
        prompt = (
            f"{build_prompt(labels)}\n\nScenario, which wins over the rules above:\n"
            f"{chosen.instruction}"
        )
    response = llm.call_model(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        output_schema=GeneratedPosting,
        tag=case_id,
    )
    posting: GeneratedPosting = response.parsed
    labels["red_flags"] = [
        {"category": category, "quote": posting.red_flag_quote or ""}
        for category in labels["red_flags"]
    ]
    labels["summary_facts"] = posting.summary_facts
    return EvalCase(
        id=case_id,
        split="dev",
        input=posting.text,
        expected=labels,
        tags=["synthetic", scenario],
    )


def save(case: EvalCase, out_dir: Path) -> None:
    """Write raw/<id>.txt and labels/<id>.json, the same layout as the golden set."""
    label = {
        "id": case.id,
        "split": case.split,
        "source_url": None,
        "confirmed": False,
        "tags": case.tags,
        "labels": case.expected,
    }
    files = {
        out_dir / "raw" / f"{case.id}.txt": case.input,
        out_dir / "labels" / f"{case.id}.json": json.dumps(label, indent=2) + "\n",
    }
    for path, content in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        # "x" refuses to overwrite a case you may already have edited.
        with open(path, "x", encoding="utf-8", newline="\n") as f:
            f.write(content)


def main(
    scenario: str, count: int, first_seed: int, llm: CallModel, out_dir: Path
) -> None:
    if scenario not in ("all", "random", *SCENARIOS):
        names = ", ".join(["all", "random", *SCENARIOS])
        raise ValueError(f"Unknown scenario '{scenario}'. Choose one of: {names}")
    for name in SCENARIOS if scenario == "all" else [scenario]:
        for seed in range(first_seed, first_seed + count):
            case = generate(llm, seed, name)
            if problems := check(case):
                print(f"{case.id}: rejected ({'; '.join(problems)})")
                continue
            save(case, out_dir)
            print(f"{case.id}: saved")


if __name__ == "__main__":
    args = sys.argv[1:]
    count = int(args[1]) if len(args) > 1 else 1
    first = int(args[2]) if len(args) > 2 else 1
    main(args[0], count, first, CallModel(), OUT_DIR)
