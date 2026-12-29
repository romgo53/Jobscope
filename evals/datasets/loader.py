"""evalkit/datasets/loader.py — Dataset loading and validation."""

import json
from pathlib import Path

from evals.models import EvalCase


class Dataset:
    def __init__(self, name: str, cases: list[EvalCase]):
        self.name = name
        self.cases = cases

    def __len__(self) -> int:
        return len(self.cases)

    def __iter__(self):
        return iter(self.cases)

    def __getitem__(self, index: int) -> EvalCase:
        return self.cases[index]

    def filter_by_tag(self, tag: str) -> "Dataset":
        filtered = [c for c in self.cases if tag in c.tags]
        return Dataset(name=f"{self.name}[{tag}]", cases=filtered)

    def sample(self, n: int, seed: int = 42) -> "Dataset":
        import random

        rng = random.Random(seed)
        sampled = rng.sample(self.cases, min(n, len(self.cases)))
        return Dataset(name=f"{self.name}[sample={n}]", cases=sampled)

    @classmethod
    def from_json(
        cls,
        path: str | Path,
        name: str | None = None,
        raw_dir: str | Path | None = None,
    ) -> "Dataset":
        path = Path(path)
        if name is None:
            name = path.stem
        raw_dir = Path(raw_dir) if raw_dir else path.parent / "raw"
        with open(path, encoding="utf-8") as f:
            items = json.load(f)
        cases = [
            cls._to_case(item, raw_dir, f"Case {i} in {path}")
            for i, item in enumerate(items)
        ]
        return cls(name=name, cases=cases)

    @classmethod
    def from_jsonl(
        cls,
        path: str | Path,
        name: str | None = None,
        raw_dir: str | Path | None = None,
    ) -> "Dataset":
        path = Path(path)
        if name is None:
            name = path.stem
        raw_dir = Path(raw_dir) if raw_dir else path.parent / "raw"
        with open(path, encoding="utf-8") as f:
            cases = [
                cls._to_case(json.loads(line), raw_dir, f"Line {i} in {path}")
                for i, line in enumerate(f, start=1)
                if line.strip()
            ]
        return cls(name=name, cases=cases)

    @staticmethod
    def _to_case(item: dict, raw_dir: Path, where: str) -> EvalCase:
        """The posting text lives in raw_dir/<id>.txt, never in the dataset file."""
        if item.get("expected") is None:
            raise ValueError(f"{where} missing 'expected'")
        return EvalCase(
            id=item["id"],
            split=item["split"],
            input=(raw_dir / f"{item['id']}.txt").read_text(encoding="utf-8"),
            expected=item["expected"],
            metadata=item.get("metadata", {}),
            tags=item.get("tags", []),
        )

    def to_json(self, path: str | Path) -> None:
        path = Path(path)
        data = []
        for case in self.cases:
            item = {"id": case.id, "split": case.split}
            if case.expected is not None:
                item["expected"] = case.expected
            if case.metadata:
                item["metadata"] = case.metadata
            if case.tags:
                item["tags"] = case.tags
            data.append(item)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def stats(self) -> dict:
        all_tags = [tag for c in self.cases for tag in c.tags]
        tag_counts = {}
        for tag in all_tags:
            tag_counts[tag] = tag_counts.get(tag, 0) + 1
        return {
            "name": self.name,
            "total_cases": len(self.cases),
            "with_expected": sum(1 for c in self.cases if c.expected is not None),
            "without_expected": sum(1 for c in self.cases if c.expected is None),
            "tags": tag_counts,
        }
