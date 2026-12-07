"""Module ASSISTANT : questions-réponses de Baya sur ses propres chiffres."""
import re
import unicodedata
from decimal import Decimal, ROUND_HALF_UP

import httpx
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from backend.assistant.context import build_context, system_prompt
from backend.assistant.llm import LLMNotConfigured, ask_llm
from backend.assistant.summary import CAT_AR, MOIS_AR, MOIS_FR, facts, isolate_numbers, month_summary
from backend.dashboard import data, kpis

router = APIRouter(prefix="/assistant", tags=["ASSISTANT"])

SUGGESTIONS = [
    "Combien j'ai gagné en octobre ?",
    "Quelle est ma plus grande catégorie de dépenses ?",
    "Combien mes clients me doivent-ils ?",
    "Quel est mon meilleur mois ?",
    "Résume mon activité.",
]


class Turn(BaseModel):
    question: str
    reponse: str


class AskRequest(BaseModel):
    user_id: str = "CL001"
    question: str = Field(min_length=1, max_length=500)
    historique: list[Turn] = Field(default_factory=list, max_length=6)
    lang: str = Field("fr", pattern="^(fr|ar)$")  # langue du site, pour la réponse de secours


class AskResponse(BaseModel):
    reponse: str
    source: str  # "llm" ou "secours"


@router.get("/test")
def test_assistant():
    return {"module": "ASSISTANT", "status": "success", "message": "Assistant fonctionne"}


@router.get("/suggestions")
def suggestions():
    return {"suggestions": SUGGESTIONS}


MONTH_NAMES = {
    name: index for index, names in enumerate((
        ("janvier", "janv", "جانفي"),
        ("février", "fevrier", "févr", "فيفري"),
        ("mars", "مارس"),
        ("avril", "avr", "أفريل"),
        ("mai", "ماي"),
        ("juin", "جوان"),
        ("juillet", "juil", "جويلية"),
        ("août", "aout", "أوت"),
        ("septembre", "sept", "سبتمبر"),
        ("octobre", "oct", "أكتوبر"),
        ("novembre", "nov", "نوفمبر"),
        ("décembre", "decembre", "déc", "ديسمبر"),
    ), start=1) for name in names
}


