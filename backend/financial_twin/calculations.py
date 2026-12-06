from decimal import Decimal, ROUND_HALF_UP

CENT = Decimal("0.01")
HUNDRED = Decimal("100")
TWELVE = Decimal("12")
MAX_AMOUNT = Decimal("99999999.99")


def _money(value: Decimal) -> Decimal:
    rounded = value.quantize(CENT, rounding=ROUND_HALF_UP)
    if abs(rounded) > MAX_AMOUNT:
        raise ValueError("Le résultat dépasse le montant maximal pris en charge.")
    return rounded


def _scenario(
    *,
    quantity: int,
    sale_price_tnd: Decimal,
    materials_cost_tnd: Decimal,
    other_costs_tnd: Decimal,
    customer_advance_tnd: Decimal,
    own_contribution_tnd: Decimal,
) -> dict[str, Decimal]:
    revenue = _money(Decimal(quantity) * sale_price_tnd)
    materials = _money(materials_cost_tnd)
    total_cost = _money(materials + other_costs_tnd)
    gain = _money(revenue - total_cost)
    financing_need = _money(
        max(Decimal("0"), total_cost - customer_advance_tnd - own_contribution_tnd)
    )
    return {
        "unit_sale_price_tnd": _money(sale_price_tnd),
        "revenue_tnd": revenue,
        "materials_cost_tnd": materials,
        "other_costs_tnd": _money(other_costs_tnd),
        "total_cost_tnd": total_cost,
        "estimated_gain_tnd": gain,
        "financing_need_tnd": financing_need,
    }


def simulate_financial_scenario(
    *,
    quantity: int,
    sale_price_tnd: Decimal,
    materials_cost_tnd: Decimal,
    other_costs_tnd: Decimal,
    material_increase_pct: Decimal = Decimal("0"),
    sale_price_change_pct: Decimal = Decimal("0"),
    customer_advance_tnd: Decimal = Decimal("0"),
    own_contribution_tnd: Decimal = Decimal("0"),
    microfinance: dict | None = None,
) -> dict:
    """Calculs déterministes d'un scénario, sans lecture ni écriture de données."""
    before = _scenario(
        quantity=quantity,
        sale_price_tnd=sale_price_tnd,
        materials_cost_tnd=materials_cost_tnd,
        other_costs_tnd=other_costs_tnd,
        customer_advance_tnd=customer_advance_tnd,
        own_contribution_tnd=own_contribution_tnd,
    )

    adjusted_sale_price = _money(
        sale_price_tnd * (Decimal("1") + sale_price_change_pct / HUNDRED)
    )
    adjusted_materials = _money(
        materials_cost_tnd * (Decimal("1") + material_increase_pct / HUNDRED)
    )
    after = _scenario(
        quantity=quantity,
        sale_price_tnd=adjusted_sale_price,
        materials_cost_tnd=adjusted_materials,
        other_costs_tnd=other_costs_tnd,
        customer_advance_tnd=customer_advance_tnd,
        own_contribution_tnd=own_contribution_tnd,
    )

    changes = {
        key: _money(after[key] - before[key])
        for key in ("revenue_tnd", "total_cost_tnd", "estimated_gain_tnd", "financing_need_tnd")
    }
    repayment = _repayment(microfinance) if microfinance is not None else None
    return {"before": before, "after": after, "changes": changes, "repayment": repayment}


def _repayment(parameters: dict) -> dict[str, Decimal | int]:
    principal = parameters["principal_tnd"]
    interest = _money(
        principal
        * parameters["annual_interest_rate_pct"]
        / HUNDRED
        * Decimal(parameters["duration_months"])
        / TWELVE
    )
    fees = _money(parameters["fees_tnd"])
    total = _money(principal + interest + fees)
    return {
        "principal_tnd": _money(principal),
        "interest_tnd": interest,
        "fees_tnd": fees,
        "total_repayment_tnd": total,
        "average_monthly_payment_tnd": _money(total / Decimal(parameters["duration_months"])),
        "duration_months": parameters["duration_months"],
        "annual_interest_rate_pct": parameters["annual_interest_rate_pct"],
    }
