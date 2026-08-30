from __future__ import annotations

import csv
from io import StringIO
from typing import BinaryIO

import pandas as pd

REQUIRED_COLUMNS: list[str] = [
    "patient_id",
    "full_name",
    "dob",
    "visit_date",
    "diagnosis_code",
    "lab_result",
    "doctor_id",
]


def read_csv_with_required_columns(source: bytes | BinaryIO) -> tuple[pd.DataFrame, list[str]]:
    """
    Read a CSV file into a pandas DataFrame and verify that all required columns exist.

    Returns:
        df: DataFrame loaded from csv_path (may be empty if file is empty)
        missing_columns: list of missing required column names
    """
    try:
        raw = source if isinstance(source, bytes) else source.read()
        text = raw.decode("utf-8-sig")
        header = next(csv.reader(StringIO(text)))
        normalised_header = [str(column).strip() for column in header]
        if len(normalised_header) != len(set(normalised_header)):
            raise ValueError("The CSV contains duplicate column names.")
        df = pd.read_csv(StringIO(text), dtype=str, keep_default_na=False)
    except (pd.errors.EmptyDataError, pd.errors.ParserError, UnicodeDecodeError) as exc:
        raise ValueError("The upload is not a readable UTF-8 CSV file.") from exc
    except StopIteration as exc:
        raise ValueError("The CSV upload is empty.") from exc

    # Ensure all columns exist; treat everything as string initially to avoid parsing surprises
    df.columns = [str(column).strip() for column in df.columns]
    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    return df, missing


__all__ = ["REQUIRED_COLUMNS", "read_csv_with_required_columns"]

