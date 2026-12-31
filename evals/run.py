"""Run a dataset through the analyzer and save a report:

    python -m evals.run [runs] [--dataset path/to/set.jsonl]
"""

import argparse
from datetime import datetime
from pathlib import Path

from evals.datasets.loader import Dataset
from evals.reporters.markdown import score_table, to_markdown
from evals.runners.base import Runner, SystemFn
from src.analyzer import analyze
from src.extract.prompt import PROMPT_VERSION
from src.llm import CallModel
from src.models import ModelResponse

GOLDEN = Path(__file__).parent / "datasets" / "golden_v5.jsonl"
REPORTS = Path(__file__).parent / "reports"
# Model output varies, so one run can't tell a real change from noise.
RUNS = 3


def make_system(llm: CallModel, model: str) -> SystemFn:
    """Return a function that takes only the posting text and calls analyze()."""

    def system(text: str) -> ModelResponse:
        return analyze(llm, text, tag="eval", model=model)

    return system


def main(runs: int = RUNS, dataset_path: Path = GOLDEN) -> None:
    if runs < 1:
        raise ValueError("runs must be at least 1")
    dataset = Dataset.from_jsonl(dataset_path)
    llm = CallModel()
    model = llm.config.model
    runner = Runner(make_system(llm, model))
    reports = []
    for number in range(1, runs + 1):
        print(f"Run {number}/{runs}")
        reports.append(runner.run(dataset, model, PROMPT_VERSION))
    print(score_table(reports))

    REPORTS.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    path = REPORTS / f"{stamp}_{dataset.name}_{PROMPT_VERSION}.md"
    # "x" refuses to overwrite an earlier report.
    with open(path, "x", encoding="utf-8") as f:
        f.write(to_markdown(reports))
    print(f"Report saved to {path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(prog="python -m evals.run")
    parser.add_argument("runs", type=int, nargs="?", default=RUNS)
    parser.add_argument("--dataset", type=Path, default=GOLDEN, help="a .jsonl file")
    args = parser.parse_args()
    main(args.runs, args.dataset)
