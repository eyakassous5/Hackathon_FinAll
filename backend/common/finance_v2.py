"""Transactions confirmées et registre de versements sur le PostgreSQL local."""
from datetime import date
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from backend.common import db

Money = Annotated[Decimal, Field(gt=0, le=Decimal("99999999.999"), decimal_places=3)]
Reference = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
VIEW = "riz9i_finance.v_transactions"
PAYMENTS = "riz9i_finance.payments"


class Payment(BaseModel):
    model_config = ConfigDict(extra="forbid")
    request_key: UUID
    payment_date: date
    amount_tnd: Money
    payment_method: Literal["Cash", "BankTransfer", "Card", "Cheque", "MobileWallet", "Other"] | None = None
    payment_kind: Literal["Advance", "Settlement"] = "Settlement"
    external_reference: Reference | None = None
    note: str | None = None


class Operation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    user_id: int = Field(gt=0, le=2147483647)
    request_key: UUID
    transaction_date: date
    transaction_type: Literal["Income", "Expense"]
    category: Reference
    amount_tnd: Money
    input_source: Literal["OCR", "Voice", "Manual"]
    order_id: int | None = Field(default=None, gt=0)
    invoice_reference: Reference | None = None
    counterparty_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)] | None = None
    description: str | None = None
    due_date: date | None = None
    payments: list[Payment] | None = Field(default=None, max_length=100)


class Confirmation(BaseModel):
    operation: Operation
    confirmed: Literal[True]
    acknowledged_duplicates: set[int] = Field(default_factory=set)


class FinanceError(Exception):
    def __init__(self, status: int, detail):
        self.status = status
        self.detail = detail


def connect():
    if not db.LOCAL_V2:
        raise FinanceError(503, "Les API financières V2 sont réservées à la base locale.")
    return db._connect()


def validate(conn, op: Operation) -> int:
    row = conn.execute(
        """SELECT category_id FROM public.categories
           WHERE lower(category_name) = lower(%s) AND financial_type = %s""",
        (op.category, op.transaction_type),
    ).fetchone()
    if not row:
        raise FinanceError(422, "Catégorie incompatible avec le type d’opération.")
    payments = op.payments or []
    if len({p.request_key for p in payments}) != len(payments):
        raise FinanceError(422, "Chaque versement initial doit avoir sa propre clé.")
    if sum(p.amount_tnd for p in payments) > op.amount_tnd:
        raise FinanceError(422, "Le total des versements dépasse le montant de l’opération.")
    return row["category_id"]


def candidates(conn, op: Operation, category: int) -> list[dict]:
    return conn.execute(f"""
        SELECT transaction_id, transaction_date, transaction_type, category_name, amount_tnd,
               input_source, invoice_reference, counterparty_name
        FROM {VIEW}
        WHERE user_id = %(user)s AND transaction_type = %(type)s
          AND (
            (%(ref)s::text IS NOT NULL AND lower(btrim(invoice_reference)) = lower(%(ref)s))
            OR (
                amount_tnd = %(amount)s AND transaction_date = %(date)s AND category_id = %(category)s
                AND (%(ref)s::text IS NULL OR invoice_reference IS NULL
                     OR lower(btrim(invoice_reference)) = lower(%(ref)s))
            )
          )
          AND (%(party)s::text IS NULL OR counterparty_name IS NULL
               OR lower(btrim(counterparty_name)) = lower(%(party)s))
        ORDER BY transaction_id
        """, {
        "user": op.user_id, "type": op.transaction_type, "ref": op.invoice_reference,
        "amount": op.amount_tnd, "date": op.transaction_date, "category": category,
        "party": op.counterparty_name,
    }).fetchall()


def preview(op: Operation) -> dict:
    with connect() as conn:
        return {"operation": op, "duplicate_candidates": candidates(conn, op, validate(conn, op))}


def transaction(conn, user_id: int, transaction_id: int) -> dict:
    row = conn.execute(
        f"SELECT * FROM {VIEW} WHERE user_id = %s AND transaction_id = %s",
        (user_id, transaction_id),
    ).fetchone()
    if row is None:
        raise FinanceError(404, "Opération introuvable.")
    return row


def _record_payment(conn, user_id: int, tx_id: int, payment: Payment, *, replay_only=False):
    fields = payment.model_dump()
    existing = conn.execute(
        f"SELECT * FROM {PAYMENTS} WHERE user_id = %s AND request_key = %s",
        (user_id, payment.request_key),
    ).fetchone()
    if existing:
        if existing["transaction_id"] != tx_id or any(existing[key] != value for key, value in fields.items()):
            raise FinanceError(409, "Cette clé de versement correspond à une autre demande.")
        return existing
    if replay_only:
        raise FinanceError(409, "Cette clé d’opération a déjà été utilisée. Ajouter le versement séparément.")
    return conn.execute(f"""
        INSERT INTO {PAYMENTS} (user_id, transaction_id, request_key, payment_date, amount_tnd,
                                payment_method, payment_kind, external_reference, note)
        VALUES (%(user_id)s, %(transaction_id)s, %(request_key)s, %(payment_date)s, %(amount_tnd)s,
                %(payment_method)s, %(payment_kind)s, %(external_reference)s, %(note)s)
        RETURNING *
        """, fields | {"user_id": user_id, "transaction_id": tx_id}).fetchone()


