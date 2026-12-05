"""Calcul des indicateurs du dashboard.

Les définitions suivent le KPI_Dictionary et les mesures DAX du pack BI :
seules les transactions confirmées entrent dans les totaux.
Ces fonctions sont « pures » : elles reçoivent des listes et renvoient des
dictionnaires, ce qui les rend faciles à tester et à réutiliser (assistant IA,
passeport financier).
"""
from backend.dashboard import data


def _sum(rows: list[dict]) -> float:
    return round(sum(t["AmountTND"] for t in rows), 2)


def _ratio(a: float, b: float) -> float:
    return round(a / b, 4) if b else 0.0


def months(rows: list[dict]) -> list[str]:
    return sorted({t["Month"] for t in rows})


def for_period(rows: list[dict], period: str) -> list[dict]:
    """period = "all" ou un mois au format "YYYY-MM"."""
    return rows if period == "all" else [t for t in rows if t["Month"] == period]


def summary(rows: list[dict]) -> dict:
    confirmed = [t for t in rows if t["ConfirmationStatus"] == "Confirmed"]
    income = [t for t in confirmed if t["TransactionType"] == "Income"]
    expense = [t for t in confirmed if t["TransactionType"] == "Expense"]
    revenue, spent = _sum(income), _sum(expense)
    cashed = _sum([t for t in income if t["PaymentStatus"] == "Paid"])
    return {
        "revenus_confirmes": revenue,
        "depenses_confirmees": spent,
        "solde_net": round(revenue - spent, 2),
        "marge_nette": _ratio(revenue - spent, revenue),
        "revenus_encaisses": cashed,
        # Définition DAX : revenus confirmés non « Paid ». Un paiement partiel
        # est compté en entier tant que le montant déjà reçu n'est pas saisi.
        "creances": round(revenue - cashed, 2),
        "nb_transactions": len(rows),
        "taux_confirmation": _ratio(len(confirmed), len(rows)),
        "taux_justificatif": _ratio(
            sum(t["EvidenceStatus"] == "DocumentSupported" for t in rows), len(rows)
        ),
    }


def monthly(rows: list[dict]) -> list[dict]:
    return [{"mois": m, **summary(for_period(rows, m))} for m in months(rows)]


def by_category(rows: list[dict], kind: str = "Expense") -> list[dict]:
    cats = data.categories()
    totals: dict[str, float] = {}
    for t in rows:
        if t["ConfirmationStatus"] == "Confirmed" and t["TransactionType"] == kind:
            totals[t["CategoryID"]] = totals.get(t["CategoryID"], 0) + t["AmountTND"]
    grand = sum(totals.values())
    return sorted(
        (
            {
                "categorie_id": c,
                "categorie": cats[c]["CategoryName"],
                "montant": round(v, 2),
                "part": _ratio(v, grand),
            }
            for c, v in totals.items()
        ),
        key=lambda x: -x["montant"],
    )


def input_sources(rows: list[dict]) -> dict[str, float]:
    counts: dict[str, int] = {}
    for t in rows:
        counts[t["InputSource"]] = counts.get(t["InputSource"], 0) + 1
    return {k: _ratio(v, len(rows)) for k, v in counts.items()}


def order_view(o: dict) -> dict:
    """Marge et besoin de financement d'une commande (lien avec F6)."""
    estimated = o["ActualCostTND"] is None
    cost = o["EstimatedCostTND"] if estimated else o["ActualCostTND"]
    margin = o["OrderAmountTND"] - cost
    need = max(0.0, cost - o["CustomerAdvanceTND"] - o["OwnContributionTND"])
    return {
        "commande_id": o["OrderID"],
        "client": o["CustomerName"],
        "date_commande": o["OrderDate"],
        "livraison_prevue": o["ExpectedDeliveryDate"],
        "montant": o["OrderAmountTND"],
        "avance_client": o["CustomerAdvanceTND"],
        "cout": round(cost, 2),
        "cout_estime": estimated,
        "apport_baya": o["OwnContributionTND"],
        "marge": round(margin, 2),
        "marge_pct": _ratio(margin, o["OrderAmountTND"]),
        "besoin_financement": round(need, 2),
        "statut": o["OrderStatus"],
    }


def transaction_view(t: dict) -> dict:
    return {
        "id": t["TransactionID"],
        "date": t["TransactionDate"],
        "type": t["TransactionType"],
        "categorie": data.categories()[t["CategoryID"]]["CategoryName"],
        "montant": t["AmountTND"],
        "saisie": t["InputSource"],
        "confirmee": t["ConfirmationStatus"] == "Confirmed",
        "justificatif": t["EvidenceStatus"] == "DocumentSupported",
        "paiement": t["PaymentStatus"],
        "commande_id": t["OrderID"] or None,
    }
