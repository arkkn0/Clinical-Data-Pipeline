from __future__ import annotations

import logging
import os
import shutil
import tempfile
from typing import Dict

from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse

from .pipeline.ingestion import read_csv_with_required_columns
from .pipeline.validation import validate_dataframe
from .pipeline.transformation import transform
from .pipeline.output import write_outputs, ensure_directory


# Configure logging
LOG_DIR = "logs"
ensure_directory(LOG_DIR)
LOG_FILE = os.path.join(LOG_DIR, "pipeline.log")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger("clinical-pipeline")

app = FastAPI(title="Clinical Data Pipeline", version="1.0.0")


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.post("/process-file")
async def process_file(file: UploadFile = File(...)) -> JSONResponse:
    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are supported.")

    logger.info("Received file: %s", file.filename)

    # Save to a temp file
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".csv") as tmp:
            temp_path = tmp.name
            shutil.copyfileobj(file.file, tmp)
    finally:
        await file.close()

    try:
        # Ingestion
        df, missing = read_csv_with_required_columns(temp_path)
        if missing:
            raise HTTPException(
                status_code=400,
                detail=f"Missing required columns: {', '.join(missing)}",
            )
        logger.info("Loaded CSV with %d rows", len(df))

        # Validation
        valid_df, rejected_df, summary = validate_dataframe(df)
        logger.info(
            "Validation complete. Processed=%d Rejected=%d",
            len(valid_df),
            len(rejected_df),
        )

        # Transformation (on valid only)
        transformed_df, cleaning_stats = transform(valid_df)
        logger.info("Transformation complete.")

        # Output
        paths = write_outputs(
            transformed_df,
            rejected_df,
            summary,
            cleaning_stats=cleaning_stats,
            output_dir="output",
        )
        response = {
            "summary": summary,
            "cleaning_automation": cleaning_stats,
            "outputs": paths,
        }
        logger.info("Wrote outputs: %s", paths)
        return JSONResponse(content=response)
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Processing failed: %s", exc)
        raise HTTPException(status_code=500, detail=str(exc))
    finally:
        try:
            os.remove(temp_path)
        except Exception:
            pass

