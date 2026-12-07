import hashlib
import json
import logging
from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock
from typing import Literal

from fastapi import (
    APIRouter,
    HTTPException,
    UploadFile,
    File,
    Form,
)
from PIL import Image, UnidentifiedImageError
from backend.common import db
from backend.common import transactions as tx
from backend.common.schemas import TransactionCreate, TransactionOut
from backend.ocr.service import analyze_document
from backend.ocr.financial_parser import extract_financial_fields
from backend.ocr.schemas import OCRTransactionConfirmation


router = APIRouter(prefix="/ocr", tags=["OCR"])

logger = logging.getLogger(__name__)

analysis_lock = Lock()
confirmation_lock = Lock()

MAX_FILE_SIZE = 10 * 1024 * 1024
MAX_CACHED_CONFIRMATIONS = 512


@dataclass
class _ConfirmationRecord:
    fingerprint: str
    transaction_id: int | None = None
    result: dict | None = None


# No idempotency column/table is added; retain recent request keys per backend process.
confirmation_records: OrderedDict[str, _ConfirmationRecord] = OrderedDict()


@router.get("/test")
def test_ocr():
    return {
        "module": "OCR",
        "status": "success",
        "message": "Module OCR disponible"
    }


def _confirmation_fingerprint(body: OCRTransactionConfirmation) -> str:
    payload = body.model_dump(mode="json", exclude={"submission_id"})
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _remember_confirmation(key: str, record: _ConfirmationRecord) -> None:
    confirmation_records[key] = record
    confirmation_records.move_to_end(key)
    while len(confirmation_records) > MAX_CACHED_CONFIRMATIONS:
        confirmation_records.popitem(last=False)


@router.post("/confirm", response_model=TransactionOut)
def confirm_ocr_transaction(body: OCRTransactionConfirmation):
    if body.amount_tnd != body.paid_amount_tnd:
        raise HTTPException(422, "Cette première version accepte uniquement les factures entièrement payées.")

    key = str(body.submission_id)
    fingerprint = _confirmation_fingerprint(body)

    with confirmation_lock:
        record = confirmation_records.get(key)
        if record is not None:
            if record.fingerprint != fingerprint:
                raise HTTPException(409, "Cette confirmation a déjà été utilisée avec d'autres informations.")
            if record.result is not None:
                confirmation_records.move_to_end(key)
                return record.result
            if record.transaction_id is not None:
                result = tx.confirm_transaction(record.transaction_id)
                if result is None:
                    raise HTTPException(404, "Transaction introuvable.")
                record.result = result
                _remember_confirmation(key, record)
                return result

        if not db.is_configured():
            raise HTTPException(503, "Enregistrement temporairement indisponible.")

        categories = tx.list_categories(body.transaction_type)
        if not any(category["category_name"] == body.category for category in categories):
            raise HTTPException(422, "La catégorie ne correspond pas au type d'opération.")

        record = _ConfirmationRecord(fingerprint=fingerprint)
        _remember_confirmation(key, record)
        try:
            created = tx.create_transaction(
                TransactionCreate(
                    user_id=body.user_id,
                    transaction_type=body.transaction_type,
                    category=body.category,
                    amount_tnd=float(body.amount_tnd),
                    input_source="OCR",
                    transaction_date=body.transaction_date,
                    payment_status="Paid",
                )
            )
        except Exception:
            confirmation_records.pop(key, None)
            raise
        record.transaction_id = created["transaction_id"]

        result = tx.confirm_transaction(record.transaction_id)
        if result is None:
            raise HTTPException(404, "Transaction introuvable.")

        record.result = result
        _remember_confirmation(key, record)
        return result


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
                "detected_due_date": checks.get("due_date"),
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
