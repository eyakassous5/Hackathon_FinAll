"""Module DASHBOARD : tout ce dont l'écran du tableau de bord a besoin, en un appel."""
import re

from fastapi import APIRouter, HTTPException, Query

from backend.dashboard import data, kpis

router = APIRouter(prefix="/dashboard", tags=["DASHBOARD"])


@router.get("/test")
def test_dashboard():
    return {"module": "DASHBOARD", "status": "success", "message": "Dashboard fonctionne"}


@router.get("/{user_id}")
def get_dashboard(
    user_id: str,
    period: str = Query("all", description='"all" ou un mois "YYYY-MM"'),
):
    client = data.client(user_id)
    if client is None:
        raise HTTPException(404, f"Utilisateur {user_id} introuvable")
    if period != "all" and not re.fullmatch(r"\d{4}-\d{2}", period):
        raise HTTPException(422, 'period doit valoir "all" ou "YYYY-MM"')

    rows = data.transactions(user_id)
    financial_data = data.financial_metrics(user_id)
    available = kpis.months(rows, financial_data)
    selected = kpis.for_period(rows, period)
    selected_metrics = (
        financial_data["all"] if period == "all"
        else financial_data["months"].get(period)
    ) if financial_data else None

    previous = None
    if period in available and available.index(period) > 0:
        prev_month = available[available.index(period) - 1]
        previous_metrics = (
            financial_data["months"].get(prev_month) if financial_data else None
        )
        previous = {
            "mois": prev_month,
            **kpis.summary(kpis.for_period(rows, prev_month), previous_metrics),
        }

    return {
        "client": {
            "user_id": user_id,
            "nom": client["ClientName"],
            "entreprise": client["BusinessName"],
            "secteur": client["Sector"],
            "gouvernorat": client["Governorate"],
            "devise": client["Currency"],
        },
        "periode": period,
        "database_mode": data.source(),
        "mois_disponibles": available,
        "kpis": kpis.summary(selected, selected_metrics),
        "kpis_mois_precedent": previous,
        "par_mois": kpis.monthly(rows, financial_data),
        "depenses_par_categorie": kpis.by_category(selected, "Expense"),
        "revenus_par_categorie": kpis.by_category(selected, "Income"),
        "sources_saisie": kpis.input_sources(selected),
        "commandes": [kpis.order_view(o) for o in data.orders(user_id)],
        "transactions": [
            kpis.transaction_view(t)
            for t in sorted(selected, key=lambda t: t["TransactionDate"], reverse=True)
        ],
    }
