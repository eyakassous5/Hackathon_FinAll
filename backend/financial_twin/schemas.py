from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class MicrofinanceInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    principal_tnd: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    annual_interest_rate_pct: Decimal = Field(
        ge=0, le=100, max_digits=5, decimal_places=2
    )
    duration_months: int = Field(ge=1, le=120)
    fees_tnd: Decimal = Field(ge=0, max_digits=10, decimal_places=2)


class TwinSimulationInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    quantity: int = Field(gt=0, le=100000)
    sale_price_tnd: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    materials_cost_tnd: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    other_costs_tnd: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    material_increase_pct: Decimal = Field(
        default=Decimal("0"), ge=0, le=300, max_digits=5, decimal_places=2
    )
    sale_price_change_pct: Decimal = Field(
        default=Decimal("0"), ge=-100, le=300, max_digits=5, decimal_places=2
    )
    customer_advance_tnd: Decimal = Field(
        default=Decimal("0"), ge=0, max_digits=10, decimal_places=2
    )
    own_contribution_tnd: Decimal = Field(
        default=Decimal("0"), ge=0, max_digits=10, decimal_places=2
    )
    microfinance: MicrofinanceInput | None = None


class ScenarioAmounts(BaseModel):
    unit_sale_price_tnd: Decimal
    revenue_tnd: Decimal
    materials_cost_tnd: Decimal
    other_costs_tnd: Decimal
    total_cost_tnd: Decimal
    estimated_gain_tnd: Decimal
    financing_need_tnd: Decimal


class ScenarioChanges(BaseModel):
    revenue_tnd: Decimal
    total_cost_tnd: Decimal
    estimated_gain_tnd: Decimal
    financing_need_tnd: Decimal


class RepaymentEstimate(BaseModel):
    principal_tnd: Decimal
    interest_tnd: Decimal
    fees_tnd: Decimal
    total_repayment_tnd: Decimal
    average_monthly_payment_tnd: Decimal
    duration_months: int
    annual_interest_rate_pct: Decimal


class TwinSimulationOutput(BaseModel):
    before: ScenarioAmounts
    after: ScenarioAmounts
    changes: ScenarioChanges
    repayment: RepaymentEstimate | None


class ExistingOrder(BaseModel):
    order_id: int
    customer: str
    order_date: str | None
    expected_delivery_date: str | None
    order_amount_tnd: Decimal
    customer_advance_tnd: Decimal
    known_cost_tnd: Decimal | None
    cost_is_estimated: bool | None
    own_contribution_tnd: Decimal | None
    order_status: str
    linked_transactions: int
    cost_data_ambiguous: bool = False
