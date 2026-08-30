from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from io import BytesIO, StringIO
from typing import Any
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import pandas as pd

from .ingestion import REQUIRED_COLUMNS, read_csv_with_required_columns
from .transformation import transform
from .validation import validate_dataframe

MAX_UPLOAD_BYTES = 5 * 1024 * 1024
PIPELINE_VERSION = "2.0.0"
SCHEMA_VERSION = "clinical-style-csv/v1"


class PipelineInputError(ValueError):
    """Raised when an uploaded dataset cannot enter the pipeline safely."""


@dataclass(frozen=True)
class PipelineResult:
    archive: bytes
    manifest: dict[str, Any]


def _spreadsheet_safe(value: Any) -> Any:
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return f"'{value}"
    return value


def _safe_for_csv(frame: pd.DataFrame) -> pd.DataFrame:
    safe = frame.copy()
    for column in safe.select_dtypes(include=["object"]).columns:
        safe[column] = safe[column].map(_spreadsheet_safe)
    return safe


def _csv_bytes(frame: pd.DataFrame) -> bytes:
    buffer = StringIO()
    _safe_for_csv(frame).to_csv(buffer, index=False, lineterminator="\n")
    return buffer.getvalue().encode("utf-8")


def _write_reproducible_member(archive: ZipFile, name: str, payload: bytes) -> None:
    info = ZipInfo(name, date_time=(2024, 1, 1, 0, 0, 0))
    info.compress_type = ZIP_DEFLATED
    info.external_attr = 0o600 << 16
    archive.writestr(info, payload)


def process_csv_bytes(payload: bytes) -> PipelineResult:
    if not payload:
        raise PipelineInputError("The CSV upload is empty.")
    if len(payload) > MAX_UPLOAD_BYTES:
        raise PipelineInputError("The CSV upload exceeds the configured size limit.")

    try:
        frame, missing_columns = read_csv_with_required_columns(payload)
    except ValueError as exc:
        raise PipelineInputError(str(exc)) from exc

    if missing_columns:
        raise PipelineInputError(
            f"Missing required columns: {', '.join(missing_columns)}."
        )

    valid, rejected, counts = validate_dataframe(frame)
    processed, transformations = transform(valid)
    manifest: dict[str, Any] = {
        "pipeline_version": PIPELINE_VERSION,
        "schema_version": SCHEMA_VERSION,
        "input_sha256": hashlib.sha256(payload).hexdigest(),
        "required_columns": REQUIRED_COLUMNS,
        "counts": counts,
        "transformations": transformations,
    }

    members = {
        "manifest.json": json.dumps(
            manifest, ensure_ascii=False, indent=2, sort_keys=True
        ).encode("utf-8"),
        "processed.csv": _csv_bytes(processed),
        "rejected.csv": _csv_bytes(rejected),
    }
    archive_buffer = BytesIO()
    with ZipFile(archive_buffer, "w") as archive:
        for name in sorted(members):
            _write_reproducible_member(archive, name, members[name])

    return PipelineResult(archive=archive_buffer.getvalue(), manifest=manifest)


__all__ = [
    "MAX_UPLOAD_BYTES",
    "PipelineInputError",
    "PipelineResult",
    "process_csv_bytes",
]
