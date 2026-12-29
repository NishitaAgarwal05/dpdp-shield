# DPDP Shield

DPDP Shield is a privacy-guard API that detects and redacts Aadhaar-like numbers, PAN identifiers, UPI IDs, and Indian phone numbers in synthetic or user-provided text.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload
```

Local runs use SQLite by default. Set `DPDP_DATABASE_URL` to switch databases.
Open:

- API docs: http://localhost:8000/docs
- Health: http://localhost:8000/health/live

## Run with Docker

```bash
docker compose up --build
```

Compose starts PostgreSQL, runs Alembic migrations, then starts the API and UI.
The API will run at http://localhost:8000 and the demo UI at http://localhost:3000.
The Compose password default is for local development only; set
`DPDP_DB_PASSWORD` to a local URL-safe password if overriding it.

## Persistence and privacy

Successful shield requests persist an audit record containing the request ID,
policy, decision, detector version, latency, timestamp, and entity counts.
Raw input text, redacted output text, matched values, and character spans are
not stored. `/health/ready` checks database connectivity.

## Free-tier deployment target

The proposed $0 setup is Railway Free for the API and PostgreSQL, plus Vercel
Hobby for the UI. On Railway, connect this repository, add PostgreSQL, set
`DPDP_DATABASE_URL` from the database service's `DATABASE_URL`, and configure
the pre-deploy command `alembic upgrade head` with healthcheck `/health/ready`.
On Vercel, use `web` as the root directory and set server-side
`DPDP_API_URL` to the Railway API's HTTPS domain.

Railway's free resource allowance can run out; services sleep while idle and
stop when the allowance is exhausted. No paid resources should be enabled for
this deployment. Configure these settings in the Railway dashboard; the old
Railway config-as-code file format is being retired.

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
