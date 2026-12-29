import json

from app.evaluate import evaluate
from app.detection import find_matches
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
