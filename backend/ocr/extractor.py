import json
import time
from pathlib import Path

from backend.ocr.llm_client import analyze_text
from backend.ocr.business_rules import validate_financial_data


BASE_DIR = Path(__file__).resolve().parents[2]


def extract_financial_data(raw_text):

    if not raw_text.strip():

        raise ValueError("Aucun texte exploitable")

    start = time.perf_counter()

    # Extraction intelligente avec Qwen
    data = analyze_text(raw_text)
    original_llm_data = dict(data)
    llm_elapsed = round(time.perf_counter() - start, 3)

    # Verification des regles financieres
    data = validate_financial_data(
        data,
        raw_text
    )

    return {

        "financial_data": data,
        "original_llm_data": original_llm_data,

        "llm_time_seconds": llm_elapsed,

        "requires_user_confirmation": True
    }


if __name__ == "__main__":

    # Resultat OCR deja disponible
    input_file = (
        BASE_DIR
        / "data"
        / "ocr"
        / "results"
        / "facture_001_ocr.json"
    )

    with open(
        input_file, encoding="utf-8"
    ) as file:

        ocr_data = json.load(file)

    # Envoyer uniquement le texte au LLM
    result = extract_financial_data(
        ocr_data["raw_text"]
    )

    print("\n===== RESULTAT LLM =====\n")

    print(json.dumps(
        result,
        ensure_ascii=False,
        indent=4
    ))

    # Creer le dossier des resultats LLM
    output_dir = (
        BASE_DIR
        / "data"
        / "ocr"
        / "llm_results"
    )

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    output_file = (
        output_dir / "facture_001_llm.json"
    )

    with open(
        output_file, "w", encoding="utf-8"
    ) as file:

        json.dump(
            result,
            file,
            ensure_ascii=False,
            indent=4
        )

    print("\nResultat enregistre :", output_file)
