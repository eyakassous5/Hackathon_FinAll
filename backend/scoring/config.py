"""Documented scoring parameters; none of these values is a credit decision."""

LOOKBACK_MONTHS = 12
MIN_INCOME_MONTHS_FOR_REGULARITY = 3
STRENGTH_POINT_THRESHOLD = 75

WEIGHTS = {
    "history": 20,
    "income_regularity": 20,
    "income_expense_balance": 25,
    "transaction_confirmation": 15,
    "supporting_documents": 20,
}

VERIFIED_EVIDENCE_METHODS = frozenset({"OCRValidated", "ManualReview"})

FORMULAS = {
    "history": "100 × min(confirmed active months in the last 12 months / 12, 1)",
    "income_regularity": (
        "100 × confirmed-income months / calendar months from first to last "
        "confirmed-income month; at least 3 income months required"
    ),
    "income_expense_balance": (
        "clamp(0, 100, 50 + 50 × (confirmed income - confirmed expenses) "
        "/ confirmed income); not a cash balance"
    ),
    "transaction_confirmation": (
        "100 × confirmed transactions / all recorded transactions in the last 12 months"
    ),
    "supporting_documents": (
        "100 × (0.5 × confirmed transactions with an evidence record / confirmed "
        "transactions + 0.5 × confirmed transactions with a recorded verified "
        "method / confirmed transactions); unevaluable if no evidence record exists"
    ),
}
