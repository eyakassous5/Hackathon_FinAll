import csv
from collections import defaultdict
from datetime import date
from decimal import Decimal

from backend.common import db
from backend.dashboard import data as dashboard_data


class InvalidScoringUserId(Exception):
    pass


def _numeric_user_id(user_id: str) -> int | None:
    digits = "".join(character for character in str(user_id) if character.isdigit())
    return int(digits) if digits else None


def _month_start(day: date, months_back: int) -> date:
    month_index = day.year * 12 + day.month - 1 - months_back
    year, month_zero_based = divmod(month_index, 12)
    return date(year, month_zero_based + 1, 1)


def _in_period(value: str, start: date, end: date) -> bool:
    current = date.fromisoformat(value)
    return start <= current <= end


def _load_csv_evidence() -> list[dict]:
    path = dashboard_data.DATA_DIR / "evidence.csv"
    with path.open(encoding="utf-8", newline="") as file:
        return [
            {
                "transaction_id": row["TransactionID"],
                "verification_method": row["VerificationMethod"] or None,
            }
            for row in csv.DictReader(file)
        ]


def _monthly_from_transactions(transactions: list[dict]) -> list[dict]:
    months: dict[str, dict] = defaultdict(
        lambda: {
            "month": "",
            "income_tnd": Decimal("0"),
            "expense_tnd": Decimal("0"),
        }
    )
    for row in transactions:
        month = row["transaction_date"][:7]
        summary = months[month]
        summary["month"] = month
        if row["confirmed"]:
            key = "income_tnd" if row["transaction_type"] == "Income" else "expense_tnd"
            summary[key] += row["amount_tnd"]
    return sorted(months.values(), key=lambda row: row["month"])


def load_user_finances(user_id: str, as_of: date) -> dict:
    period_start = _month_start(as_of, 11)
    if db.is_configured():
        numeric_id = _numeric_user_id(user_id)
        if numeric_id is None:
            raise InvalidScoringUserId
        transactions = db.query(
            "SELECT transaction_id, transaction_date, confirmee, justificatif "
            "FROM v_transactions_detail "
            "WHERE user_id = %s AND transaction_date BETWEEN %s AND %s",
            (numeric_id, period_start, as_of),
        )
        monthly = db.query(
            "SELECT mois, revenus_confirmes, depenses_confirmees "
            "FROM v_kpi_mensuel WHERE user_id = %s AND mois BETWEEN %s AND %s",
            (
                numeric_id,
                period_start.strftime("%Y-%m"),
                as_of.strftime("%Y-%m"),
            ),
        )
        evidence = db.query(
            "SELECT e.transaction_id, e.verification_method "
            "FROM evidence e "
            "JOIN v_transactions_detail t ON t.transaction_id = e.transaction_id "
            "WHERE t.user_id = %s AND t.transaction_date BETWEEN %s AND %s "
            "AND t.confirmee = TRUE",
            (numeric_id, period_start, as_of),
        )
        return {
            "transactions": [
                {
                    "transaction_id": row["transaction_id"],
                    "transaction_date": row["transaction_date"],
                    "confirmed": row["confirmee"],
                    "documented_flag": row["justificatif"],
                }
                for row in transactions
            ],
            "monthly_finances": [
                {
                    "month": row["mois"],
                    "income_tnd": row["revenus_confirmes"] or Decimal("0"),
                    "expense_tnd": row["depenses_confirmees"] or Decimal("0"),
                }
                for row in monthly
            ],
            "evidence_records": evidence,
            "data_source": "supabase",
        }

    transaction_rows = [
        row
        for row in dashboard_data.transactions(user_id)
        if _in_period(row["TransactionDate"], period_start, as_of)
    ]
    transactions = [
        {
            "transaction_id": row["TransactionID"],
            "transaction_date": row["TransactionDate"],
            "transaction_type": row["TransactionType"],
            "amount_tnd": Decimal(str(row["AmountTND"])),
            "confirmed": row["ConfirmationStatus"] == "Confirmed",
            "documented_flag": row["EvidenceStatus"] == "DocumentSupported",
        }
        for row in transaction_rows
    ]
    confirmed_ids = {
        str(row["transaction_id"]) for row in transactions if row["confirmed"]
    }
    evidence = [
        row
        for row in _load_csv_evidence()
        if str(row["transaction_id"]) in confirmed_ids
    ]
    monthly_finances = [
        {
            "month": row["month"],
            "income_tnd": row["income_tnd"],
            "expense_tnd": row["expense_tnd"],
        }
        for row in _monthly_from_transactions(transactions)
    ]
    return {
        "transactions": transactions,
        "monthly_finances": monthly_finances,
        "evidence_records": evidence,
        "data_source": "csv-demo",
    }
