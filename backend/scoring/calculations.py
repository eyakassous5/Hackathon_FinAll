from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from backend.scoring import config

ONE_DECIMAL = Decimal("0.1")
HUNDRED = Decimal("100")

REASON_CODES = {
    "history": "no_confirmed_transactions",
    "income_regularity": "no_confirmed_income",
    "income_expense_balance": "no_confirmed_income",
    "transaction_confirmation": "no_transactions",
    "supporting_documents": "no_confirmed_transactions",
}


def _month_start(day: date, months_back: int) -> date:
    month_index = day.year * 12 + day.month - 1 - months_back
    year, month_zero_based = divmod(month_index, 12)
    return date(year, month_zero_based + 1, 1)


def _date(value) -> date:
    return value if isinstance(value, date) else date.fromisoformat(str(value))


def _decimal(value) -> Decimal:
    return value if isinstance(value, Decimal) else Decimal(str(value or 0))


def _score(value: Decimal) -> Decimal:
    bounded = min(HUNDRED, max(Decimal("0"), value))
    return bounded.quantize(ONE_DECIMAL, rounding=ROUND_HALF_UP)


def _month_distance(first: str, last: str) -> int:
    first_year, first_month = map(int, first.split("-"))
    last_year, last_month = map(int, last.split("-"))
    return (last_year - first_year) * 12 + last_month - first_month + 1


