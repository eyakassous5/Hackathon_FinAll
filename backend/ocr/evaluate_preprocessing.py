import csv
import json
import time
from pathlib import Path

from backend.ocr.ocr_engine import extract_document
from backend.ocr.preprocessing import save_processed_image


BASE_DIR = Path(__file__).resolve().parents[2]

DATA_DIR = BASE_DIR / "data" / "ocr"

OUTPUT_DIR = DATA_DIR / "evaluation"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# Dossiers et langues
folders = {
    "printed": "fr",
    "receipts": "fr",
    "handwritten": "fr",
    "arabic": "ar",
    "mixed": "fr",
    "digital": "fr"
}

# Methodes a comparer
methods = ["original", "gray", "denoise"]

extensions = {".jpg", ".jpeg", ".png"}

report = []


for folder, lang in folders.items():

    folder_path = DATA_DIR / folder

    if not folder_path.exists():
        continue

    for image_path in sorted(folder_path.iterdir()):

        if not image_path.is_file():
            continue

        if image_path.suffix.lower() not in extensions:
            continue

        for method in methods:

            print("\n" + "=" * 50)
            print("Document :", image_path.name)
            print("Methode :", method)
            print("Langue :", lang)
            print("=" * 50)

            try:

                # Mesurer le temps du pretraitement
                start = time.perf_counter()

                if method == "original":
                    test_image = image_path
                else:
                    test_image = save_processed_image(
                        image_path, method
                    )

                preprocessing_time = (
                    time.perf_counter() - start
                )

                # Executer PaddleOCR
                result = extract_document(
                    test_image,
                    lang=lang
                )

                confidence = round(
                    result["average_confidence"] * 100,
                    2
                )

                ocr_time = result[
                    "processing_time_seconds"
                ]

                total_time = (
                    preprocessing_time + ocr_time
                )

                lines = result["number_of_lines"]

                # Afficher les resultats
                print("Confiance :", confidence, "%")
                print("Textes reconnus :", lines)
                print("Temps OCR :", ocr_time, "s")
                print("Temps total :", round(total_time, 3))

                # Enregistrer les resultats JSON
                json_path = OUTPUT_DIR / (
                    f"{folder}_{image_path.stem}"
                    f"_{method}_ocr.json"
                )

                with open(
                    json_path,
                    "w",
                    encoding="utf-8"
                ) as file:

                    json.dump(
                        result,
                        file,
                        ensure_ascii=False,
                        indent=4
                    )

                # Ajouter une ligne au rapport
                report.append({
                    "filename": image_path.name,
                    "document_type": folder,
                    "language": lang,
                    "method": method,
                    "confidence_percent": confidence,
                    "number_of_lines": lines,
                    "preprocessing_time": round(
                        preprocessing_time, 3
                    ),
                    "ocr_time": ocr_time,
                    "total_time": round(total_time, 3),
                    "status": "success" if lines else "no_text"
                })

            except Exception as e:

                print("Erreur :", str(e))

                report.append({
                    "filename": image_path.name,
                    "document_type": folder,
                    "language": lang,
                    "method": method,
                    "confidence_percent": "",
                    "number_of_lines": 0,
                    "preprocessing_time": "",
                    "ocr_time": "",
                    "total_time": "",
                    "status": str(e)
                })


# Enregistrer le rapport global
csv_path = OUTPUT_DIR / "evaluation_preprocessing.csv"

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

    print("\n===== EVALUATION TERMINEE =====")
    print("Nombre de tests :", len(report))
    print("Rapport disponible :", csv_path)

else:

    print("Aucune image trouvee.")