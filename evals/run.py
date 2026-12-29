"""Run the golden set through the analyzer and print a summary: python -m evals.run"""

from pathlib import Path

from evals.datasets.loader import Dataset
from evals.runners.base import Runner, SystemFn
from src.extract.prompt import PROMPT_VERSION
from src.llm import CallModel

GOLDEN = Path(__file__).parent / "datasets" / "golden_v1.jsonl"


def make_system(llm: CallModel, model: str) -> SystemFn:
    """Return a function that takes only the posting text and calls analyze()."""
    raise NotImplementedError("TODO: adapt analyze(llm, text, tag, model)")


def main() -> None:
    dataset = Dataset.from_jsonl(GOLDEN)
    llm = CallModel()
    model = llm.config.model
    report = Runner(make_system(llm, model)).run(dataset, model, PROMPT_VERSION)
    print(report.summary())


if __name__ == "__main__":
    main()
