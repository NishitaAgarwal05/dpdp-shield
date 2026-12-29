from __future__ import annotations

import argparse
import json
from pathlib import Path

from app.evaluate import check_thresholds, evaluate, render_markdown


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate DPDP Shield against labeled JSONL.")
    parser.add_argument(
        "--dataset",
        type=Path,
        default=Path("data/synthetic/v3.jsonl"),
    )
    parser.add_argument(
        "--split",
        choices=["test", "calibration", "stress", "all"],
        default="test",
    )
    parser.add_argument("--output-dir", type=Path, default=Path("data/benchmarks"))
    parser.add_argument("--min-precision", type=float, default=0.98)
    parser.add_argument("--min-recall", type=float, default=0.98)
    parser.add_argument("--min-reviewed-f1", type=float)
    args = parser.parse_args()

    if not args.dataset.is_file():
        parser.error(f"Dataset does not exist: {args.dataset}")

    report = evaluate(args.dataset, split=args.split)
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
    failures = check_thresholds(
        report,
        minimum_precision=args.min_precision,
        minimum_recall=args.min_recall,
        minimum_reviewed_f1=args.min_reviewed_f1,
    )
    if failures:
        parser.exit(1, "Benchmark threshold failure:\n- " + "\n- ".join(failures) + "\n")


if __name__ == "__main__":
    main()
