"""Chargement des données du dashboard.

Deux sources possibles, choisies automatiquement :
- DATABASE_URL présente dans .env  -> base Supabase (PostgreSQL), données en direct ;
- sinon                            -> fichiers CSV de backend/data/ (mode hors ligne).

Les deux sources renvoient exactement les mêmes champs : kpis.py et les routeurs
ne savent pas d'où viennent les données.
"""
import csv
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

from backend.common import db

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DATABASE_URL = db.DATABASE_URL


def source() -> str:
    return db.MODE if db.LOCAL_V2 else ("supabase" if DATABASE_URL else "csv")


# ======================================================================
# Mode Supabase (PostgreSQL)
# ======================================================================
_query = db.query  # connexion commune à tous les modules (backend/common/db.py)


def _db_user_id(user_id: str) -> int | None:
    """Accepte "1" ou l'ancien code "CL001" (-> 1)."""
    digits = "".join(ch for ch in str(user_id) if ch.isdigit())
    return int(digits) if digits else None


def _iso(d) -> str:
    return d.isoformat() if d is not None else ""


def _f(x) -> float | None:
    return float(x) if x is not None else None


def _decimal(x) -> Decimal:
    return Decimal(str(x)) if x is not None else Decimal(0)


# ======================================================================
# Mode CSV (hors ligne)
# ======================================================================
def _read(name: str) -> list[dict]:
    with open(DATA_DIR / f"{name}.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _csv_user_id(user_id: str) -> str:
    """Accepte "1" (identifiant de la base) ou "CL001" (code des CSV)."""
    s = str(user_id)
    return f"CL{int(s):03d}" if s.isdigit() else s


def _num(value: str) -> float | None:
    return float(value) if value not in ("", None) else None


@lru_cache
def _csv_transactions() -> tuple[dict, ...]:
    rows = []
    for r in _read("transactions"):
        r["AmountTND"] = float(r["AmountTND"])
        r["Month"] = r["TransactionDate"][:7]
        rows.append(r)
    return tuple(rows)


@lru_cache
def _csv_orders() -> tuple[dict, ...]:
    costs = {c["OrderID"]: c for c in _read("order_costs")}
    names = {c["CustomerID"]: c["CustomerName"] for c in _read("customers")}
    rows = []
    for o in _read("orders"):
        c = costs.get(o["OrderID"], {})
        o["OrderAmountTND"] = float(o["OrderAmountTND"])
        o["CustomerAdvanceTND"] = float(o["CustomerAdvanceTND"])
        o["EstimatedCostTND"] = _num(c.get("EstimatedCostTND", ""))
        o["ActualCostTND"] = _num(c.get("ActualCostTND", ""))
        o["OwnContributionTND"] = _num(c.get("OwnContributionTND", "")) or 0.0
        o["CustomerName"] = names.get(o["CustomerID"], "")
        rows.append(o)
    return tuple(rows)


# ======================================================================
# Fonctions utilisées par le reste du backend
# ======================================================================
@lru_cache
def categories() -> dict:
    """{category_id: {"CategoryName": ..., "FinancialType": ...}} (change rarement : mis en cache)."""
    if DATABASE_URL:
        rows = _query("SELECT category_id, category_name, financial_type FROM categories")
        return {
            r["category_id"]: {"CategoryName": r["category_name"], "FinancialType": r["financial_type"]}
            for r in rows
        }
    return {r["CategoryID"]: r for r in _read("categories")}


def client(user_id: str) -> dict | None:
    if DATABASE_URL:
        uid = _db_user_id(user_id)
        if uid is None:
            return None
        rows = _query(
            "SELECT user_id, client_name, business_name, sector, governorate, currency "
            "FROM clients WHERE user_id = %s",
            (uid,),
        )
        if not rows:
            return None
        r = rows[0]
        return {
            "UserID": r["user_id"], "ClientName": r["client_name"], "BusinessName": r["business_name"],
            "Sector": r["sector"], "Governorate": r["governorate"], "Currency": r["currency"],
        }
    return {r["UserID"]: r for r in _read("clients")}.get(_csv_user_id(user_id))


def transactions(user_id: str) -> list[dict]:
    if db.LOCAL_V2:
        rows = _query(
            "SELECT transaction_id, user_id, transaction_date, transaction_type, category_id, "
            "amount_tnd, input_source, confirmation_status, legacy_evidence_status, "
            "order_id, known_paid_tnd, remaining_tnd, settlement_status, "
            "payment_history_verified_at, invoice_reference, counterparty_name, has_evidence_record "
            "FROM riz9i_finance.v_transactions WHERE user_id = %s "
            "ORDER BY transaction_date, transaction_id",
            (_db_user_id(user_id),),
        )
        return [
            {
                "TransactionID": r["transaction_id"],
                "UserID": r["user_id"],
                "TransactionDate": _iso(r["transaction_date"]),
                "Month": _iso(r["transaction_date"])[:7],
                "TransactionType": r["transaction_type"],
                "CategoryID": r["category_id"],
                "AmountTND": r["amount_tnd"],
                "InputSource": r["input_source"],
                "ConfirmationStatus": r["confirmation_status"],
                "EvidenceStatus": (
                    "DocumentSupported" if r["has_evidence_record"]
                    else r["legacy_evidence_status"]
                ),
                "PaymentStatus": r["settlement_status"],
                "OrderID": r["order_id"] or "",
                "KnownPaidTND": r["known_paid_tnd"],
                "RemainingTND": r["remaining_tnd"],
                "SettlementStatus": r["settlement_status"],
                "PaymentHistoryVerifiedAt": r["payment_history_verified_at"],
                "InvoiceReference": r["invoice_reference"],
                "CounterpartyName": r["counterparty_name"],
                "HasEvidenceRecord": r["has_evidence_record"],
            }
            for r in rows
        ]
    if DATABASE_URL:
        rows = _query(
            "SELECT transaction_id, user_id, transaction_date, transaction_type, category_id, amount_tnd, "
            "input_source, confirmation_status, evidence_status, payment_status, order_id "
            "FROM transactions WHERE user_id = %s ORDER BY transaction_date, transaction_id",
            (_db_user_id(user_id),),
        )
        return [
            {
                "TransactionID": r["transaction_id"],
                "UserID": r["user_id"],
                "TransactionDate": _iso(r["transaction_date"]),
                "Month": _iso(r["transaction_date"])[:7],
                "TransactionType": r["transaction_type"],
                "CategoryID": r["category_id"],
                "AmountTND": float(r["amount_tnd"]),
                "InputSource": r["input_source"],
                "ConfirmationStatus": r["confirmation_status"],
                "EvidenceStatus": r["evidence_status"],
                "PaymentStatus": r["payment_status"],
                "OrderID": r["order_id"] or "",
            }
            for r in rows
        ]
    return [t for t in _csv_transactions() if t["UserID"] == _csv_user_id(user_id)]


def financial_metrics(user_id: str) -> dict | None:
    """Lit les agrégats de paiement V2 depuis les vues financières installées."""
    if not db.LOCAL_V2:
        return None
    rows = _query(
        "SELECT to_char(month_start, 'YYYY-MM') AS month, recorded_sales_tnd, "
        "recorded_expenses_tnd, receivables_known_tnd, payables_known_tnd, "
        "receivables_unknown_count, payables_unknown_count, confirmed_with_evidence, "
        "confirmed_count, pending_count, cash_received_known_tnd, cash_paid_known_tnd, "
        "recorded_payments FROM riz9i_finance.v_dashboard_monthly "
        "WHERE user_id = %s AND month_start IS NOT NULL ORDER BY month_start",
        (_db_user_id(user_id),),
    )
    money_fields = (
        "recorded_sales_tnd", "recorded_expenses_tnd", "receivables_known_tnd",
        "payables_known_tnd", "cash_received_known_tnd", "cash_paid_known_tnd",
    )
    count_fields = (
        "receivables_unknown_count", "payables_unknown_count", "confirmed_with_evidence",
        "confirmed_count", "pending_count", "recorded_payments",
    )

    def normalized(row: dict) -> dict:
        result = {key: _decimal(row.get(key)) for key in money_fields}
        result.update({key: int(row.get(key) or 0) for key in count_fields})
        return result

    by_month = {row["month"]: normalized(row) for row in rows}
    totals = {
        key: sum((row[key] for row in by_month.values()), Decimal(0))
        for key in money_fields
    }
    totals.update({
        key: sum(row[key] for row in by_month.values())
        for key in count_fields
    })
    return {"all": totals, "months": by_month}


def orders(user_id: str) -> list[dict]:
    if DATABASE_URL:
        rows = _query(
            "SELECT o.order_id, o.user_id, o.customer_id, o.order_date, o.expected_delivery_date, "
            "o.order_amount_tnd, o.customer_advance_tnd, o.order_status, "
            "oc.estimated_cost_tnd, oc.actual_cost_tnd, oc.own_contribution_tnd, cu.customer_name "
            "FROM orders o "
            "LEFT JOIN order_costs oc ON oc.order_id = o.order_id "
            "LEFT JOIN customers cu ON cu.customer_id = o.customer_id "
            "WHERE o.user_id = %s ORDER BY o.order_date",
            (_db_user_id(user_id),),
        )
        return [
            {
                "OrderID": r["order_id"],
                "UserID": r["user_id"],
                "CustomerID": r["customer_id"],
                "OrderDate": _iso(r["order_date"]),
                "ExpectedDeliveryDate": _iso(r["expected_delivery_date"]),
                "OrderAmountTND": float(r["order_amount_tnd"]),
                "CustomerAdvanceTND": float(r["customer_advance_tnd"]),
                "EstimatedCostTND": _f(r["estimated_cost_tnd"]),
                "ActualCostTND": _f(r["actual_cost_tnd"]),
                "OwnContributionTND": _f(r["own_contribution_tnd"]) or 0.0,
                "CustomerName": r["customer_name"] or "",
                "OrderStatus": r["order_status"],
            }
            for r in rows
        ]
    return [o for o in _csv_orders() if o["UserID"] == _csv_user_id(user_id)]
