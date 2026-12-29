# DPDP Shield

DPDP Shield is a privacy-guard API that detects and redacts Aadhaar-like numbers, PAN identifiers, UPI IDs, and Indian phone numbers in synthetic or user-provided text.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
uvicorn app.main:app --reload
```

Open:

- API docs: http://localhost:8000/docs
- Health: http://localhost:8000/health/live

## Run with Docker

```bash
docker compose up --build
```

The API will run at http://localhost:8000 and the demo UI at http://localhost:3000.

## Test

```bash
pytest
```

The current test suite contains API and detector tests.

## Synthetic benchmark

Generate a deterministic dataset of synthetic Hinglish examples and run the
exact-span test benchmark:

```bash
.venv/bin/python -m app.generate_dataset
.venv/bin/python scripts/run_benchmark.py
```

The dataset has deterministic `test`, `calibration`, and `stress` splits.
Run a specific split with `--split calibration` or `--split stress`, or run all
samples with `--split all`. The default test command enforces 0.98 minimum
precision and recall; CI also enforces 0.98 F1 on manually curated cases.

The runner writes `data/benchmarks/latest.json` and `data/benchmarks/latest.md`.
No samples contain real identifiers. The benchmark includes generated cases
and a separate small set of manually curated edge cases. Results are still
synthetic and are not evidence of real-world detection accuracy.
See [DATASET-REVIEW.md](./DATASET-REVIEW.md) for case coverage, findings, and
limitations.

## Example

```bash
curl -X POST http://localhost:8000/api/v1/shield \
  -H "Content-Type: application/json" \
  -d '{"text":"mera PAN ABCDE1234F hai","policy":"redact"}'
```
