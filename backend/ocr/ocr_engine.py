import json
import time
from pathlib import Path
from functools import lru_cache
from paddleocr import PaddleOCR

BASE_DIR = Path(__file__).resolve().parents[2]


# Charger le modele une seule fois par langue
@lru_cache(maxsize=2)
def get_ocr_engine(lang="fr"):
    return PaddleOCR(
        lang=lang,
        ocr_version="PP-OCRv3" if lang == "ar" else "PP-OCRv5",
        device="cpu",
        use_doc_orientation_classify=False,
        use_doc_unwarping=False,
        use_textline_orientation=False,
        enable_mkldnn=False
    )


def extract_document(image_path, lang="fr"):

    image_path = Path(image_path)

    if not image_path.is_file():
        raise FileNotFoundError(
            f"Image introuvable : {image_path}"
        )

    # Charger le moteur OCR
    ocr = get_ocr_engine(lang)

    # Mesurer le temps de traitement
    start_time = time.perf_counter()

    results = ocr.predict(str(image_path))

    extracted_lines = []

    for result in results:

        texts = result["rec_texts"]
        scores = result["rec_scores"]
        boxes = result["rec_boxes"]

        for text, score, box in zip(
            texts, scores, boxes
        ):
            extracted_lines.append({
                "text": text,
                "confidence": round(float(score), 4),
                "position": box.tolist()
            })

    # Calculer la duree
    processing_time = time.perf_counter() - start_time

    # Regrouper le texte
    raw_text = "\n".join(
        line["text"] for line in extracted_lines
    )

    # Calculer la confiance moyenne
    average_confidence = (
        sum(line["confidence"] for line in extracted_lines)
        / len(extracted_lines)
        if extracted_lines else 0
    )

    return {
        "filename": image_path.name,
        "language": lang,
        "raw_text": raw_text,
        "lines": extracted_lines,
        "number_of_lines": len(extracted_lines),
        "average_confidence": round(average_confidence, 4),
        "processing_time_seconds": round(processing_time, 3)
    }


# Enregistrer les resultats OCR
def save_result(result):

    output_dir = BASE_DIR / "data" / "ocr" / "results"
    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = (
        output_dir
        / f"{Path(result['filename']).stem}_ocr.json"
    )

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(
            result,
            file,
            ensure_ascii=False,
            indent=4
        )

    return output_file


if __name__ == "__main__":

    image_path = (
        BASE_DIR
        / "data"
        / "ocr"
        / "printed"
        / "facture_001.jpg"
    )

    result = extract_document(image_path, lang="fr")

    print("\n===== TEXTE EXTRAIT =====\n")
    print(result["raw_text"])

    print("\n===== PERFORMANCE OCR =====\n")
    print("Nombre de lignes :", result["number_of_lines"])
    print("Confiance moyenne :", result["average_confidence"])
    print("Temps de traitement :", result["processing_time_seconds"], "s")

    output_file = save_result(result)

    print("\nResultat enregistre dans :", output_file)