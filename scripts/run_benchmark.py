from __future__ import annotations

import argparse
import json
from pathlib import Path

from app.evaluate import evaluate, render_markdown


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate DPDP Shield against labeled JSONL.")
    parser.add_argument(
        "--dataset",
        type=Path,
        default=Path("data/synthetic/v2.jsonl"),
    )
    parser.add_argument("--output-dir", type=Path, default=Path("data/benchmarks"))
    args = parser.parse_args()

    if not args.dataset.is_file():
        parser.error(f"Dataset does not exist: {args.dataset}")

    report = evaluate(args.dataset)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "latest.json").write_text(
        json.dumps(report, indent=2) + "\n",
        encoding="utf-8",
    )
    (args.output_dir / "latest.md").write_text(
        render_markdown(report),
        encoding="utf-8",
    )
    print(render_markdown(report))


if __name__ == "__main__":
    main()
