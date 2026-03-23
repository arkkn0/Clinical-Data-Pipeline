from __future__ import annotations

import os
import random
from datetime import datetime, timedelta
from typing import List, Tuple

import pandas as pd
from faker import Faker


OUTPUT_DIR = "data"
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "sample_input.csv")
TOTAL_RECORDS = 1100
NUM_BAD_RECORDS = 100


def ensure_directory(path: str) -> None:
    if not os.path.exists(path):
        os.makedirs(path, exist_ok=True)


def random_date_between(faker: Faker, start_year: int = 1940, end_year: int = 2025) -> str:
    start_date = datetime(start_year, 1, 1)
    end_date = datetime(end_year, 12, 31)
    delta_days = (end_date - start_date).days
    rnd = start_date + timedelta(days=random.randint(0, delta_days))
    # Use a variety of formats; pipeline will normalize
    return random.choice(
        [
            rnd.strftime("%Y-%m-%d"),
            rnd.strftime("%Y/%m/%d"),
            rnd.strftime("%d-%m-%Y"),
            rnd.strftime("%d/%m/%Y"),
            rnd.strftime("%m-%d-%Y"),
            rnd.strftime("%m/%d/%Y"),
        ]
    )


def make_good_record(faker: Faker, patient_id: int) -> dict:
    full_name = faker.name()
    dob = random_date_between(faker, 1940, 2005)
    visit_date = random_date_between(faker, 2020, 2026)
    diagnosis_code = faker.bothify(text="???-###").upper()
    lab_result = round(random.uniform(0.0, 100.0), 2)
    doctor_id = str(random.randint(1000, 9999))
    return {
        "patient_id": str(patient_id),
        "full_name": full_name,
        "dob": dob,
        "visit_date": visit_date,
        "diagnosis_code": diagnosis_code,
        "lab_result": str(lab_result),
        "doctor_id": doctor_id,
    }


def introduce_error(record: dict) -> dict:
    rec = dict(record)
    error_type = random.choice(
        [
            "empty_field",
            "nonnumeric_lab",
            "bad_date_dob",
            "bad_date_visit",
        ]
    )
    if error_type == "empty_field":
        col = random.choice(list(rec.keys()))
        rec[col] = ""  # empty
    elif error_type == "nonnumeric_lab":
        rec["lab_result"] = random.choice(["N/A", "abc", "??", "1O0"])  # O not 0
    elif error_type == "bad_date_dob":
        rec["dob"] = random.choice(["32/13/2020", "2020-99-99", "13-40-2022", "bad-date"])
    elif error_type == "bad_date_visit":
        rec["visit_date"] = random.choice(["2025/25/12", "00-00-0000", "31-02-2021", "xx/yy/zzzz"])
    return rec


def main() -> None:
    faker = Faker()
    random.seed(42)
    Faker.seed(42)

    ensure_directory(OUTPUT_DIR)

    records: List[dict] = []
    # First generate good records
    for i in range(TOTAL_RECORDS - NUM_BAD_RECORDS):
        records.append(make_good_record(faker, i + 1))

    # Add some duplicates intentionally to test duplicate detection
    for j in range(10):
        base = records[random.randint(0, len(records) - 1)]
        dup = dict(base)
        records.append(dup)

    # Generate bad records
    for k in range(NUM_BAD_RECORDS - 10):
        bad_base = make_good_record(faker, TOTAL_RECORDS + k + 1)
        bad_rec = introduce_error(bad_base)
        records.append(bad_rec)

    # Shuffle to mix good/bad
    random.shuffle(records)

    df = pd.DataFrame(records, columns=[
        "patient_id", "full_name", "dob", "visit_date", "diagnosis_code", "lab_result", "doctor_id"
    ])
    df.to_csv(OUTPUT_FILE, index=False)
    print(f"Wrote {len(df)} records to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()

