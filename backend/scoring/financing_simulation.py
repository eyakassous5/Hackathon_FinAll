from decimal import Decimal, ROUND_HALF_UP
from typing import Any

CENT = Decimal("0.01")
MAX_MONEY = Decimal("99999999.99")
HUNDRED = Decimal("100")
MONTHS_PER_YEAR = Decimal("12")
ALLOWED_DURATIONS = frozenset({6, 12, 24, 36})


def _validate_money(name: str, amount: Decimal, *, allow_zero: bool) -> Decimal:
    if not amount.is_finite():
        raise ValueError(f"{name} doit être un montant valide.")
    if amount < 0 or (not allow_zero and amount == 0):
        requirement = "positif ou nul" if allow_zero else "strictement positif"
        raise ValueError(f"{name} doit être {requirement}.")
    if amount > MAX_MONEY:
        raise ValueError(f"{name} dépasse le montant maximal pris en charge.")
    if amount != amount.quantize(CENT):
        raise ValueError(f"{name} ne peut pas dépasser deux décimales.")
    return amount


def _capacity_analysis(
    *,
    monthly_cash_available_tnd: Decimal | None,
    personal_expenses_monthly_tnd: Decimal | None,
    existing_debt_payments_monthly_tnd: Decimal | None,
    estimated_monthly_payment_tnd: Decimal,
) -> tuple[dict[str, Any] | None, list[str]]:
    assumptions = {
        "monthly_cash_available_tnd": monthly_cash_available_tnd,
        "personal_expenses_monthly_tnd": personal_expenses_monthly_tnd,
        "existing_debt_payments_monthly_tnd": existing_debt_payments_monthly_tnd,
    }
    missing = [key for key, value in assumptions.items() if value is None]
    if missing:
        return None, missing

    cash_available = _validate_money(
        "Trésorerie mensuelle disponible",
        monthly_cash_available_tnd,
        allow_zero=True,
    )
    personal_expenses = _validate_money(
        "Charges personnelles mensuelles",
        personal_expenses_monthly_tnd,
        allow_zero=True,
    )
    debt_payments = _validate_money(
        "Remboursements mensuels existants",
        existing_debt_payments_monthly_tnd,
        allow_zero=True,
    )
    remaining_before = cash_available - personal_expenses - debt_payments
    return (
        {
            "monthly_cash_available_tnd": cash_available,
            "personal_expenses_monthly_tnd": personal_expenses,
            "existing_debt_payments_monthly_tnd": debt_payments,
            "remaining_before_simulation_tnd": remaining_before,
            "remaining_after_simulation_tnd": (
                remaining_before - estimated_monthly_payment_tnd
            ),
            "basis": "user_entered_hypotheses",
        },
        [],
    )


def calculate_financing_simulation(
    *,
    purpose: str,
    amount_tnd: Decimal,
    duration_months: int,
    annual_interest_rate_pct: Decimal,
    fees_tnd: Decimal,
    monthly_cash_available_tnd: Decimal | None = None,
    personal_expenses_monthly_tnd: Decimal | None = None,
    existing_debt_payments_monthly_tnd: Decimal | None = None,
) -> dict[str, Any]:
    """Estimate a flat-simple-interest repayment; never creates a real loan."""
    allowed_purposes = {"raw_materials", "machine", "order", "workshop"}
    if purpose not in allowed_purposes:
        raise ValueError("Le motif de financement n’est pas reconnu.")
    if duration_months not in ALLOWED_DURATIONS:
        raise ValueError("La durée doit être de 6, 12, 24 ou 36 mois.")

    principal = _validate_money("Le montant demandé", amount_tnd, allow_zero=False)
    fees = _validate_money("Les frais", fees_tnd, allow_zero=True)
    if not annual_interest_rate_pct.is_finite():
        raise ValueError("Le taux annuel doit être valide.")
    if annual_interest_rate_pct < 0 or annual_interest_rate_pct > HUNDRED:
        raise ValueError("Le taux annuel doit être compris entre 0 et 100 %.")
    if annual_interest_rate_pct != annual_interest_rate_pct.quantize(CENT):
        raise ValueError("Le taux annuel ne peut pas dépasser deux décimales.")

    interest = (
        principal
        * annual_interest_rate_pct
        * Decimal(duration_months)
        / (HUNDRED * MONTHS_PER_YEAR)
    ).quantize(CENT, rounding=ROUND_HALF_UP)
    total = principal + interest + fees
    if total > MAX_MONEY:
        raise ValueError("Le total dépasse le montant maximal pris en charge.")
    monthly_payment = (
        total / Decimal(duration_months)
    ).quantize(CENT, rounding=ROUND_HALF_UP)

    capacity, missing_capacity = _capacity_analysis(
        monthly_cash_available_tnd=monthly_cash_available_tnd,
        personal_expenses_monthly_tnd=personal_expenses_monthly_tnd,
        existing_debt_payments_monthly_tnd=existing_debt_payments_monthly_tnd,
        estimated_monthly_payment_tnd=monthly_payment,
    )
    return {
        "purpose": purpose,
        "principal_tnd": principal,
        "duration_months": duration_months,
        "annual_interest_rate_pct": annual_interest_rate_pct,
        "interest_tnd": interest,
        "fees_tnd": fees,
        "total_repayment_tnd": total,
        "estimated_monthly_payment_tnd": monthly_payment,
        "interest_method": "simple_flat",
        "capacity_analysis": capacity,
        "capacity_missing": missing_capacity,
    }
