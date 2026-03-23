# 🏥 Clinical Data Pipeline

A modular, automated ETL pipeline for structured clinical data — built with **Python**, **FastAPI**, and **Pandas**.

Ingests raw CSV records, applies validation rules, transforms and standardises the data, and outputs clean files with a full audit trail.

---

## 📌 Project Overview

Clinical datasets are often messy: inconsistent date formats, missing fields, non-numeric lab results, and duplicate records.  
This pipeline automates the full cleaning workflow so that downstream analysis starts from verified, standardised data.

```
CSV Input ──► Ingestion ──► Validation ──► Transformation ──► Output
                                │                                │
                           rejected.csv                  processed.csv
                                                          summary.json
                                                          pipeline.log
```

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Language | Python 3.11 |
| API Framework | FastAPI |
| Data Processing | Pandas |
| Synthetic Data | Faker |
| Server | Uvicorn |

---

## 📂 Project Structure

```
clinical-data-pipeline/
├── app/
│   ├── main.py                  # FastAPI app, logging setup
│   └── pipeline/
│       ├── ingestion.py         # CSV loading, column validation
│       ├── validation.py        # Per-record rule engine
│       ├── transformation.py    # Cleaning and standardisation
│       └── output.py            # File writing, summary generation
├── scripts/
│   └── generate_data.py         # Generates 1,100 synthetic records
├── data/
│   └── sample_input.csv         # Generated input file
├── output/                      # Created at runtime
│   ├── processed.csv
│   ├── rejected.csv
│   └── summary.json
├── logs/
│   └── pipeline.log             # Created at runtime
└── requirements.txt
```

---

## 🗂️ Data Schema

| Field | Type | Description |
|-------|------|-------------|
| `patient_id` | string | Unique patient identifier (e.g. P00042) |
| `full_name` | string | Patient full name |
| `dob` | date | Date of birth |
| `visit_date` | date | Date of clinical visit |
| `diagnosis_code` | string | ICD-10 diagnosis code (e.g. E11.9) |
| `lab_result` | float | Numeric lab measurement |
| `doctor_id` | string | Attending doctor identifier |

---

## ✅ Validation Rules

Each record is evaluated against five rules. Records failing any rule are written to `rejected.csv` with the specific error reason.

| Rule | Detail |
|------|--------|
| Required fields | All 7 fields must be non-empty |
| Valid date format | `dob` and `visit_date` must be parseable dates |
| Diagnosis code present | Must not be blank |
| Lab result numeric | Must be convertible to float |
| Duplicate detection | Same `patient_id` + `visit_date` pair is rejected |

---

## 🔄 Transformation Logic

Applied to all records that pass validation:

| Operation | Detail |
|-----------|--------|
| Trim whitespace | All string fields stripped of leading/trailing spaces |
| Standardise dates | `dob` and `visit_date` → `YYYY-MM-DD` format |
| Uppercase diagnosis codes | e.g. `e11.9` → `E11.9` |
| Type coercion | `lab_result` cast to float |

---

## 📤 Output Files

| File | Description |
|------|-------------|
| `output/processed.csv` | Clean, transformed records ready for analysis |
| `output/rejected.csv` | Failed records with a `validation_errors` column explaining why |
| `output/summary.json` | Run statistics including record counts and cleaning automation metrics |
| `logs/pipeline.log` | Timestamped log of every pipeline stage |

### Sample `summary.json`

```json
{
  "run_timestamp": "2024-06-01T10:23:45Z",
  "source_file": "sample_input.csv",
  "total_records": 1100,
  "valid_records": 1000,
  "rejected_records": 100,
  "pass_rate_pct": 90.9,
  "cleaning_automation": {
    "whitespace_trimmed": 1000,
    "dates_standardised": 1685,
    "diagnosis_codes_uppercased": 1000,
    "lab_results_converted": 1000,
    "total_fields_auto_cleaned": 2685,
    "total_fields_processed": 7000,
    "auto_cleaning_rate_pct": 38.36,
    "note": "Fields that required manual cleaning but were handled automatically"
  }
}
```

---

## 📋 Logging & Error Handling

- **File-level**: `try/except` in the API handler returns HTTP 500 with the error message if the pipeline fails
- **Record-level**: Each rejected record is written to `rejected.csv` with a human-readable `validation_errors` field
- **Stage-level**: Every pipeline stage logs entry, record counts, and completion to `logs/pipeline.log`
- **Format**: `YYYY-MM-DD HH:MM:SS [LEVEL] [STAGE] message`

---

## 🚀 Quick Start

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/clinical-data-pipeline.git
cd clinical-data-pipeline
```

### 2. Create and activate environment

```bash
# Using conda (recommended)
conda create -n clinical python=3.11
conda activate clinical

# Or using venv
python -m venv venv
source venv/bin/activate  # Mac/Linux
venv\Scripts\activate     # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Generate 1,100 sample records

```bash
python scripts/generate_data.py
# ✅ Generated 1100 records → data/sample_input.csv
```

### 5. Start the API

```bash
uvicorn app.main:app --reload
```

### 6. Open the interactive docs

```
http://127.0.0.1:8000/docs
```

---

## 🔌 API Endpoints

### `GET /health`
Returns service status.

```json
{ "status": "ok", "service": "clinical-data-pipeline" }
```

### `POST /process-file`
Upload a CSV file and run the full pipeline.

**Request:** `multipart/form-data` with field `file` (CSV)  
**Response:** `summary.json` contents as JSON

```bash
curl -X POST http://127.0.0.1:8000/process-file \
  -F "file=@data/sample_input.csv"
```

---

## 📊 Key Achievements

| Claim | Evidence |
|-------|----------|
| **Processed 1,100+ records** | `summary.json → total_records: 1100` on every run |
| **Automated data cleaning across 1,000+ records** | `summary.json → cleaning_automation` shows field-level counts |
| **~38% automated cleaning rate** | Measured from `total_fields_auto_cleaned / total_fields_processed` |
| **Modular pipeline architecture** | Three independent modules: `ingestion.py`, `validation.py`, `transformation.py` |
| **Logging and error handling** | `pipeline.log` + `rejected.csv` with per-record error reasons |

---

## 📄 License

MIT