def calculate_readiness(
    *,
    transactions: list[dict],
    monthly_finances: list[dict],
    evidence_records: list[dict],
    as_of: date,
    data_source: str,
) -> dict:
    """Return a weighted, coverage-aware indicator from preloaded financial data."""
    period_start = _month_start(as_of, config.LOOKBACK_MONTHS - 1)
    period_end = as_of
    in_period = [
        {**row, "transaction_date": _date(row["transaction_date"])}
        for row in transactions
        if period_start <= _date(row["transaction_date"]) <= period_end
    ]
    monthly = [
        row
        for row in monthly_finances
        if period_start.strftime("%Y-%m") <= row["month"] <= period_end.strftime("%Y-%m")
    ]

    confirmed = [row for row in in_period if row["confirmed"]]
    confirmed_ids = {str(row["transaction_id"]) for row in confirmed}
    confirmed_months = {
        row["transaction_date"].strftime("%Y-%m") for row in confirmed
    }
    income_months = sorted(
        row["month"] for row in monthly if _decimal(row.get("income_tnd")) > 0
    )
    income_total = sum((_decimal(row.get("income_tnd")) for row in monthly), Decimal("0"))
    expense_total = sum((_decimal(row.get("expense_tnd")) for row in monthly), Decimal("0"))

    evidence_ids = {
        str(row["transaction_id"])
        for row in evidence_records
        if str(row["transaction_id"]) in confirmed_ids
    }
    verified_ids = {
        str(row["transaction_id"])
        for row in evidence_records
        if str(row["transaction_id"]) in confirmed_ids
        and row.get("verification_method") in config.VERIFIED_EVIDENCE_METHODS
    }
    confirmed_document_flags = {
        str(row["transaction_id"])
        for row in confirmed
        if row.get("documented_flag")
    }

    components: list[dict] = []

    def add_component(
        key: str,
        score: Decimal | None,
        reason: str | None,
        data_used: dict,
    ) -> None:
        components.append(
            {
                "key": key,
                "weight": config.WEIGHTS[key],
                "score": _score(score) if score is not None else None,
                "evaluable": score is not None,
                "formula": config.FORMULAS[key],
                "reason": reason,
                "data_used": data_used,
            }
        )

    if confirmed:
        add_component(
            "history",
            Decimal(len(confirmed_months)) / Decimal(config.LOOKBACK_MONTHS) * HUNDRED,
            None,
            {
                "confirmed_active_months": len(confirmed_months),
                "lookback_months": config.LOOKBACK_MONTHS,
            },
        )
    else:
        add_component(
            "history",
            None,
            REASON_CODES["history"],
            {"confirmed_active_months": 0, "lookback_months": config.LOOKBACK_MONTHS},
        )

    if len(income_months) >= config.MIN_INCOME_MONTHS_FOR_REGULARITY:
        span = _month_distance(income_months[0], income_months[-1])
        add_component(
            "income_regularity",
            Decimal(len(income_months)) / Decimal(span) * HUNDRED,
            None,
            {
                "confirmed_income_months": len(income_months),
                "calendar_month_span": span,
                "minimum_income_months": config.MIN_INCOME_MONTHS_FOR_REGULARITY,
            },
        )
    else:
        reason = (
            "no_confirmed_income"
            if not income_months
            else "short_income_history"
        )
        add_component(
            "income_regularity",
            None,
            reason,
            {
                "confirmed_income_months": len(income_months),
                "minimum_income_months": config.MIN_INCOME_MONTHS_FOR_REGULARITY,
            },
        )

    if income_total > 0:
        balance_ratio = (income_total - expense_total) / income_total
        balance_score = Decimal("50") + Decimal("50") * balance_ratio
        add_component(
            "income_expense_balance",
            balance_score,
            None,
            {
                "confirmed_income_tnd": income_total,
                "confirmed_expenses_tnd": expense_total,
                "net_recorded_difference_tnd": income_total - expense_total,
                "is_cash_balance": False,
            },
        )
    else:
        add_component(
            "income_expense_balance",
            None,
            "no_confirmed_income",
            {
                "confirmed_income_tnd": Decimal("0"),
                "confirmed_expenses_tnd": expense_total,
                "is_cash_balance": False,
            },
        )

    if in_period:
        add_component(
            "transaction_confirmation",
            Decimal(len(confirmed)) / Decimal(len(in_period)) * HUNDRED,
            None,
            {
                "confirmed_transactions": len(confirmed),
                "all_transactions": len(in_period),
            },
        )
    else:
        add_component(
            "transaction_confirmation",
            None,
            "no_transactions",
            {"confirmed_transactions": 0, "all_transactions": 0},
        )

    if not confirmed:
        document_reason = "no_confirmed_transactions"
        document_score = None
    elif not evidence_ids:
        document_reason = "no_evidence_records"
        document_score = None
    else:
        document_reason = None
        record_share = Decimal(len(evidence_ids)) / Decimal(len(confirmed_ids))
        verified_share = Decimal(len(verified_ids)) / Decimal(len(confirmed_ids))
        document_score = HUNDRED * (
            Decimal("0.5") * record_share + Decimal("0.5") * verified_share
        )
    add_component(
        "supporting_documents",
        document_score,
        document_reason,
        {
            "transactions_flagged_documented": len(confirmed_document_flags),
            "transactions_with_evidence_record": len(evidence_ids),
            "transactions_with_verified_method": len(verified_ids),
            "flagged_without_evidence_record": len(confirmed_document_flags - evidence_ids),
            "physical_file_availability": "unknown",
        },
    )

    evaluable = [component for component in components if component["evaluable"]]
    evaluated_weight = sum(component["weight"] for component in evaluable)
    weighted_total = sum(
        (
            component["score"] * Decimal(component["weight"])
            for component in evaluable
        ),
        Decimal("0"),
    )
    overall_score = (
        (weighted_total / Decimal(evaluated_weight)).quantize(
            ONE_DECIMAL, rounding=ROUND_HALF_UP
        )
        if evaluated_weight
        else None
    )
    monthly_history = [
        {
            "month": row["month"],
            "income_tnd": _decimal(row.get("income_tnd")),
            "expense_tnd": _decimal(row.get("expense_tnd")),
        }
        for row in sorted(monthly, key=lambda row: row["month"])
    ]

    strengths = [
        component["key"]
        for component in evaluable
        if component["score"] >= config.STRENGTH_POINT_THRESHOLD
    ]
    needed: list[str] = []
    if not confirmed:
        needed.append("review_confirmed_activity")
    if not income_months:
        needed.append("income_information")
    elif len(income_months) < config.MIN_INCOME_MONTHS_FOR_REGULARITY:
        needed.append("more_income_months")
    if not evidence_ids:
        needed.append("link_supporting_documents")
    if confirmed_document_flags - evidence_ids:
        needed.append("check_document_links")
    needed.append("verify_physical_document_access")

    return {
        "as_of": as_of,
        "period_start": period_start,
        "period_end": period_end,
        "score": overall_score,
        "coverage_percent": Decimal(evaluated_weight),
        "evaluable_weight": evaluated_weight,
        "weights": config.WEIGHTS,
        "thresholds": {
            "lookback_months": config.LOOKBACK_MONTHS,
            "minimum_income_months_for_regularity": config.MIN_INCOME_MONTHS_FOR_REGULARITY,
            "strength_point_threshold": config.STRENGTH_POINT_THRESHOLD,
        },
        "components": components,
        "strengths": strengths,
        "additional_information_needed": list(dict.fromkeys(needed)),
        "human_review_required": [
            "verify_physical_document_access",
            "review_recorded_financial_operations",
            "check_identity_and_access_rights",
        ],
        "data_used": {
            "transaction_count": len(in_period),
            "confirmed_transaction_count": len(confirmed),
            "confirmed_active_months": len(confirmed_months),
            "confirmed_income_months": len(income_months),
            "confirmed_income_tnd": income_total,
            "confirmed_expenses_tnd": expense_total,
            "transactions_flagged_documented": len(confirmed_document_flags),
            "transactions_with_evidence_record": len(evidence_ids),
            "transactions_with_verified_method": len(verified_ids),
            "transactions_with_unverified_method": len(evidence_ids - verified_ids),
            "flagged_without_evidence_record": len(confirmed_document_flags - evidence_ids),
            "physical_file_availability": "unknown",
            "partial_payment_amounts_available": False,
            "repayment_history_available": False,
            "balance_is_cash": False,
        },
        "monthly_history": monthly_history,
        "data_source": data_source,
        "limitations": [
            "indicative_not_credit_decision",
            "no_default_or_credit_probability_prediction",
            "balance_is_not_cash",
            "partial_payment_amounts_unavailable",
            "repayment_history_unavailable",
            "physical_document_storage_unavailable",
            "demographic_and_sensitive_attributes_excluded",
            "role_access_not_enforced",
        ],
    }
