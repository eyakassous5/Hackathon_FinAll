from collections import defaultdict
from decimal import Decimal
from typing import Any

from fastapi import APIRouter, HTTPException

from backend.common import db
from backend.dashboard import data
from backend.financial_twin.calculations import simulate_financial_scenario
from backend.financial_twin.schemas import (
    ExistingOrder,
    TwinSimulationInput,
    TwinSimulationOutput,
)

router = APIRouter(prefix="/financial-twin", tags=["FINANCIAL TWIN"])


def _numeric_user_id(user_id: str) -> int | None:
    digits = "".join(character for character in str(user_id) if character.isdigit())
    return int(digits) if digits else None


def _date(value: Any) -> str | None:
    return value.isoformat() if value is not None else None


def _transaction_counts(rows: list[dict]) -> dict[int, int]:
    counts: dict[int, int] = defaultdict(int)
    for row in rows:
        order_id = row.get("order_id", row.get("OrderID"))
        if order_id not in (None, ""):
            counts[int(order_id)] += 1
    return counts


def _db_orders(user_id: str) -> list[dict]:
    numeric_id = _numeric_user_id(user_id)
    if numeric_id is None:
        return []
    rows = db.query(
        "SELECT order_id, client, order_date, expected_delivery_date, montant, "
        "avance_client, cout, cout_estime, apport, statut "
        "FROM v_commandes WHERE user_id = %s ORDER BY order_date, order_id",
        (numeric_id,),
    )
    transaction_rows = db.query(
        "SELECT order_id, COUNT(*) AS linked_transactions "
        "FROM transactions WHERE user_id = %s AND order_id IS NOT NULL "
        "GROUP BY order_id",
        (numeric_id,),
    )
    counts = {
        row["order_id"]: row["linked_transactions"]
        for row in transaction_rows
    }
    grouped: dict[int, list[dict]] = defaultdict(list)
    for row in rows:
        grouped[row["order_id"]].append(row)

    result = []
    for order_id, entries in grouped.items():
        entry = entries[0]
        ambiguous = len(entries) > 1
        result.append(
            {
                "order_id": order_id,
                "customer": entry["client"] or "",
                "order_date": _date(entry["order_date"]),
                "expected_delivery_date": _date(entry["expected_delivery_date"]),
                "order_amount_tnd": entry["montant"],
                "customer_advance_tnd": entry["avance_client"],
                "known_cost_tnd": None if ambiguous else entry["cout"],
                "cost_is_estimated": None if ambiguous else entry["cout_estime"],
                "own_contribution_tnd": None if ambiguous else entry["apport"],
                "order_status": entry["statut"],
                "linked_transactions": counts.get(order_id, 0),
                "cost_data_ambiguous": ambiguous,
            }
        )
    return result


def _csv_orders(user_id: str) -> list[dict]:
    orders = data.orders(user_id)
    counts = _transaction_counts(data.transactions(user_id))
    grouped: dict[int, list[dict]] = defaultdict(list)
    for order in orders:
        grouped[int(order["OrderID"])].append(order)

    result = []
    for order_id, entries in grouped.items():
        order = entries[0]
        ambiguous = len(entries) > 1
        known_cost = None
        estimated = None
        own_contribution = None
        if not ambiguous:
            raw_cost = (
                order["EstimatedCostTND"]
                if order["ActualCostTND"] is None
                else order["ActualCostTND"]
            )
            known_cost = Decimal(str(raw_cost)) if raw_cost is not None else None
            estimated = order["ActualCostTND"] is None
            own_contribution = (
                Decimal(str(order["OwnContributionTND"]))
                if order.get("OwnContributionTND") is not None
                else None
            )
        result.append(
            {
                "order_id": order_id,
                "customer": order["CustomerName"] or "",
                "order_date": order["OrderDate"] or None,
                "expected_delivery_date": order["ExpectedDeliveryDate"] or None,
                "order_amount_tnd": Decimal(str(order["OrderAmountTND"])),
                "customer_advance_tnd": Decimal(str(order["CustomerAdvanceTND"])),
                "known_cost_tnd": known_cost,
                "cost_is_estimated": estimated,
                "own_contribution_tnd": own_contribution,
                "order_status": order["OrderStatus"],
                "linked_transactions": counts.get(order_id, 0),
                "cost_data_ambiguous": ambiguous,
            }
        )
    return result


@router.get("/{user_id}/orders", response_model=list[ExistingOrder])
def list_existing_orders(user_id: str):
    return _db_orders(user_id) if db.is_configured() else _csv_orders(user_id)


@router.post("/calculate", response_model=TwinSimulationOutput)
def calculate_scenario(body: TwinSimulationInput):
    try:
        return simulate_financial_scenario(
            quantity=body.quantity,
            sale_price_tnd=body.sale_price_tnd,
            materials_cost_tnd=body.materials_cost_tnd,
            other_costs_tnd=body.other_costs_tnd,
            material_increase_pct=body.material_increase_pct,
            sale_price_change_pct=body.sale_price_change_pct,
            customer_advance_tnd=body.customer_advance_tnd,
            own_contribution_tnd=body.own_contribution_tnd,
            microfinance=(
                body.microfinance.model_dump()
                if body.microfinance is not None
                else None
            ),
        )
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
