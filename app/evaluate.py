from __future__ import annotations

import json
import statistics
import time
from pathlib import Path
from typing import Any

from app.detection import DETECTOR_VERSION, find_matches


def _spans(items: list[dict[str, Any]]) -> set[tuple[str, int, int]]:
    return {(item["entity"], item["start"], item["end"]) for item in items}


def evaluate(dataset_path: Path, split: str = "test") -> dict[str, Any]:
    if split not in {"test", "calibration", "stress", "all"}:
        raise ValueError(f"Unsupported dataset split: {split}")

    true_positives = 0
    false_positives = 0
    false_negatives = 0
    sample_count = 0
    clean_sample_count = 0
    clean_samples_with_false_positives = 0
    reviewed = {
        "samples": 0,
        "true_positive": 0,
        "false_positive": 0,
        "false_negative": 0,
        "clean_samples": 0,
        "clean_samples_with_false_positives": 0,
    }
    latencies_ms: list[float] = []
    entity_counts: dict[str, dict[str, int]] = {}

    with dataset_path.open(encoding="utf-8") as dataset_file:
        for line_number, line in enumerate(dataset_file, start=1):
            if not line.strip():
                continue
            sample = json.loads(line)
            if split != "all" and sample.get("split") != split:
                continue
            sample_count += 1
            expected = _spans(sample["entities"])

            started = time.perf_counter()
            detected = find_matches(sample["text"])
            latencies_ms.append((time.perf_counter() - started) * 1000)
            actual = {
                (match.entity, match.start, match.end)
                for match in detected
            }

            sample_tp = expected & actual
            sample_fp = actual - expected
            sample_fn = expected - actual
            if sample.get("corpus") == "reviewed":
                reviewed["samples"] += 1
                reviewed["true_positive"] += len(sample_tp)
                reviewed["false_positive"] += len(sample_fp)
                reviewed["false_negative"] += len(sample_fn)
                if not expected:
                    reviewed["clean_samples"] += 1
                    reviewed["clean_samples_with_false_positives"] += bool(sample_fp)
            if "negative" in sample.get("tags", []):
                clean_sample_count += 1
                clean_samples_with_false_positives += bool(sample_fp)
            true_positives += len(sample_tp)
            false_positives += len(sample_fp)
            false_negatives += len(sample_fn)

            for entity, _, _ in expected | actual:
                counts = entity_counts.setdefault(
                    entity, {"true_positive": 0, "false_positive": 0, "false_negative": 0}
                )
                counts["true_positive"] += sum(1 for item in sample_tp if item[0] == entity)
                counts["false_positive"] += sum(1 for item in sample_fp if item[0] == entity)
                counts["false_negative"] += sum(1 for item in sample_fn if item[0] == entity)

            if any(start < 0 or end > len(sample["text"]) for _, start, end in expected):
                raise ValueError(f"Invalid entity span on dataset line {line_number}")

    precision = true_positives / (true_positives + false_positives) if true_positives + false_positives else 0.0
    recall = true_positives / (true_positives + false_negatives) if true_positives + false_negatives else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    reviewed_precision = (
        reviewed["true_positive"] / (reviewed["true_positive"] + reviewed["false_positive"])
        if reviewed["true_positive"] + reviewed["false_positive"]
        else 0.0
    )
    reviewed_recall = (
        reviewed["true_positive"] / (reviewed["true_positive"] + reviewed["false_negative"])
        if reviewed["true_positive"] + reviewed["false_negative"]
        else 0.0
    )
    reviewed_f1 = (
        2 * reviewed_precision * reviewed_recall / (reviewed_precision + reviewed_recall)
        if reviewed_precision + reviewed_recall
        else 0.0
    )

    for counts in entity_counts.values():
        tp, fp, fn = counts["true_positive"], counts["false_positive"], counts["false_negative"]
        counts["precision"] = tp / (tp + fp) if tp + fp else 0.0
        counts["recall"] = tp / (tp + fn) if tp + fn else 0.0
        p, r = counts["precision"], counts["recall"]
        counts["f1"] = 2 * p * r / (p + r) if p + r else 0.0

    ordered_latencies = sorted(latencies_ms)
    p95_index = max(0, int(0.95 * len(ordered_latencies) + 0.999) - 1)
    return {
        "dataset_version": "3.0.0",
        "detector_version": DETECTOR_VERSION,
        "split": split,
        "total_samples": sample_count,
        "entity_metrics": entity_counts,
        "overall_precision": precision,
        "overall_recall": recall,
        "overall_f1": f1,
        "false_positive_rate_on_clean_samples": (
            clean_samples_with_false_positives / clean_sample_count
            if clean_sample_count
            else 0.0
        ),
        "false_positive_count": false_positives,
        "reviewed_cases": {
            **reviewed,
            "precision": reviewed_precision,
            "recall": reviewed_recall,
            "f1": reviewed_f1,
            "false_positive_rate_on_clean_samples": (
                reviewed["clean_samples_with_false_positives"] / reviewed["clean_samples"]
                if reviewed["clean_samples"]
                else 0.0
            ),
        },
        "latency_p50_ms": statistics.median(latencies_ms) if latencies_ms else 0.0,
        "latency_p95_ms": ordered_latencies[p95_index] if ordered_latencies else 0.0,
    }


