import csv
import json
import time
from pathlib import Path
from paddleocr import PaddleOCR

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data" / "ocr"

OUTPUT_DIR = DATA_DIR / "model_comparison"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# Documents representatifs
images = [
    DATA_DIR / "printed" / "facture_001.jpg",
    DATA_DIR / "printed" / "facture_004.jpg",
    DATA_DIR / "receipts" / "ticket_001.jpg",
    DATA_DIR / "receipts" / "ticket_002.jpg",
    DATA_DIR / "mixed" / "mixte_002.jpg"
]


# Modeles de detection a comparer
models = {
    "server": "PP-OCRv5_server_det",
    "mobile": "PP-OCRv5_mobile_det"
}


report = []


for model_type, model_name in models.items():

    print("\n===== MODELE :", model_type, "=====")

    # Initialisation du modele
    ocr = PaddleOCR(
        lang="fr",
        ocr_version="PP-OCRv5",
        text_detection_model_name=model_name,
        text_recognition_model_name=(
            "latin_PP-OCRv5_mobile_rec"
        ),
        device="cpu",
        use_doc_orientation_classify=False,
        use_doc_unwarping=False,
        use_textline_orientation=False,
        enable_mkldnn=False
    )

    for image_path in images:

        if not image_path.is_file():
            print("Image introuvable :", image_path)
            continue

        print("\nDocument :", image_path.name)

        start = time.perf_counter()

        results = ocr.predict(str(image_path))

        texts = []
        scores = []

        for result in results:

            texts.extend(result["rec_texts"])

            scores.extend([
                float(s)
                for s in result["rec_scores"]
            ])

        duration = time.perf_counter() - start

        confidence = (
            sum(scores) / len(scores) * 100
            if scores else 0
        )

        raw_text = "\n".join(texts)

        print(raw_text)

        print("\nConfiance :", round(confidence, 2))
        print("Textes reconnus :", len(texts))
        print("Temps :", round(duration, 3), "s")

        row = {
            "filename": image_path.name,
            "model": model_type,
            "confidence_percent": round(confidence, 2),
            "number_of_lines": len(texts),
            "time_seconds": round(duration, 3)
        }

        report.append(row)

        # Sauvegarder le texte pour verifier
        # les montants et les dates
        output_file = OUTPUT_DIR / (
            f"{image_path.stem}_{model_type}.json"
        )

        with open(
            output_file, "w", encoding="utf-8"
        ) as file:

            json.dump(
                {
                    **row,
                    "raw_text": raw_text
                },
                file,
                ensure_ascii=False,
                indent=4
            )

    del ocr


# Export du rapport global
csv_path = OUTPUT_DIR / "comparison_models.csv"

if report:

    with open(
        csv_path,
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=report[0].keys(),
            delimiter=";"
        )

        writer.writeheader()
        writer.writerows(report)

    print("\n===== COMPARAISON TERMINEE =====")
    print("Nombre de tests :", len(report))
    print("Rapport :", csv_path)