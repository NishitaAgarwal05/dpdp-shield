# DPDP Shield Dataset Review

## Corpus v3

Generated with:

```bash
.venv/bin/python -m app.generate_dataset
.venv/bin/python scripts/run_benchmark.py
```

`data/synthetic/v3.jsonl` contains 1,270 synthetic samples:

- 250 Aadhaar-like positive samples
- 250 PAN positive samples, including lowercase variants
- 250 UPI positive samples across common provider handles
- 250 phone positive samples with local, country-code, space, and hyphen formats
- 250 generated clean/negative samples
- 20 separately authored, manually curated edge cases (10 positive and 10 negative)
- Deterministic `test`, `calibration`, and `stress` partitions

The manually curated cases are kept in `app/reviewed_cases.py`, separately from
the generated template loop. They cover formatted identifiers, mixed Hinglish
context, ordinary email addresses, incomplete or embedded PAN-like text,
reference numbers, dates, and phone-like extensions.

## Review Findings and Changes

The first run surfaced these issues:

1. Lowercase PAN values were missed. PAN recognition now matches case-insensitively.
2. Phone spans included a trailing separator in country-code formats. The phone
   pattern now consumes separators only when followed by another digit.
3. Ordinary email addresses were being categorized as UPI IDs. UPI recognition
   now limits the handle suffix to a documented set of common providers.

The benchmark runner defaults to the `test` split and CI requires at least
`0.98` overall precision/recall and `0.98` F1 on manually curated cases.
Calibration/stress and full-corpus runs can be selected with `--split`.

The current benchmark reports exact-span precision/recall/F1 of `1.000` on this
synthetic corpus, including 20 manually curated cases. The regression test
compares every curated case's expected spans with detector output.

## Limits

- The 1,250 generated examples are deterministic templates, not a representative
  sample of real messages.
- The deterministic partitions share generated templates and are not an
  independent or out-of-distribution holdout.
- The 20 manually authored cases are a small review set, not a third-party
  annotation or independent human audit.
- The UPI provider suffix allowlist can miss valid providers not listed.
- This benchmark does not establish legal compliance or real-world accuracy.
- Latency is an in-process detector measurement, not end-to-end API latency.
- No real personal identifiers are included.

Before using benchmark metrics in a resume, expand and obtain independent
annotation of a larger, diverse synthetic test set, and keep it separate from
detector tuning.
