from __future__ import annotations

from typing import List, Tuple
import pandas as pd


REQUIRED_COLUMNS: List[str] = [
    "patient_id",
    "full_name",
    "dob",
    "visit_date",
    "diagnosis_code",
    "lab_result",
    "doctor_id",
]


def read_csv_with_required_columns(csv_path: str) -> Tuple[pd.DataFrame, List[str]]:
    """
    Read a CSV file into a pandas DataFrame and verify that all required columns exist.

    Returns:
        df: DataFrame loaded from csv_path (may be empty if file is empty)
        missing_columns: list of missing required column names
    """
    try:
        df = pd.read_csv(csv_path, dtype=str, keep_default_na=False)
    except Exception as exc:
        raise RuntimeError(f"Failed to read CSV at {csv_path}: {exc}") from exc

    # Ensure all columns exist; treat everything as string initially to avoid parsing surprises
    df.columns = [str(c).strip() for c in df.columns]
    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    return df, missing


__all__ = ["REQUIRED_COLUMNS", "read_csv_with_required_columns"]

