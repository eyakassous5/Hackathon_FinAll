#À quoi sert ce code ? Il prépare l'espace de travail de la personne 1. Elle ajoutera plus tard Whisper, le LLM et les fonctionnalités du comptable vocal dans ce dossier.
from fastapi import APIRouter

router = APIRouter(
    prefix="/voice",
    tags=["VOICE"]
)


@router.get("/test")
def test_voice():
    return {
        "module": "VOICE",
        "status": "success",
        "message": "Comptable vocal fonctionne"
    }