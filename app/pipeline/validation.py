from __future__ import annotations

from datetime import datetime
from typing import Any

import pandas as pd

from .ingestion import REQUIRED_COLUMNS

DATE_COLUMNS = ["dob", "visit_date"]
NUMERIC_COLUMNS = ["lab_result"]
REQUIRED_NON_EMPTY_COLUMNS = REQUIRED_COLUMNS  # all required must be non-empty
DUPLICATE_SUBSET = ["patient_id", "visit_date", "doctor_id"]


def _is_valid_date(value: str) -> bool:
    if value is None:
        return False
    text = str(value).strip()
    if text == "":
        return False
    # Accept several common formats, later transformation will standardize
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%d-%m-%Y", "%d/%m/%Y", "%m-%d-%Y", "%m/%d/%Y"):
        try:
            datetime.strptime(text, fmt)
            return True
        except ValueError:
            continue
    return False


def _is_numeric(value: str) -> bool:
    try:
        float(str(value).strip())
        return True
    except Exception:
        return False


def validate_dataframe(
    df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """
    Validate the dataframe.

    Returns:
        processed_df: rows passing validation; original values are retained until transformation
        rejected_df: rows failing validation with a 'rejection_reasons' column (semicolon-delimited)
        summary: counts for reporting
    """
    if df.empty:
        return df.copy(), df.copy(), {
            "total_rows": 0,
            "processed_rows": 0,
            "rejected_rows": 0,
            "duplicate_rows": 0,
            "rejection_reasons": {},
        }

    working = df.copy()
    reasons: list[list[str]] = [[] for _ in range(len(working))]
    positions = {index: position for position, index in enumerate(working.index)}

    # Required non-empty checks
    for col in REQUIRED_NON_EMPTY_COLUMNS:
        mask = working[col].astype(str).str.strip() == ""
        for idx in working.index[mask]:
            reasons[positions[idx]].append(f"{col}:missing")

    # Date format checks
    for col in DATE_COLUMNS:
        mask = (working[col].astype(str).str.strip() != "") & ~working[col].apply(_is_valid_date)
        for idx in working.index[mask]:
            reasons[positions[idx]].append(f"{col}:invalid_date")

    # Numeric checks
    for col in NUMERIC_COLUMNS:
        mask = (working[col].astype(str).str.strip() != "") & ~working[col].apply(_is_numeric)
        for idx in working.index[mask]:
            reasons[positions[idx]].append(f"{col}:not_numeric")

    # Duplicate detection
    duplicate_mask = working.duplicated(subset=DUPLICATE_SUBSET, keep="first")

    # Assign duplicate reason
    for idx in working.index[duplicate_mask]:
        reasons[positions[idx]].append("duplicate_record")

    # Build rejected and processed sets
    rejection_reason_strings = [";".join(row_reasons) for row_reasons in reasons]
    working["rejection_reasons"] = rejection_reason_strings

    rejected_df = working[working["rejection_reasons"].astype(str).str.len() > 0].copy()
    processed_df = working[working["rejection_reasons"].astype(str).str.len() == 0].copy()

    reason_counts: dict[str, int] = {}
    for row_reasons in reasons:
        for reason in row_reasons:
            reason_counts[reason] = reason_counts.get(reason, 0) + 1

    summary: dict[str, Any] = {
        "total_rows": int(len(working)),
        "processed_rows": int(len(processed_df)),
        "rejected_rows": int(len(rejected_df)),
        "duplicate_rows": int(duplicate_mask.sum()),
        "rejection_reasons": dict(sorted(reason_counts.items())),
    }
    return processed_df.drop(columns=["rejection_reasons"]), rejected_df, summary


__all__ = ["validate_dataframe", "DATE_COLUMNS", "NUMERIC_COLUMNS", "DUPLICATE_SUBSET"]

