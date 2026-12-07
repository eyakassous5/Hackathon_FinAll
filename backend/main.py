import ctranslate2
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from psycopg import OperationalError
from backend.common import db

# Importation des modules
from backend.voice.router import router as voice_router
from backend.ocr.router import router as ocr_router
from backend.dashboard.router import router as dashboard_router
from backend.assistant.router import router as assistant_router
from backend.transactions.router import router as transactions_router
from backend.transactions.finance_router import router as finance_router
from backend.financial_twin.router import router as financial_twin_router
from backend.scoring.router import router as scoring_router


# Creation de l'application
app = FastAPI(
    title="RIZ9I API",
    description="Plateforme intelligente d'inclusion financiere",
    version="1.0.0"
)


# Autoriser la communication avec React
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        f"http://{host}:{port}"
        for host in ("localhost", "127.0.0.1", "[::1]")
        for port in (5173, 5174, 4173)
    ],
    allow_methods=["*"],
    allow_headers=["*"]
)


# Integration des modules
app.include_router(voice_router)
app.include_router(ocr_router)
app.include_router(dashboard_router)
app.include_router(assistant_router)
app.include_router(transactions_router)
app.include_router(finance_router)
app.include_router(financial_twin_router)
app.include_router(scoring_router)


# Page principale
@app.get("/")
def home():
    return {
        "application": "RIZ9I",
        "message": "Bienvenue dans RIZ9I"
    }


# Verification du backend
@app.get("/health")
def health():
    return {
        "status": "ok"
    }


@app.get("/environment")
def environment():
    if db.LOCAL_V2:
        try:
            installed = db.query("SELECT to_regclass('riz9i_finance.v_transactions') IS NOT NULL AS ready")
            if not installed[0]["ready"]:
                raise HTTPException(503, "Schéma local V2 indisponible.")
        except (OperationalError, RuntimeError):
            raise HTTPException(503, "PostgreSQL local V2 indisponible.") from None
    return {"database_mode": db.MODE}
