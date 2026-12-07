"""Calcul des indicateurs du dashboard.

Les définitions suivent le KPI_Dictionary et les mesures DAX du pack BI :
seules les transactions confirmées entrent dans les totaux.
Ces fonctions sont « pures » : elles reçoivent des listes et renvoient des
dictionnaires, ce qui les rend faciles à tester et à réutiliser (assistant IA,
passeport financier).
"""
from decimal import Decimal, ROUND_HALF_UP

from backend.dashboard import data

_MONEY_QUANTUM = Decimal("0.001")


def _amount(value) -> Decimal:
    return Decimal(str(value or 0)).quantize(_MONEY_QUANTUM, rounding=ROUND_HALF_UP)


def _sum(rows: list[dict]) -> Decimal:
    return _amount(sum((_amount(t["AmountTND"]) for t in rows), Decimal(0)))


def _ratio(a: float, b: float) -> float:
    return round(a / b, 4) if b else 0.0


def months(rows: list[dict], financial_data: dict | None = None) -> list[str]:
    available = {t["Month"] for t in rows}
    if financial_data:
        available.update(financial_data["months"])
    return sorted(available)


def for_period(rows: list[dict], period: str) -> list[dict]:
    """period = "all" ou un mois au format "YYYY-MM"."""
    return rows if period == "all" else [t for t in rows if t["Month"] == period]


def summary(rows: list[dict], financial_metrics: dict | None = None) -> dict:
    confirmed = [t for t in rows if t["ConfirmationStatus"] == "Confirmed"]
    income = [t for t in confirmed if t["TransactionType"] == "Income"]
    expense = [t for t in confirmed if t["TransactionType"] == "Expense"]
    if financial_metrics is not None:
        revenue = _amount(financial_metrics["recorded_sales_tnd"])
        spent = _amount(financial_metrics["recorded_expenses_tnd"])
        cashed = _amount(financial_metrics["cash_received_known_tnd"])
        disbursed = _amount(financial_metrics["cash_paid_known_tnd"])
        receivables = _amount(financial_metrics["receivables_known_tnd"])
        payables = _amount(financial_metrics["payables_known_tnd"])
        unknown_receivables = int(financial_metrics["receivables_unknown_count"])
        unknown_payables = int(financial_metrics["payables_unknown_count"])
        confirmed_count = int(financial_metrics["confirmed_count"])
        pending_count = int(financial_metrics["pending_count"])
        with_evidence = int(financial_metrics["confirmed_with_evidence"])
    else:
        revenue, spent = _sum(income), _sum(expense)
        cashed = _sum([t for t in income if t["PaymentStatus"] == "Paid"])
        disbursed = _sum([t for t in expense if t["PaymentStatus"] == "Paid"])
        receivables = _sum([t for t in income if t["PaymentStatus"] == "Pending"])
        payables = _sum([t for t in expense if t["PaymentStatus"] == "Pending"])
        unknown_receivables = sum(t["PaymentStatus"] == "Partial" for t in income)
        unknown_payables = sum(t["PaymentStatus"] == "Partial" for t in expense)
        confirmed_count = len(confirmed)
        pending_count = len(rows) - len(confirmed)
        with_evidence = sum(t["EvidenceStatus"] == "DocumentSupported" for t in confirmed)
    difference = _amount(revenue - spent)
    return {
        "revenus_confirmes": revenue,
        "depenses_confirmees": spent,
        "difference_ventes_depenses": difference,
        "solde_net": difference,
        "marge_nette": _ratio(float(difference), float(revenue)),
        "revenus_encaisses": cashed,
        "depenses_decaissees": disbursed,
        "creances": receivables,
        "dettes": payables,
        "creances_inconnues": unknown_receivables,
        "dettes_inconnues": unknown_payables,
        "paiements_historiques_inconnus": unknown_receivables + unknown_payables,
        "nb_transactions": len(rows),
        "taux_confirmation": _ratio(confirmed_count, confirmed_count + pending_count),
        "taux_justificatif": _ratio(
            with_evidence, confirmed_count
        ),
    }


def monthly(rows: list[dict], financial_data: dict | None = None) -> list[dict]:
    metrics_by_month = financial_data["months"] if financial_data else {}
    return [
        {"mois": m, **summary(for_period(rows, m), metrics_by_month.get(m))}
        for m in months(rows, financial_data)
    ]


def by_category(rows: list[dict], kind: str = "Expense") -> list[dict]:
    cats = data.categories()
    totals: dict[str, Decimal] = {}
    for t in rows:
        if t["ConfirmationStatus"] == "Confirmed" and t["TransactionType"] == kind:
            totals[t["CategoryID"]] = totals.get(t["CategoryID"], Decimal(0)) + _amount(t["AmountTND"])
    grand = sum(totals.values(), Decimal(0))
    return sorted(
        (
            {
                "categorie_id": c,
                "categorie": cats[c]["CategoryName"],
                "montant": _amount(v),
                "part": _ratio(float(v), float(grand)),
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
        "justificatif": t.get("HasEvidenceRecord", t["EvidenceStatus"] == "DocumentSupported"),
        "paiement": t["PaymentStatus"],
        "commande_id": t["OrderID"] or None,
        "montant_regle": t.get("KnownPaidTND"),
        "montant_restant": t.get("RemainingTND"),
        "historique_paiement_verifie": t.get("PaymentHistoryVerifiedAt") is not None,
        "reference": t.get("InvoiceReference"),
        "contrepartie": t.get("CounterpartyName"),
    }
