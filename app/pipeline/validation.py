from __future__ import annotations

from typing import Dict, List, Tuple
import pandas as pd
from datetime import datetime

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


def validate_dataframe(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, int]]:
    """
    Validate the dataframe.

    Returns:
        processed_df: rows passing validation (original values retained; transformation happens later)
        rejected_df: rows failing validation with a 'rejection_reasons' column (semicolon-delimited)
        summary: counts for reporting
    """
    if df.empty:
        return df.copy(), df.copy(), {
            "total_rows": 0,
            "processed_rows": 0,
            "rejected_rows": 0,
            "duplicates": 0,
        }

    working = df.copy()
    reasons: List[List[str]] = [[] for _ in range(len(working))]

    # Required non-empty checks
    for col in REQUIRED_NON_EMPTY_COLUMNS:
        mask = working[col].astype(str).str.strip() == ""
        for idx in working.index[mask]:
            reasons[list(working.index).index(idx)].append(f"{col}:missing")

    # Date format checks
    for col in DATE_COLUMNS:
        mask = ~working[col].apply(_is_valid_date)
        for idx in working.index[mask]:
            reasons[list(working.index).index(idx)].append(f"{col}:invalid_date")

    # Numeric checks
    for col in NUMERIC_COLUMNS:
        mask = ~working[col].apply(_is_numeric)
        for idx in working.index[mask]:
            reasons[list(working.index).index(idx)].append(f"{col}:not_numeric")

    # Duplicate detection
    duplicate_mask = working.duplicated(subset=DUPLICATE_SUBSET, keep="first")

    # Assign duplicate reason
    for idx in working.index[duplicate_mask]:
        reasons[list(working.index).index(idx)].append("duplicate_record")

    # Build rejected and processed sets
    rejection_reason_strings: List[str] = [";".join(r) if r else "" for r in reasons]
    working["rejection_reasons"] = rejection_reason_strings

    rejected_df = working[working["rejection_reasons"].astype(str).str.len() > 0].copy()
    processed_df = working[working["rejection_reasons"].astype(str).str.len() == 0].copy()

    summary = {
        "total_rows": int(len(working)),
        "processed_rows": int(len(processed_df)),
        "rejected_rows": int(len(rejected_df)),
        "duplicates": int(duplicate_mask.sum()),
    }
    return processed_df.drop(columns=["rejection_reasons"]), rejected_df, summary


__all__ = ["validate_dataframe", "DATE_COLUMNS", "NUMERIC_COLUMNS", "DUPLICATE_SUBSET"]

