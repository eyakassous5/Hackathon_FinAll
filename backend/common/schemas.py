"""Formats de données partagés entre les modules (validés par Pydantic)."""
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


class TransactionCreate(BaseModel):
    """Ce que VOICE ou OCR envoie pour enregistrer une opération de l'artisane."""

    user_id: int = 1
    transaction_type: Literal["Income", "Expense"]
    category: str = Field(description="Nom de catégorie, ex. 'Ventes produits', 'Matières premières'")
    amount_tnd: float = Field(gt=0)
    input_source: Literal["Voice", "OCR", "Manual"]
    transaction_date: date | None = None  # None -> date du jour
    payment_status: Literal["Paid", "Partial", "Pending"] = "Paid"
    order_id: int | None = None


class TransactionOut(BaseModel):
    transaction_id: int
    user_id: int
    transaction_date: date
    transaction_type: str
    category: str
    amount_tnd: float
    input_source: str
    confirmation_status: str
    evidence_status: str
    payment_status: str
    order_id: int | None = None


class EvidenceCreate(BaseModel):
    """Justificatif rattaché à une transaction (photo de facture scannée par l'OCR…)."""

    evidence_type: Literal["Invoice", "Receipt", "Photo"] = "Photo"
    verification_method: Literal["UserUploaded", "OCRValidated", "ManualReview"] = "OCRValidated"
    evidence_date: date | None = None
