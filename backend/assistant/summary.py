"""Résumé du mois en 3 phrases simples, à lire à voix haute.

Principe (pour éviter que l'IA invente des chiffres) :
1. Python calcule les FAITS (montants, évolution, plus grosse dépense…).
2. Le LLM ne fait que les rédiger en phrases simples, en français ou en tunisien.
3. Sans LLM (pas de clé, pas d'internet), un modèle de phrases prend le relais :
   le résumé s'affiche toujours.
"""
import re
from decimal import Decimal, ROUND_HALF_UP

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
    amount = Decimal(str(x)).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
    return f"{amount:,.3f}".replace(",", "\u00a0").rstrip("0").rstrip(".") + "\u00a0DT"


def _dinar(x: float) -> str:
    amount = Decimal(str(x)).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
    return "\u2066" + f"{amount:,.3f}".replace(",", "\u00a0").rstrip("0").rstrip(".") + "\u2069\u00a0دينار"


def _label(period: str, lang: str) -> str:
    if period == "all":
        return "depuis le début" if lang == "fr" else "من الأول"
    names = MOIS_FR if lang == "fr" else MOIS_AR
    return names[int(period[5:]) - 1]


def facts(user_id: str, period: str) -> dict:
    """Les chiffres du résumé, tous calculés en Python."""
    rows = data.transactions(user_id)
    financial_data = data.financial_metrics(user_id)
    selected = kpis.for_period(rows, period)
    metrics = financial_data["all"] if period == "all" and financial_data else (
        financial_data["months"].get(period) if financial_data else None
    )
    k = kpis.summary(selected, metrics)

    previous = None
    months = kpis.months(rows, financial_data)
    if period in months and months.index(period) > 0:
        previous_month = months[months.index(period) - 1]
        previous_metrics = financial_data["months"].get(previous_month) if financial_data else None
        previous = kpis.summary(kpis.for_period(rows, previous_month), previous_metrics)

    expenses = kpis.by_category(selected, "Expense")
    open_orders = [kpis.order_view(o) for o in data.orders(user_id) if o["OrderStatus"] != "Delivered"]
    need = sum(o["besoin_financement"] for o in open_orders)

    return {
        "periode": period,
        "revenus": float(k["revenus_confirmes"]),
        "depenses": float(k["depenses_confirmees"]),
        "difference_ventes_depenses": float(k["difference_ventes_depenses"]),
        "encaissements_connus": float(k["revenus_encaisses"]),
        "decaissements_connus": float(k["depenses_decaissees"]),
        "marge_pct": round(k["marge_nette"] * 100),
        "evolution_revenus_pct": (
            round((k["revenus_confirmes"] - previous["revenus_confirmes"]) / previous["revenus_confirmes"] * 100)
            if previous and previous["revenus_confirmes"] else None
        ),
        "plus_grosse_depense": expenses[0]["categorie"] if expenses else None,
        "plus_grosse_depense_pct": round(expenses[0]["part"] * 100) if expenses else None,
        "creances_connues": float(k["creances"]),
        "dettes_connues": float(k["dettes"]),
        "paiements_historiques_inconnus": k["paiements_historiques_inconnus"],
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
        s = [f"{debut}، سجّلت {_dinar(f['revenus'])} بيوعات و{_dinar(f['depenses'])} مصاريف. "
             f"الفرق بينهم {_dinar(f['difference_ventes_depenses'])}، وهذا موش الفلوس الموجودة عندك."]
        s.append(f"المقبوض المعروف {_dinar(f['encaissements_connus'])} والمدفوع المعروف "
                 f"{_dinar(f['decaissements_connus'])}.")
        if f["plus_grosse_depense"]:
            cat = CAT_AR.get(f["plus_grosse_depense"], f["plus_grosse_depense"])
            s.append(f"أكثر حاجة تصرف فيها هي {cat}: \u2066{f['plus_grosse_depense_pct']}٪\u2069 من المصاريف.")
        if f["besoin_financement"] > 0:
            s.append(f"الكوموندات اللي قاعدة تخدم فيهم يستحقو {_dinar(f['besoin_financement'])} تمويل.")
        elif f["a_confirmer"]:
            s.append(f"عندك {f['a_confirmer']} عمليات تستنى في التأكيد.")
        return " ".join(s)

    start = "Depuis le début" if f["periode"] == "all" else f"En {p}"
    s = [f"{start}, tu as enregistré {_dt(f['revenus'])} de ventes et {_dt(f['depenses'])} de dépenses. "
         f"La différence est de {_dt(f['difference_ventes_depenses'])}; ce n'est pas ta trésorerie."]
    s.append(f"Les encaissements connus sont de {_dt(f['encaissements_connus'])} et les décaissements "
             f"connus de {_dt(f['decaissements_connus'])}.")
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


PROMPT_FR = """Tu écris le résumé financier qu'une artisane tunisienne entend en ouvrant son application.
Écris EXACTEMENT 3 phrases courtes, en français simple, en tutoyant, sans markdown ni liste :
1) les ventes et dépenses confirmées, en distinguant clairement leur différence de la trésorerie ;
2) le point principal à surveiller ;
3) un conseil concret et réaliste.
Recopie les montants EXACTEMENT comme dans les FAITS, suivis de « DT ». N'invente aucun montant.
Ne promets jamais de crédit.
Période : {periode}
FAITS : {faits}"""

PROMPT_AR = """Tu écris le résumé financier qu'une artisane tunisienne entend en ouvrant son application.
Écris EXACTEMENT 3 phrases courtes en dialecte tunisien (derja), en tutoyant, sans markdown ni liste :
1) les ventes et dépenses confirmées, en distinguant clairement leur différence de la trésorerie ;
2) le point principal à surveiller ;
3) un conseil concret et réaliste.

RÈGLES D'ÉCRITURE OBLIGATOIRES :
- Uniquement l'alphabet arabe. AUCUNE lettre latine (pas de « DT », pas de mot français).
- Interdit d'écrire en arabizi (comme « 3andek », « 7aja », « kberti ») : écris عندك، حاجة، كبرت.
- Montants en chiffres, recopiés EXACTEMENT comme dans les FAITS, suivis du mot « دينار ».
- N'invente aucun montant. Ne promets jamais de crédit.
Exemple de style : « في نوفمبر دخلت 5650 دينار وصرفت 3728 دينار، يعني بقالك 1922 دينار. »

Période : {periode}
FAITS : {faits}"""

RAPPEL = ("ATTENTION : ta réponse précédente ne respectait pas les règles "
          "(lettres latines, ou montant absent des FAITS). Réécris-la en respectant strictement les règles.")

_ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")


def _numbers(text: str) -> list[int]:
    """Tous les nombres d'un texte : « 42 345 », « 42345 » ou « ٤٢٣٤٥ » -> 42345."""
    text = text.translate(_ARABIC_DIGITS)
    found = re.findall(r"\d+(?:[ \u00a0\u202f.,]\d{3})*", text)
    return [int(re.sub(r"\D", "", n)) for n in found]


def isolate_numbers(text: str) -> str:
    """Dans un texte arabe, garde chaque nombre lisible de gauche à droite (« 26 531 » et non « 531 26 »)."""
    if not re.search(r"[\u0600-\u06FF]", text):
        return text
    return re.sub(r"\d+(?:[ \u00a0\u202f.,]\d{3})*(?:\s?[%٪])?",
                  lambda m: "\u2066" + m.group(0).replace(" ", "\u00a0") + "\u2069", text)


def is_valid(text: str, f: dict, lang: str) -> bool:
    """Garde-fou : refuse un résumé en lettres latines (arabe) ou avec un montant inventé."""
    if not text:
        return False
    if lang == "ar" and re.search(r"[A-Za-z]", text):
        return False
    allowed = {abs(int(v)) for v in f.values() if isinstance(v, (int, float))}
    allowed.add(int(f["periode"][:4]) if f["periode"] != "all" else 0)
    for n in _numbers(text):
        # Petits nombres (pourcentages, nombre d'opérations) : acceptés.
        # Grands nombres (montants) : doivent exister dans les faits, à 1 dinar près.
        if n > 100 and not any(abs(n - a) <= 1 for a in allowed):
            return False
    return True


def month_summary(user_id: str, period: str, lang: str) -> tuple[str, str]:
    """Renvoie (texte, source) avec source = "llm" ou "secours"."""
    f = facts(user_id, period)
    key = (user_id, period, lang, tuple(sorted(f.items())))
    if key in _cache:  # mêmes faits -> même résumé, sans rappeler le LLM
        return _cache[key], "llm"

    # En arabe, on donne directement le nom arabe de la catégorie, pour éviter le mélange de langues
    faits = dict(f)
    if lang == "ar" and faits["plus_grosse_depense"]:
        faits["plus_grosse_depense"] = CAT_AR.get(faits["plus_grosse_depense"], faits["plus_grosse_depense"])
    prompt = (PROMPT_AR if lang == "ar" else PROMPT_FR).format(periode=_label(period, lang), faits=faits)

    try:
        messages = [{"role": "user", "content": prompt}]
        for _ in range(2):  # un essai + une seconde chance si la réponse ne passe pas la vérification
            text = ask_llm(messages)
            if is_valid(text, f, lang):
                text = isolate_numbers(text)
                _cache[key] = text
                return text, "llm"
            print(f"[LLM] Résumé refusé par la vérification ({lang}) : {text[:120]}")
            messages = [{"role": "user", "content": prompt + "\n\n" + RAPPEL}]
    except Exception:  # pas de clé, pas de réseau, réponse inattendue : on ne bloque jamais l'écran
        pass
    return template(f, lang), "secours"
