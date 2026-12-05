import os
import httpx

from dotenv import load_dotenv

from backend.ocr.schemas import FinancialExtraction
from backend.ocr.prompts import SYSTEM_PROMPT


load_dotenv()

OLLAMA_URL = "http://127.0.0.1:11434/api/chat"

MODEL_NAME = os.getenv(
    "OCR_LLM_MODEL",
    "qwen2.5:3b-instruct"
)


def analyze_text(raw_text):

    payload = {

        "model": MODEL_NAME,

        "messages": [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": raw_text
            }
        ],

        "format": FinancialExtraction.model_json_schema(),

        "stream": False,

        "options": {
            "temperature": 0
        }
    }

    # Envoyer la requete au LLM
    response = httpx.post(
        OLLAMA_URL,
        json=payload,
        timeout=300.0
    )

    response.raise_for_status()

    # Recuperer la reponse
    content = response.json()["message"]["content"]

    # Valider la structure JSON avec Pydantic
    result = FinancialExtraction.model_validate_json(
        content
    )

    return result.model_dump(mode="json")