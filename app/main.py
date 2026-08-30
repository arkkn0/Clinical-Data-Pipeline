from __future__ import annotations

import logging
from typing import Annotated

from fastapi import FastAPI, File, HTTPException, UploadFile, status
from fastapi.responses import Response

from .pipeline.service import MAX_UPLOAD_BYTES, PipelineInputError, process_csv_bytes

logger = logging.getLogger("clinical-pipeline")

app = FastAPI(
    title="Clinical Data Pipeline",
    version="2.0.0",
    description="Validate synthetic clinical-style CSV data and return an auditable ZIP bundle.",
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "clinical-data-pipeline"}


async def _read_bounded_upload(file: UploadFile) -> bytes:
    payload = bytearray()
    while chunk := await file.read(1024 * 1024):
        payload.extend(chunk)
        if len(payload) > MAX_UPLOAD_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"CSV exceeds the {MAX_UPLOAD_BYTES // (1024 * 1024)} MB limit.",
            )
    return bytes(payload)


@app.post(
    "/process-file",
    response_class=Response,
    responses={
        200: {"content": {"application/zip": {}}, "description": "Auditable pipeline bundle"},
        400: {"description": "Invalid CSV or schema"},
        413: {"description": "Upload too large"},
    },
)
async def process_file(file: Annotated[UploadFile, File(...)]) -> Response:
    filename = file.filename or ""
    if not filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only .csv uploads are supported.")

    try:
        payload = await _read_bounded_upload(file)
        result = process_csv_bytes(payload)
    except PipelineInputError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Pipeline processing failed")
        raise HTTPException(
            status_code=500,
            detail="The pipeline could not process this file.",
        ) from exc
    finally:
        await file.close()

    return Response(
        content=result.archive,
        media_type="application/zip",
        headers={
            "Content-Disposition": 'attachment; filename="pipeline-results.zip"',
            "X-Total-Rows": str(result.manifest["counts"]["total_rows"]),
            "X-Processed-Rows": str(result.manifest["counts"]["processed_rows"]),
            "X-Rejected-Rows": str(result.manifest["counts"]["rejected_rows"]),
        },
    )

