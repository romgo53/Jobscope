"""Assemble the label files into a golden set: python -m evals.datasets.build_golden"""

import json
from pathlib import Path

HERE = Path(__file__).parent


def build(labels_dir: Path, out_path: Path) -> int:
    """Write one line per label file, in the shape Dataset.from_jsonl expects."""
    lines = []
    for path in sorted(labels_dir.glob("*.json")):
        label = json.loads(path.read_text(encoding="utf-8"))
        case = {
            "id": label["id"],
            "split": label["split"],
            "expected": label["labels"],
            "metadata": {"source_url": label["source_url"]},
        }
        lines.append(json.dumps(case, ensure_ascii=False) + "\n")
    # "x" refuses to overwrite: a published golden version never changes.
    with open(out_path, "x", encoding="utf-8", newline="\n") as f:
        f.writelines(lines)
    return len(lines)


if __name__ == "__main__":
    out = HERE / "golden_v1.jsonl"
    print(f"Wrote {build(HERE / 'labels', out)} cases to {out}")
