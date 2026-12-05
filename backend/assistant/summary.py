"""Résumé du mois en 3 phrases simples, à lire à voix haute.

Principe (pour éviter que l'IA invente des chiffres) :
1. Python calcule les FAITS (montants, évolution, plus grosse dépense…).
2. Le LLM ne fait que les rédiger en phrases simples, en français ou en tunisien.
3. Sans LLM (pas de clé, pas d'internet), un modèle de phrases prend le relais :
   le résumé s'affiche toujours.
"""
from backend.assistant.llm import ask_llm
from backend.dashboard import data, kpis

MOIS_FR = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet",
           "août", "septembre", "octobre", "novembre", "décembre"]
MOIS_AR = ["جانفي", "فيفري", "مارس", "أفريل", "ماي", "جوان", "جويلية",
           "أوت", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]

CAT_AR = {"Ventes produits": "بيع السلعة", "Prestations": "الخدمات", "Matières premières": "المواد الأولية",
          "Transport": "النقل", "Loyer": "الكراء", "Électricité et eau": "الضو والماء",
          "Main-d'œuvre": "اليد العاملة", "Emballage": "التغليف", "Marketing": "الإشهار",
          "Autres charges": "مصاريف أخرى"}

_cache: dict[tuple, str] = {}


# Espace insécable (\u00a0) entre les milliers : sinon, en arabe (droite à gauche),
# « 2 322 » s'afficherait « 322 2 ».
def _dt(x: float) -> str:
    return f"{x:,.0f}".replace(",", "\u00a0") + "\u00a0DT"


def _dinar(x: float) -> str:
    # \u2066 … \u2069 isolent le nombre : il reste lisible de gauche à droite dans le texte arabe
    return "\u2066" + f"{x:,.0f}".replace(",", "\u00a0") + "\u2069\u00a0دينار"


def _label(period: str, lang: str) -> str:
    if period == "all":
        return "depuis le début" if lang == "fr" else "من الأول"
    names = MOIS_FR if lang == "fr" else MOIS_AR
    return names[int(period[5:]) - 1]


def facts(user_id: str, period: str) -> dict:
    """Les chiffres du résumé, tous calculés en Python."""
    rows = data.transactions(user_id)
    selected = kpis.for_period(rows, period)
    k = kpis.summary(selected)

    previous = None
    months = kpis.months(rows)
    if period in months and months.index(period) > 0:
        previous = kpis.summary(kpis.for_period(rows, months[months.index(period) - 1]))

    expenses = kpis.by_category(selected, "Expense")
    open_orders = [kpis.order_view(o) for o in data.orders(user_id) if o["OrderStatus"] != "Delivered"]
    need = sum(o["besoin_financement"] for o in open_orders)

    return {
        "periode": period,
        "revenus": round(k["revenus_confirmes"]),
        "depenses": round(k["depenses_confirmees"]),
        "solde_net": round(k["solde_net"]),
        "marge_pct": round(k["marge_nette"] * 100),
        "evolution_revenus_pct": (
            round((k["revenus_confirmes"] - previous["revenus_confirmes"]) / previous["revenus_confirmes"] * 100)
            if previous and previous["revenus_confirmes"] else None
        ),
        "plus_grosse_depense": expenses[0]["categorie"] if expenses else None,
        "plus_grosse_depense_pct": round(expenses[0]["part"] * 100) if expenses else None,
        "creances": round(k["creances"]),
        "a_confirmer": sum(t["ConfirmationStatus"] != "Confirmed" for t in selected),
        "justificatifs_pct": round(k["taux_justificatif"] * 100),
        "commandes_en_cours": len(open_orders),
        "besoin_financement": round(need),
    }


def template(f: dict, lang: str) -> str:
    """Résumé sans IA, à partir des mêmes faits (secours)."""
    p = _label(f["periode"], lang)
    if lang == "ar":
        debut = p if f["periode"] == "all" else f"في {p}"
        s = [f"{debut}، دخلت {_dinar(f['revenus'])} وصرفت {_dinar(f['depenses'])}، يعني بقالك {_dinar(f['solde_net'])}."]
        if f["plus_grosse_depense"]:
            cat = CAT_AR.get(f["plus_grosse_depense"], f["plus_grosse_depense"])
            s.append(f"أكثر حاجة تصرف فيها هي {cat}: \u2066{f['plus_grosse_depense_pct']}٪\u2069 من المصاريف.")
        if f["besoin_financement"] > 0:
            s.append(f"الكوموندات اللي قاعدة تخدم فيهم يستحقو {_dinar(f['besoin_financement'])} تمويل.")
        elif f["a_confirmer"]:
            s.append(f"عندك {f['a_confirmer']} عمليات تستنى في التأكيد.")
        return " ".join(s)

    start = "Depuis le début" if f["periode"] == "all" else f"En {p}"
    s = [f"{start}, tu as gagné {_dt(f['revenus'])} et dépensé {_dt(f['depenses'])} : "
         f"il te reste {_dt(f['solde_net'])}."]
    if f["evolution_revenus_pct"] is not None:
        sens = "de plus" if f["evolution_revenus_pct"] >= 0 else "de moins"
        s[0] += f" C'est {abs(f['evolution_revenus_pct'])} % {sens} que le mois d'avant."
    if f["plus_grosse_depense"]:
        s.append(f"Ta plus grosse dépense est « {f['plus_grosse_depense']} » "
                 f"({f['plus_grosse_depense_pct']} % de tes dépenses).")
    if f["besoin_financement"] > 0:
        s.append(f"Tes commandes en cours demandent encore {_dt(f['besoin_financement'])} de financement.")
    elif f["a_confirmer"]:
        s.append(f"Tu as {f['a_confirmer']} opération(s) à confirmer pour qu'elles comptent.")
    return " ".join(s)


PROMPT = """Tu écris le résumé financier qu'une artisane tunisienne entend en ouvrant son application.
Écris EXACTEMENT 3 phrases courtes, en tutoyant, sans markdown ni liste :
1) ce qu'elle a gagné, dépensé et ce qu'il lui reste ;
2) le point principal à surveiller ;
3) un conseil concret et réaliste.
Utilise UNIQUEMENT les chiffres des FAITS ci-dessous, arrondis, avec « DT ». N'invente aucun chiffre.
Ne promets jamais de crédit.
Langue : {langue}
Période : {periode}
FAITS : {faits}"""


def month_summary(user_id: str, period: str, lang: str) -> tuple[str, str]:
    """Renvoie (texte, source) avec source = "llm" ou "secours"."""
    f = facts(user_id, period)
    key = (user_id, period, lang, tuple(sorted(f.items())))
    if key in _cache:  # même faits -> même résumé, sans rappeler le LLM
        return _cache[key], "llm"

    langue = ("français simple" if lang == "fr"
              else "tunisien (derja) écrit en lettres arabes, mots simples du quotidien")
    try:
        text = ask_llm([{"role": "user", "content": PROMPT.format(
            langue=langue, periode=_label(period, "fr"), faits=f)}])
        _cache[key] = text
        return text, "llm"
    except Exception:  # pas de clé, pas de réseau, réponse inattendue : on ne bloque jamais l'écran
        return template(f, lang), "secours"
