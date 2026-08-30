from __future__ import annotations

import hashlib
import io
import json
from concurrent.futures import ThreadPoolExecutor
from zipfile import ZipFile

import pandas as pd
from fastapi.testclient import TestClient

from app.main import app
from app.pipeline.service import MAX_UPLOAD_BYTES, process_csv_bytes

HEADER = "patient_id,full_name,dob,visit_date,diagnosis_code,lab_result,doctor_id\n"
VALID_ROW = "P001,Ada Lovelace,1815/12/10,2026-03-01,e11.9,5.4,D001\n"


def _read_bundle(payload: bytes) -> tuple[dict, pd.DataFrame, pd.DataFrame]:
    with ZipFile(io.BytesIO(payload)) as archive:
        manifest = json.loads(archive.read("manifest.json"))
        processed = pd.read_csv(io.BytesIO(archive.read("processed.csv")), dtype=str)
        rejected = pd.read_csv(io.BytesIO(archive.read("rejected.csv")), dtype=str)
    return manifest, processed, rejected


def test_pipeline_records_lineage_and_transforms_valid_rows() -> None:
    payload = (HEADER + VALID_ROW).encode()
    result = process_csv_bytes(payload)
    manifest, processed, rejected = _read_bundle(result.archive)

    assert manifest["input_sha256"] == hashlib.sha256(payload).hexdigest()
    assert manifest["counts"]["processed_rows"] == 1
    assert manifest["counts"]["rejected_rows"] == 0
    assert processed.loc[0, "dob"] == "1815-12-10"
    assert processed.loc[0, "diagnosis_code"] == "E11.9"
    assert rejected.empty


def test_pipeline_explains_each_rejected_row() -> None:
    invalid = "P002,,not-a-date,2026-03-01,e11.9,not-a-number,D001\n"
    duplicate = VALID_ROW
    result = process_csv_bytes((HEADER + VALID_ROW + duplicate + invalid).encode())
    manifest, processed, rejected = _read_bundle(result.archive)

    assert len(processed) == 1
    assert len(rejected) == 2
    assert manifest["counts"]["rejection_reasons"] == {
        "dob:invalid_date": 1,
        "duplicate_record": 1,
        "full_name:missing": 1,
        "lab_result:not_numeric": 1,
    }


def test_csv_exports_escape_spreadsheet_formulas() -> None:
    row = "P003,=HYPERLINK(\"bad\"),1815-12-10,2026-03-01,e11.9,5.4,D001\n"
    result = process_csv_bytes((HEADER + row).encode())
    _, processed, _ = _read_bundle(result.archive)
    assert processed.loc[0, "full_name"].startswith("'=")


def test_archive_is_reproducible_for_identical_input() -> None:
    payload = (HEADER + VALID_ROW).encode()
    assert process_csv_bytes(payload).archive == process_csv_bytes(payload).archive


def test_parallel_runs_do_not_share_artifacts() -> None:
    payloads = [
        (HEADER + VALID_ROW.replace("P001", f"P{index:03}")).encode()
        for index in range(1, 17)
    ]
    with ThreadPoolExecutor(max_workers=8) as executor:
        archives = list(executor.map(lambda data: process_csv_bytes(data).archive, payloads))
    hashes = {hashlib.sha256(archive).hexdigest() for archive in archives}
    assert len(hashes) == len(payloads)


def test_api_returns_a_zip_bundle_and_counts() -> None:
    response = TestClient(app).post(
        "/process-file",
        files={"file": ("sample.csv", (HEADER + VALID_ROW).encode(), "text/csv")},
    )
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/zip"
    assert response.headers["x-processed-rows"] == "1"
    assert _read_bundle(response.content)[0]["counts"]["total_rows"] == 1


def test_api_rejects_wrong_extension() -> None:
    response = TestClient(app).post(
        "/process-file",
        files={"file": ("sample.txt", b"not csv", "text/plain")},
    )
    assert response.status_code == 400


def test_api_rejects_missing_columns_without_leaking_paths() -> None:
    response = TestClient(app).post(
        "/process-file",
        files={"file": ("sample.csv", b"patient_id\nP001\n", "text/csv")},
    )
    assert response.status_code == 400
    assert "Missing required columns" in response.json()["detail"]
    assert "C:\\" not in response.text


def test_api_rejects_oversized_uploads() -> None:
    response = TestClient(app).post(
        "/process-file",
        files={"file": ("large.csv", b"x" * (MAX_UPLOAD_BYTES + 1), "text/csv")},
    )
    assert response.status_code == 413


def test_health_identifies_service() -> None:
    response = TestClient(app).get("/health")
    assert response.json() == {"status": "ok", "service": "clinical-data-pipeline"}
