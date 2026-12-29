import json

from app.evaluate import check_thresholds, evaluate
from app.detection import find_matches
from app.generate_dataset import build_dataset
from app.reviewed_cases import build_reviewed_cases


def test_evaluate_reports_exact_span_metrics(tmp_path):
    text = "PAN ABCDE1234F"
    start = text.index("ABCDE1234F")
    dataset = tmp_path / "samples.jsonl"
    dataset.write_text(
        json.dumps(
            {
                "id": "sample-1",
                "text": text,
                "entities": [{"entity": "pan", "start": start, "end": start + 10}],
                "split": "test",
            }
        )
        + "\n"
        + json.dumps(
            {
                "id": "sample-2",
                "text": "ordinary clean text",
                "entities": [],
                "split": "calibration",
            }
        )
        + "\n",
        encoding="utf-8",
    )

    report = evaluate(dataset)

    assert report["total_samples"] == 1
    assert report["overall_precision"] == 1
    assert report["overall_recall"] == 1
    assert report["overall_f1"] == 1
    assert report["split"] == "test"

    all_report = evaluate(dataset, split="all")
    assert all_report["total_samples"] == 2


def test_threshold_check_reports_regressions():
    report = {
        "overall_precision": 0.97,
        "overall_recall": 0.99,
        "reviewed_cases": {"samples": 1, "f1": 0.96},
    }

    failures = check_thresholds(report, 0.98, 0.98, 0.98)

    assert len(failures) == 2
    assert any("overall_precision" in failure for failure in failures)
    assert any("reviewed F1" in failure for failure in failures)


def test_manually_curated_cases_match_expected_spans():
    cases = build_reviewed_cases()
    assert len(cases) == 20
    for case in cases:
        expected = {
            (entity["entity"], entity["start"], entity["end"])
            for entity in case["entities"]
        }
        actual = {
            (match.entity, match.start, match.end)
            for match in find_matches(case["text"])
        }
        assert actual == expected, case["id"]


def test_generated_dataset_has_reproducible_nonempty_splits():
    samples = build_dataset()
    splits = {sample["split"] for sample in samples}

    assert len(samples) == 1270
    assert splits == {"test", "calibration", "stress"}
