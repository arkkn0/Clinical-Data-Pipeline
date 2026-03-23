from __future__ import annotations

import json
import os
from typing import Dict, Any
import pandas as pd


def ensure_directory(path: str) -> None:
    if not os.path.exists(path):
        os.makedirs(path, exist_ok=True)


def write_outputs(
    processed_df: pd.DataFrame,
    rejected_df: pd.DataFrame,
    summary: Dict[str, int],
    cleaning_stats: Dict[str, Any],
    output_dir: str = "output",
    processed_filename: str = "processed.csv",
    rejected_filename: str = "rejected.csv",
    summary_filename: str = "summary.json",
) -> Dict[str, str]:
    """
    Write processed and rejected CSVs and a summary JSON to the output directory.

    Returns file paths written.
    """
    ensure_directory(output_dir)
    processed_path = os.path.join(output_dir, processed_filename)
    rejected_path = os.path.join(output_dir, rejected_filename)
    summary_path = os.path.join(output_dir, summary_filename)

    processed_df.to_csv(processed_path, index=False)
    rejected_df.to_csv(rejected_path, index=False)
    summary_payload = {
        **summary,
        "cleaning_automation": cleaning_stats,
    }
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary_payload, f, ensure_ascii=False, indent=2)

    return {
        "processed": processed_path,
        "rejected": rejected_path,
        "summary": summary_path,
    }


__all__ = ["write_outputs", "ensure_directory"]

