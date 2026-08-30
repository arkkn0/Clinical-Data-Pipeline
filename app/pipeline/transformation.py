from __future__ import annotations

from datetime import datetime
from typing import Any

import pandas as pd


def _standardize_date(text: str) -> str:
    t = str(text).strip()
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%d-%m-%Y", "%d/%m/%Y", "%m-%d-%Y", "%m/%d/%Y"):
        try:
            dt = datetime.strptime(t, fmt)
            return dt.strftime("%Y-%m-%d")
        except ValueError:
            continue
    # If parsing fails, return as-is; validation is supposed to guard bad dates
    return t


def transform(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """
    Apply transformations:
    - Trim whitespace on all string cells
    - Normalize dates for 'dob' and 'visit_date' to YYYY-MM-DD
    - Uppercase 'diagnosis_code'
    - Cast 'lab_result' to float
    """
    if df.empty:
        cleaning_stats: dict[str, Any] = {
            "whitespace_trimmed": 0,
            "dates_standardised": 0,
            "diagnosis_codes_uppercased": 0,
            "lab_results_typed": 0,
        }
        return df.copy(), cleaning_stats

    transformed = df.copy()
    whitespace_trimmed = 0
    dates_standardised = 0
    diagnosis_codes_uppercased = 0
    lab_results_typed = 0

    # Trim whitespace for all object columns
    for col in transformed.columns:
        if transformed[col].dtype == object:
            original = transformed[col].astype(str)
            stripped = original.str.strip()
            whitespace_trimmed += int((original != stripped).sum())
            transformed[col] = stripped

    # Date normalization
    for date_col in ["dob", "visit_date"]:
        if date_col in transformed.columns:
            before = transformed[date_col].astype(str)
            after = before.apply(_standardize_date)
            dates_standardised += int((before != after).sum())
            transformed[date_col] = after

    # Uppercase diagnosis_code
    if "diagnosis_code" in transformed.columns:
        before = transformed["diagnosis_code"].astype(str)
        after = before.str.upper()
        diagnosis_codes_uppercased += int((before != after).sum())
        transformed["diagnosis_code"] = after

    # Cast lab_result
    if "lab_result" in transformed.columns:
        lab_results_typed = int(len(transformed))
        transformed["lab_result"] = transformed["lab_result"].astype(float)

    cleaning_stats = {
        "whitespace_trimmed": int(whitespace_trimmed),
        "dates_standardised": int(dates_standardised),
        "diagnosis_codes_uppercased": int(diagnosis_codes_uppercased),
        "lab_results_typed": int(lab_results_typed),
    }
    return transformed, cleaning_stats


def transform_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    # Backward-compatible wrapper for any existing callers.
    transformed_df, _ = transform(df)
    return transformed_df


__all__ = ["transform", "transform_dataframe"]

