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

The proposed ongoing $0 setup is Render Free for the API and UI, plus Neon Free
for PostgreSQL. Railway showed a Limited Trial Plan (30 days or $5 credits), so
it is not being used as the ongoing host. Render's free web services sleep
after 15 minutes idle and can take about a minute to wake. The 750 monthly
instance hours are shared across the workspace's free web services. The
connected Render Hobby workspace has no card on file and shows 5 GB included
bandwidth and 500 pipeline minutes. Do not add a payment method or enable
spend limits; overages should suspend rather than bill.

Use Neon Free rather than Render's Free Postgres, which expires after 30 days.
Neon Free currently includes 100 CU-hours, 1 GB of database storage, and 5 GB
of public network transfer per project each month. Its compute scales to zero
after five minutes of inactivity. Monitor these limits; quota exhaustion can
suspend compute or reject writes that increase storage.

The API is deployed on Render Free at
https://dpdp-shield-pyv4.onrender.com. Its health check is `/health/ready`;
the endpoint returned HTTP 200 after deployment. The Render Docker Command
runs migrations before Uvicorn:

```sh
/bin/sh -c alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

`DPDP_DATABASE_URL` is configured in Render from Neon's pooled connection URL;
the credential is not stored in this repository. The Next.js UI is live at
https://dpdp-shield-web.onrender.com with `web` as its root directory and
server-side `DPDP_API_URL` set to the API's HTTPS domain. Render sets
`HOSTNAME=0.0.0.0` so Next.js binds to the service interface. Both services
share the workspace's free allowance. This is a hobby demo, not production
hosting; use synthetic examples only and never submit real personal data. The
API has a process-wide limit of 60 requests per minute. This low-traffic
safeguard resets on restart and is not a production-grade DDoS defense.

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
