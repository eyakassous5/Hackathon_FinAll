"""Module TRANSACTIONS : créer, lister, confirmer ou supprimer une opération.

Utilisé par le frontend (écran « Baya confirme ») et, si besoin, par les autres modules
via HTTP. En Python, VOICE et OCR peuvent aussi appeler directement
backend.common.transactions.create_transaction().
"""
from fastapi import APIRouter, HTTPException, Query

from backend.common import db
from backend.common import transactions as tx
from backend.common.schemas import EvidenceCreate, TransactionCreate, TransactionOut

router = APIRouter(prefix="/transactions", tags=["TRANSACTIONS"])


def _require_db():
    if not db.is_configured():
        raise HTTPException(503, "Base Supabase non configurée : ajouter DATABASE_URL dans .env")


@router.get("/categories")
def categories(transaction_type: str | None = Query(None, pattern="^(Income|Expense)$")):
    _require_db()
    return tx.list_categories(transaction_type)


@router.post("", response_model=TransactionOut, status_code=201)
def create(body: TransactionCreate):
    _require_db()
    if body.input_source == "Voice":
        categories = tx.list_categories(body.transaction_type)
        if not any(row["category_name"] == body.category for row in categories):
            raise HTTPException(422, "Catégorie vocale invalide pour ce type d’opération.")
    return tx.create_transaction(body)


@router.get("/user/{user_id}", response_model=list[TransactionOut])
def list_for_user(
    user_id: int,
    status: str | None = Query(None, pattern="^(Pending|Confirmed)$"),
    limit: int = Query(50, ge=1, le=500),
):
    _require_db()
    return tx.list_transactions(user_id, status, limit)


@router.post("/{transaction_id}/confirm", response_model=TransactionOut)
def confirm(transaction_id: int):
    _require_db()
    row = tx.confirm_transaction(transaction_id)
    if row is None:
        raise HTTPException(404, "Transaction introuvable")
    return row


@router.delete("/{transaction_id}", status_code=204)
def delete(transaction_id: int):
    _require_db()
    if not tx.delete_transaction(transaction_id):
        raise HTTPException(404, "Transaction introuvable")


@router.post("/{transaction_id}/evidence", status_code=201)
def add_evidence(transaction_id: int, body: EvidenceCreate):
    _require_db()
    if tx.get_transaction(transaction_id) is None:
        raise HTTPException(404, "Transaction introuvable")
    return tx.add_evidence(transaction_id, body)
