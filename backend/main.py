from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Importation des modules
from backend.voice.router import router as voice_router
from backend.ocr.router import router as ocr_router


# Creation de l'application
app = FastAPI(
    title="RIZ9I API",
    description="Plateforme intelligente d'inclusion financiere",
    version="1.0.0"
)


# Autoriser la communication avec React
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"]
)


# Integration des deux modules
app.include_router(voice_router)
app.include_router(ocr_router)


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