def check_thresholds(
    report: dict[str, Any],
    minimum_precision: float,
    minimum_recall: float,
    minimum_reviewed_f1: float | None,
) -> list[str]:
    failures = []
    for metric, minimum in (
        ("overall_precision", minimum_precision),
        ("overall_recall", minimum_recall),
    ):
        if report[metric] < minimum:
            failures.append(f"{metric} {report[metric]:.3f} is below {minimum:.3f}")

    if minimum_reviewed_f1 is not None:
        if report["reviewed_cases"]["samples"] == 0:
            failures.append("reviewed F1 threshold requested but this split has no reviewed cases")
        else:
            reviewed_f1 = report["reviewed_cases"]["f1"]
            if reviewed_f1 < minimum_reviewed_f1:
                failures.append(
                    f"reviewed F1 {reviewed_f1:.3f} is below {minimum_reviewed_f1:.3f}"
                )
    return failures


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# DPDP Shield Benchmark",
        "",
        f"- Dataset version: `{report['dataset_version']}`",
        f"- Detector version: `{report['detector_version']}`",
        f"- Split: `{report['split']}`",
        f"- Samples: {report['total_samples']}",
        f"- Overall precision: {report['overall_precision']:.3f}",
        f"- Overall recall: {report['overall_recall']:.3f}",
        f"- Overall F1: {report['overall_f1']:.3f}",
        f"- False-positive rate on clean samples: {report['false_positive_rate_on_clean_samples']:.3f}",
        f"- Latency p50: {report['latency_p50_ms']:.3f} ms",
        f"- Latency p95: {report['latency_p95_ms']:.3f} ms",
        "",
        "## Manually curated review cases",
        "",
        f"- Samples: {report['reviewed_cases']['samples']}",
        f"- Precision / recall / F1: "
        f"{report['reviewed_cases']['precision']:.3f} / "
        f"{report['reviewed_cases']['recall']:.3f} / "
        f"{report['reviewed_cases']['f1']:.3f}",
        f"- False positives / missed entities: "
        f"{report['reviewed_cases']['false_positive']} / "
        f"{report['reviewed_cases']['false_negative']}",
        f"- False-positive rate on reviewed clean samples: "
        f"{report['reviewed_cases']['false_positive_rate_on_clean_samples']:.3f}",
        "",
        "| Entity | Precision | Recall | F1 | TP | FP | FN |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for entity, metrics in sorted(report["entity_metrics"].items()):
        lines.append(
            f"| {entity} | {metrics['precision']:.3f} | {metrics['recall']:.3f} "
            f"| {metrics['f1']:.3f} | {metrics['true_positive']} "
            f"| {metrics['false_positive']} | {metrics['false_negative']} |"
        )
    return "\n".join(lines) + "\n"
