import logging

from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock
from typing import Literal

from fastapi import (
    APIRouter,
    UploadFile,
    File,
    Form,
    HTTPException
)

from PIL import Image, UnidentifiedImageError
from backend.ocr.service import analyze_document
from backend.ocr.financial_parser import extract_financial_fields


router = APIRouter(
    prefix="/ocr",
    tags=["OCR"]
)

logger = logging.getLogger(__name__)

analysis_lock = Lock()

MAX_FILE_SIZE = 10 * 1024 * 1024


@router.get("/test")
def test_ocr():
    return {
        "module": "OCR",
        "status": "success",
        "message": "Module OCR disponible"
    }


@router.post("/extract")
def extract_ocr(
    file: UploadFile = File(...),
    lang: Literal["fr", "ar"] = Form("fr")
):

    content = file.file.read(MAX_FILE_SIZE + 1)

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Image trop volumineuse (max 10 Mo)"
        )

    with TemporaryDirectory() as temp_dir:

        image_path = Path(temp_dir) / "document.png"

        try:

            from io import BytesIO

            with Image.open(BytesIO(content)) as image:

                if image.format not in {"JPEG", "PNG"}:
                    raise HTTPException(
                        status_code=400,
                        detail="Formats autorises : JPG et PNG"
                    )

                if image.width * image.height > 20_000_000:
                    raise HTTPException(
                        status_code=400,
                        detail="Resolution trop importante"
                    )

                image.convert("RGB").save(image_path)

        except (UnidentifiedImageError, OSError):

            raise HTTPException(
                status_code=400,
                detail="Image invalide"
            )

        try:

            with analysis_lock:

                result = analyze_document(
                    str(image_path),
                    lang=lang
                )

            raw_text = result["ocr"]["raw_text"]

            checks = extract_financial_fields(raw_text)
            detected_amount = checks["total_tnd"]

            result["deterministic_checks"] = {
                "detected_total_tnd": (
                    float(detected_amount)
                    if detected_amount is not None
                    else None
                ),

                "original_llm_amount_tnd":
                    result["original_llm_data"]["amount_tnd"],
                "detected_payment_status": checks["payment_status"],
                "detected_date": checks["transaction_date"],
                "detected_paid_amount_tnd": float(checks["paid_amount_tnd"]) if checks["paid_amount_tnd"] is not None else None,
                "multiple_documents": checks["multiple_documents"]
            }

            result["filename"] = file.filename

            return result

        except Exception:

            logger.exception("Erreur OCR")

            raise HTTPException(
                status_code=500,
                detail="Erreur pendant l'analyse OCR ou LLM"
            )
