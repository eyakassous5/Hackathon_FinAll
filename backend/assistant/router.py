"""Module ASSISTANT : questions-réponses de Baya sur ses propres chiffres."""
import re

import httpx
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from backend.assistant.context import build_context, system_prompt
from backend.assistant.llm import LLMNotConfigured, ask_llm
from backend.assistant.summary import facts, isolate_numbers, month_summary
from backend.dashboard import data, kpis

router = APIRouter(prefix="/assistant", tags=["ASSISTANT"])

SUGGESTIONS = [
    "Combien j'ai gagné en octobre ?",
    "Quelle est ma plus grosse dépense ?",
    "Ma commande en cours est-elle rentable ?",
    "Résume mon activité pour la banque",
    "شنوة الشهر اللي خدمت فيه أكثر؟",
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


def _fallback(user_id: str, lang: str = "fr") -> str:
    """Réponse de secours si le LLM est indisponible (pas de clé, pas d'internet)."""
    k = kpis.summary(data.transactions(user_id))

    if lang == "ar":
        def dinar(x: float) -> str:
            return "\u2066" + f"{x:,.0f}".replace(",", "\u00a0") + "\u2069\u00a0دينار"

        return (
            "المساعد مش متوفّر توّا. هاذي أرقامك المهمة على كامل العام: "
            f"{dinar(k['revenus_confirmes'])} مداخيل مؤكّدة، {dinar(k['depenses_confirmees'])} مصاريف، "
            f"والصافي {dinar(k['solde_net'])} (هامش \u2066{round(k['marge_nette'] * 100)}\u00a0%\u2069)."
        )

    def dt(x: float) -> str:
        return f"{x:,.0f}".replace(",", " ") + " DT"

    return (
        "L'assistant IA n'est pas disponible pour le moment. Voici tes chiffres clés "
        f"de l'année : {dt(k['revenus_confirmes'])} de revenus confirmés, "
        f"{dt(k['depenses_confirmees'])} de dépenses et un solde net de "
        f"{dt(k['solde_net'])} (marge {round(k['marge_nette'] * 100)} %)."
    )


@router.post("/ask", response_model=AskResponse)
def ask(req: AskRequest):
    if data.client(req.user_id) is None:
        raise HTTPException(404, f"Utilisateur {req.user_id} introuvable")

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
    except (LLMNotConfigured, httpx.HTTPError, KeyError, IndexError):
        return AskResponse(reponse=_fallback(req.user_id, req.lang), source="secours")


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
