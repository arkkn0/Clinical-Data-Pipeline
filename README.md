# Clinical Data Pipeline

A small, verifiable ETL service for synthetic clinical-style CSV data. It validates each row, standardises accepted records, explains rejected records and returns a reproducible ZIP bundle with lineage metadata.

This is a portfolio system, not a production clinical-data platform. The sample generator creates fictional records only; do not submit patient information.

## Why this version exists

The original prototype wrote every request to the same local filenames and reported a vague “automation rate.” This version replaces those behaviours with evidence that can be checked:

- request data stays in memory and concurrent requests do not share output paths;
- uploads are limited to 5 MB and must use the documented CSV schema;
- every rejected row includes machine-readable reasons;
- `manifest.json` records the input SHA-256, schema and pipeline versions, row counts, validation counts and transformation counts;
- exported text is protected against spreadsheet formula injection;
- the same input produces the same ZIP bytes;
- CI runs lint and ten tests on Python 3.11 and 3.12.

## Data flow

```text
CSV upload
  -> bounded ingestion
  -> schema and row validation
  -> deterministic transformation
  -> processed.csv + rejected.csv + manifest.json
  -> ZIP response
```

Required columns:

```text
patient_id, full_name, dob, visit_date, diagnosis_code, lab_result, doctor_id
```

Validation covers missing values, accepted date formats, numeric lab results and duplicate visits for the same patient, date and doctor. Accepted rows are whitespace-trimmed, dates are converted to `YYYY-MM-DD`, diagnosis codes are uppercased and lab results are typed as numbers.

## Run locally

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs`, or send a CSV directly:

```bash
curl -X POST http://127.0.0.1:8000/process-file \
  -F "file=@data/sample_input.csv" \
  --output pipeline-results.zip
```

Generate optional synthetic input with `python scripts/generate_data.py`.

## Verify

```bash
ruff check .
python -m pytest -q
```

The test suite covers lineage, transformations, rejection reasons, spreadsheet-safe output, reproducible archives, parallel isolation, upload bounds, API downloads, invalid schemas and service health.

## Deliberate boundaries

- No database, identity layer, durable job store or retention policy is included.
- Generated bundles are returned to the caller and are not stored by the service.
- The schema is intentionally narrow and is not FHIR-compliant.
- Passing these checks means the file conforms to this demo's rules; it does not establish clinical correctness.
