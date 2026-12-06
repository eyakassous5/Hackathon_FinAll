import time

from backend.ocr.ocr_engine import extract_document
from backend.ocr.extractor import extract_financial_data


def analyze_document(image_path, lang="fr"):

    start = time.perf_counter()

    # 1. Extraire le texte avec PaddleOCR
    ocr_result = extract_document(
        image_path,
        lang=lang
    )

    # 2. Comprendre les donnees avec Qwen
    llm_result = extract_financial_data(
        ocr_result["raw_text"]
    )

    financial_data = llm_result["financial_data"]

    # 3. Verifier la confiance OCR
    if ocr_result["average_confidence"] < 0.85:

        financial_data["warnings"].append(
            "Confiance OCR faible : verifier le document."
        )

    # 4. Retourner le resultat complet
    return {

        "ocr": ocr_result,

        "financial_data": financial_data,
        "original_llm_data": llm_result["original_llm_data"],

        "llm_time_seconds": llm_result[
            "llm_time_seconds"
        ],

        "total_time_seconds": round(
            time.perf_counter() - start,
            3
        ),

        "requires_user_confirmation": True
    }
