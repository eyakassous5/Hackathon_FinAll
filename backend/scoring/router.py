import logging
from datetime import date

import psycopg
from fastapi import APIRouter, HTTPException

from backend.scoring.calculations import calculate_readiness
from backend.scoring.data import InvalidScoringUserId, load_user_finances
from backend.scoring.financing_simulation import calculate_financing_simulation
from backend.scoring.schemas import (
    FinancingSimulationInput,
    FinancingSimulationOutput,
    ReadinessAnalysis,
)

router = APIRouter(prefix="/scoring", tags=["SCORING"])
logger = logging.getLogger(__name__)


@router.post("/simulate-financing", response_model=FinancingSimulationOutput)
def simulate_financing(body: FinancingSimulationInput):
    try:
        return calculate_financing_simulation(**body.model_dump())
    except ValueError as error:
        raise HTTPException(422, str(error)) from error


@router.get("/{user_id}", response_model=ReadinessAnalysis)
def get_readiness_analysis(user_id: str):
    as_of = date.today()
    try:
        financial_data = load_user_finances(user_id, as_of)
    except InvalidScoringUserId as error:
        raise HTTPException(422, "Identifiant utilisateur invalide.") from error
    except (psycopg.Error, OSError):
        logger.exception("Unable to load microfinance readiness data")
        raise HTTPException(
            503,
            "Les données nécessaires à l’analyse ne sont pas disponibles pour le moment.",
        )

    return calculate_readiness(
        transactions=financial_data["transactions"],
        monthly_finances=financial_data["monthly_finances"],
        evidence_records=financial_data["evidence_records"],
        as_of=as_of,
        data_source=financial_data["data_source"],
    )