def _normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(char for char in text if not unicodedata.combining(char))
    return text.translate(str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي"}))


def _money(value) -> str:
    amount = Decimal(str(value)).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
    return f"{amount:,.3f}".replace(",", " ").rstrip("0").rstrip(".")


def _localized_money(value, lang: str) -> str:
    amount = _money(value)
    if lang == "ar":
        return f"\u2066{amount}\u2069 دينار"
    return f"{amount} DT"


def _period_for_month(month_number: int, months: list[str], year: str | None) -> str | None:
    candidates = [
        month for month in months
        if int(month[5:7]) == month_number and (year is None or month[:4] == year)
    ]
    return max(candidates) if candidates else None


def _direct_answer(user_id: str, question: str, lang: str) -> str | None:
    """Répond aux questions financières prédéfinies depuis les vues et calculs locaux."""
    query = _normalize(question)
    rows = data.transactions(user_id)
    financial_data = data.financial_metrics(user_id)
    metrics_by_month = financial_data["months"] if financial_data else {}
    totals = financial_data["all"] if financial_data else None
    all_kpis = kpis.summary(rows, totals)
    months = kpis.months(rows, financial_data)

    def say(fr: str, ar: str) -> str:
        return ar if lang == "ar" else fr

    if any(term in query for term in ("meilleur mois", "best month", "اكثر شهر", "احسن شهر", "شنوة الشهر")):
        monthly = kpis.monthly(rows, financial_data)
        candidates = [item for item in monthly if item["revenus_confirmes"] > 0]
        if not candidates:
            return say(
                "Aucune vente confirmée ne permet d'identifier un meilleur mois.",
                "ما فماش بيوعات مؤكّدة كافية باش نحدّد أحسن شهر.",
            )
        best = max(candidates, key=lambda item: (item["revenus_confirmes"], item["mois"]))
        year, month = best["mois"].split("-")
        month_label = MOIS_FR[int(month) - 1] if lang != "ar" else MOIS_AR[int(month) - 1]
        return say(
            f"Ton meilleur mois enregistré est {month_label} {year}, avec "
            f"{_localized_money(best['revenus_confirmes'], lang)} de ventes confirmées.",
            f"أحسن شهر مسجّل هو {month_label} {year}، ببيوعات مؤكّدة قيمتها "
            f"{_localized_money(best['revenus_confirmes'], lang)}.",
        )

    if any(term in query for term in (
        "plus grande categorie de depenses", "plus grande categorie de depense",
        "plus grosse categorie de depenses", "categorie de depenses",
        "اكبر صنف مصاريف", "اكبر صنف",
    )):
        categories = kpis.by_category(rows, "Expense")
        if not categories:
            return say(
                "Aucune dépense confirmée n'est enregistrée par catégorie.",
                "ما فماش مصاريف مؤكّدة مسجّلة حسب الصنف.",
            )
        largest = categories[0]
        category_ar = CAT_AR.get(largest["categorie"], largest["categorie"])
        return say(
            f"Ta plus grande catégorie de dépenses est {largest['categorie']}, "
            f"avec {_localized_money(largest['montant'], lang)} de dépenses confirmées.",
            f"أكبر صنف مصاريف هو {category_ar}، بمصاريف مؤكّدة قيمتها "
            f"{_localized_money(largest['montant'], lang)}.",
        )

    if any(term in query for term in (
        "doivent", "me doit", "me doivent", "creance", "reste a recevoir",
        "clients owe", "يستحقولي", "يستحقلي", "فلوس الحرفاء", "باقي للقبض",
    )):
        unknown = all_kpis["creances_inconnues"]
        return say(
            f"Le reste à recevoir connu est de {_localized_money(all_kpis['creances'], lang)}."
            + (f" Le paiement reste inconnu pour {unknown} opération(s), donc le total dû ne peut pas être établi."
               if unknown else ""),
            f"الباقي المعروف للقبض هو {_localized_money(all_kpis['creances'], lang)}."
            + (f" وخلاص {unknown} عمليات مازال موش معروف، لذلك المجموع الكلّي ما ينجمش يتحدّد."
               if unknown else ""),
        )

    month_number = next(
        (number for name, number in MONTH_NAMES.items()
         if (re.search(rf"\b{re.escape(name)}\b", query) if name.isascii()
             else _normalize(name) in query)),
        None,
    )
    if month_number is not None and any(term in query for term in (
        "gagne", "revenu", "ventes", "combien", "دخل", "مداخيل", "قداش",
    )):
        year_match = re.search(r"\b(20\d{2})\b", query)
        period = _period_for_month(month_number, months, year_match.group(1) if year_match else None)
        if period is None:
            month_label = MOIS_FR[month_number - 1] if lang != "ar" else MOIS_AR[month_number - 1]
            return say(
                f"Aucune vente confirmée n'est enregistrée en {month_label}"
                + (f" {year_match.group(1)}." if year_match else "."),
                f"ما تسجّلت حتى بيعة مؤكّدة في شهر {month_label}."
            )
        month_metrics = metrics_by_month.get(period)
        monthly_kpis = kpis.summary(kpis.for_period(rows, period), month_metrics)
        year, month = period.split("-")
        month_label = MOIS_FR[int(month) - 1] if lang != "ar" else MOIS_AR[int(month) - 1]
        return say(
            f"En {month_label} {year}, tu as enregistré "
            f"{_localized_money(monthly_kpis['revenus_confirmes'], lang)} de ventes confirmées.",
            f"في {month_label} {year}، سجّلت بيوعات مؤكّدة قيمتها "
            f"{_localized_money(monthly_kpis['revenus_confirmes'], lang)}.",
        )

    if any(term in query for term in ("resume", "activite", "activité", "لخّص", "لخص", "نشاطي")):
        return say(
            f"Tu as enregistré {_localized_money(all_kpis['revenus_confirmes'], lang)} de ventes "
            f"et {_localized_money(all_kpis['depenses_confirmees'], lang)} de dépenses confirmées. "
            f"La différence ventes-dépenses est de "
            f"{_localized_money(all_kpis['difference_ventes_depenses'], lang)}; elle ne représente "
            f"pas ta trésorerie. Les encaissements connus sont de "
            f"{_localized_money(all_kpis['revenus_encaisses'], lang)} et les décaissements connus de "
            f"{_localized_money(all_kpis['depenses_decaissees'], lang)}.",
            f"سجّلت {_localized_money(all_kpis['revenus_confirmes'], lang)} بيوعات و"
            f"{_localized_money(all_kpis['depenses_confirmees'], lang)} مصاريف مؤكّدة. "
            f"الفرق بينهم {_localized_money(all_kpis['difference_ventes_depenses'], lang)}، "
            f"أما موش هو الفلوس الموجودة عندك. المقبوض المعروف "
            f"{_localized_money(all_kpis['revenus_encaisses'], lang)} والمدفوع المعروف "
            f"{_localized_money(all_kpis['depenses_decaissees'], lang)}.",
        )
    return None


def _unavailable(lang: str) -> str:
    if lang == "ar":
        return "المساعد المحلي موش متوفّر توّا، وما نجّمتش نحسب الإجابة من المعطيات الموجودة."
    return "L'assistant local n'est pas disponible et je ne peux pas calculer cette réponse avec les données disponibles."


@router.post("/ask", response_model=AskResponse)
def ask(req: AskRequest):
    if data.client(req.user_id) is None:
        raise HTTPException(404, f"Utilisateur {req.user_id} introuvable")

    answer = _direct_answer(req.user_id, req.question, req.lang)
    if answer is not None:
        return AskResponse(reponse=answer, source="calcul")

    messages = [
        {"role": "system", "content": system_prompt(req.user_id)},
        {"role": "user", "content": "DONNÉES :\n" + build_context(req.user_id)},
        {"role": "assistant", "content": "D'accord, j'ai les données. Quelle est ta question ?"},
    ]
    for turn in req.historique[-3:]:
        messages += [
            {"role": "user", "content": turn.question},
            {"role": "assistant", "content": turn.reponse},
        ]
    messages.append({"role": "user", "content": req.question})

    try:
        return AskResponse(reponse=isolate_numbers(ask_llm(messages)), source="llm")
    except (LLMNotConfigured, httpx.HTTPError, KeyError, IndexError, TypeError):
        return AskResponse(reponse=_unavailable(req.lang), source="secours")


class SummaryResponse(BaseModel):
    resume: str
    source: str  # "llm" ou "secours"
    faits: dict


@router.get("/resume/{user_id}", response_model=SummaryResponse)
def resume(
    user_id: str,
    period: str = Query("all", description='"all" ou un mois "YYYY-MM"'),
    lang: str = Query("fr", pattern="^(fr|ar)$", description="fr = français, ar = tunisien"),
):
    """Résumé du mois en 3 phrases, à afficher et lire à voix haute en haut du dashboard."""
    if data.client(user_id) is None:
        raise HTTPException(404, f"Utilisateur {user_id} introuvable")
    if period != "all" and not re.fullmatch(r"\d{4}-\d{2}", period):
        raise HTTPException(422, 'period doit valoir "all" ou "YYYY-MM"')
    text, source = month_summary(user_id, period, lang)
    return SummaryResponse(resume=text, source=source, faits=facts(user_id, period))