def _lock_user(conn, user_id: int):
    # Serialize confirmation, duplicate rechecks and payment keys from every V2 entry point.
    conn.execute("SELECT pg_advisory_xact_lock(73291, %s)", (user_id,))


def confirm(command: Confirmation) -> dict:
    op = command.operation
    with connect() as conn:
        _lock_user(conn, op.user_id)
        category = validate(conn, op)
        fields = op.model_dump(exclude={"category", "payments"})
        fields["category_id"] = category
        existing = conn.execute(
            "SELECT * FROM public.transactions WHERE user_id = %s AND request_key = %s",
            (op.user_id, op.request_key),
        ).fetchone()
        if existing:
            if (any(existing[key] != value for key, value in fields.items())
                    or (existing["payment_history_verified_at"] is None) != (op.payments is None)):
                raise FinanceError(409, "Cette clé d’opération correspond à une autre demande.")
            tx_id = existing["transaction_id"]
        else:
            matches = candidates(conn, op, category)
            if any(row["transaction_id"] not in command.acknowledged_duplicates for row in matches):
                raise FinanceError(409, {
                    "message": "As-tu déjà enregistré cette opération ?",
                    "duplicate_candidates": matches,
                })
            paid = sum(p.amount_tnd for p in op.payments or [])
            status = legacy_status(paid, op.amount_tnd)
            tx_id = conn.execute("""
                INSERT INTO public.transactions
                    (user_id, request_key, transaction_date, transaction_type, category_id, amount_tnd,
                     input_source, order_id, invoice_reference, counterparty_name, description, due_date,
                     confirmation_status, payment_status, payment_history_verified_at)
                VALUES (%(user_id)s, %(request_key)s, %(transaction_date)s, %(transaction_type)s,
                        %(category_id)s, %(amount_tnd)s, %(input_source)s, %(order_id)s,
                        %(invoice_reference)s, %(counterparty_name)s, %(description)s, %(due_date)s,
                        'Confirmed', %(status)s, CASE WHEN %(verified)s THEN now() END)
                RETURNING transaction_id
                """, fields | {"status": status, "verified": op.payments is not None}).fetchone()["transaction_id"]
        for payment in op.payments or []:
            _record_payment(conn, op.user_id, tx_id, payment, replay_only=existing is not None)
        return transaction(conn, op.user_id, tx_id)


def legacy_status(paid, amount):
    if paid == amount:
        return "Paid"
    return "Partial" if paid else "Pending"


def add_payment(user_id: int, transaction_id: int, payment: Payment) -> dict:
    with connect() as conn:
        _lock_user(conn, user_id)
        row = transaction(conn, user_id, transaction_id)
        if row["confirmation_status"] != "Confirmed" or row["remaining_tnd"] is None:
            raise FinanceError(409, "Le solde doit être établi avant d’enregistrer un nouveau versement.")
        stored = _record_payment(conn, user_id, transaction_id, payment)
        row = transaction(conn, user_id, transaction_id)
        conn.execute(
            "UPDATE public.transactions SET payment_status = %s WHERE user_id = %s AND transaction_id = %s",
            (legacy_status(row["known_paid_tnd"], row["amount_tnd"]), user_id, transaction_id),
        )
        return {"payment": stored, "remaining_tnd": row["remaining_tnd"]}


def read_operation(user_id: int, transaction_id: int) -> dict:
    with connect() as conn:
        return transaction(conn, user_id, transaction_id)


def list_payments(user_id: int, transaction_id: int) -> list[dict]:
    with connect() as conn:
        transaction(conn, user_id, transaction_id)
        return conn.execute(
            f"SELECT * FROM {PAYMENTS} WHERE user_id = %s AND transaction_id = %s ORDER BY payment_date, payment_id",
            (user_id, transaction_id),
        ).fetchall()


def open_operations(user_id: int) -> list[dict]:
    with connect() as conn:
        return conn.execute(f"""
            SELECT transaction_id, transaction_date, transaction_type, category_name, amount_tnd,
                   remaining_tnd, invoice_reference, counterparty_name
            FROM {VIEW} WHERE user_id = %s AND confirmation_status = 'Confirmed'
              AND remaining_tnd > 0
            ORDER BY transaction_date DESC, transaction_id DESC
            """, (user_id,)).fetchall()
