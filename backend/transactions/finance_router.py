from decimal import Decimal
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Path, Query
from fastapi.encoders import jsonable_encoder
from psycopg import IntegrityError, OperationalError
from pydantic import BaseModel

from backend.common import finance_v2 as finance

router = APIRouter(prefix="/finance/v2", tags=["Finance locale V2"])
UserId = Annotated[int, Query(gt=0, le=2147483647)]
TransactionId = Annotated[int, Path(gt=0, le=2147483647)]


class PaymentConfirmation(BaseModel):
    payment: finance.Payment
    confirmed: Literal[True]


def _encode(value):
    return jsonable_encoder(value, custom_encoder={Decimal: str})


def _run(action, *args):
    try:
        return _encode(action(*args))
    except finance.FinanceError as exc:
        raise HTTPException(exc.status, _encode(exc.detail)) from exc
    except IntegrityError as exc:
        if exc.sqlstate == "23503":
            raise HTTPException(422, "Utilisateur ou commande invalide pour cette opération.") from exc
        raise HTTPException(409, "Opération refusée. Vérifier le montant restant et la clé de requête.") from exc
    except OperationalError as exc:
        raise HTTPException(503, "PostgreSQL local V2 indisponible.") from exc


@router.post("/operations")
def create_draft(body: finance.Operation):
    return _run(finance.preview, body)


@router.get("/operations/open")
def open_operations(user_id: UserId):
    return _run(finance.open_operations, user_id)


@router.post("/operations/duplicates")
def search_duplicates(body: finance.Operation):
    return _run(finance.preview, body)["duplicate_candidates"]


@router.post("/operations/confirm")
def confirm_operation(body: finance.Confirmation):
    return _run(finance.confirm, body)


@router.post("/operations/{transaction_id}/payments")
def add_payment(transaction_id: TransactionId, user_id: UserId, body: PaymentConfirmation):
    return _run(finance.add_payment, user_id, transaction_id, body.payment)


@router.get("/operations/{transaction_id}/payments")
def read_payments(transaction_id: TransactionId, user_id: UserId):
    return _run(finance.list_payments, user_id, transaction_id)


@router.get("/operations/{transaction_id}/balance")
def read_balance(transaction_id: TransactionId, user_id: UserId):
    row = _run(finance.read_operation, user_id, transaction_id)
    return {key: row[key] for key in (
        "transaction_id", "transaction_type", "amount_tnd", "known_paid_tnd",
        "remaining_tnd", "settlement_status",
    )}
