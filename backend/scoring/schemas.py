from datetime import date
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class MonthlyFinance(BaseModel):
    month: str
    income_tnd: Decimal
    expense_tnd: Decimal


class ScoreComponent(BaseModel):
    key: str
    weight: int
    score: Decimal | None
    evaluable: bool
    formula: str
    reason: str | None
    data_used: dict[str, Any]


class ReadinessAnalysis(BaseModel):
    as_of: date
    period_start: date
    period_end: date
    score: Decimal | None
    coverage_percent: Decimal
    evaluable_weight: int
    weights: dict[str, int]
    thresholds: dict[str, int]
    components: list[ScoreComponent]
    strengths: list[str]
    additional_information_needed: list[str]
    human_review_required: list[str]
    data_used: dict[str, Any]
    monthly_history: list[MonthlyFinance]
    data_source: Literal["supabase", "csv-demo"]
    limitations: list[str]


class FinancingSimulationInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    purpose: Literal["raw_materials", "machine", "order", "workshop"]
    amount_tnd: Decimal = Field(
        ge=Decimal("0.01"), le=Decimal("99999999.99"), max_digits=10, decimal_places=2
    )
    duration_months: Literal[6, 12, 24, 36]
    annual_interest_rate_pct: Decimal = Field(
        ge=0, le=100, max_digits=5, decimal_places=2
    )
    fees_tnd: Decimal = Field(
        ge=0, le=Decimal("99999999.99"), max_digits=10, decimal_places=2
    )
    monthly_cash_available_tnd: Decimal | None = Field(
        default=None, ge=0, le=Decimal("99999999.99"), max_digits=10, decimal_places=2
    )
    personal_expenses_monthly_tnd: Decimal | None = Field(
        default=None, ge=0, le=Decimal("99999999.99"), max_digits=10, decimal_places=2
    )
    existing_debt_payments_monthly_tnd: Decimal | None = Field(
        default=None, ge=0, le=Decimal("99999999.99"), max_digits=10, decimal_places=2
    )


class CapacityAnalysis(BaseModel):
    monthly_cash_available_tnd: Decimal
    personal_expenses_monthly_tnd: Decimal
    existing_debt_payments_monthly_tnd: Decimal
    remaining_before_simulation_tnd: Decimal
    remaining_after_simulation_tnd: Decimal
    basis: Literal["user_entered_hypotheses"]


class FinancingSimulationOutput(BaseModel):
    purpose: Literal["raw_materials", "machine", "order", "workshop"]
    principal_tnd: Decimal
    duration_months: int
    annual_interest_rate_pct: Decimal
    interest_tnd: Decimal
    fees_tnd: Decimal
    total_repayment_tnd: Decimal
    estimated_monthly_payment_tnd: Decimal
    interest_method: Literal["simple_flat"]
    capacity_analysis: CapacityAnalysis | None
    capacity_missing: list[str]
