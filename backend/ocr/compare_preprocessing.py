import csv
import json
from pathlib import Path

from backend.ocr.ocr_engine import extract_document

# Racine du projet
BASE_DIR = Path(__file__).resolve().parents[2]

DATA_DIR = BASE_DIR / "data" / "ocr"

# Dossier des resultats de comparaison
OUTPUT_DIR = DATA_DIR / "comparison"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Les cinq versions de notre image
images = {
    "original": DATA_DIR / "receipts" / "ticket_002.jpg",

    "gray": DATA_DIR / "processed" / "ticket_002_gray.png",

    "contrast": DATA_DIR / "processed" / "ticket_002_contrast.png",

    "denoise": DATA_DIR / "processed" / "ticket_002_denoise.png",

    "threshold": DATA_DIR / "processed" / "ticket_002_threshold.png"
}

report = []

# Comparer les differentes methodes
for method, image_path in images.items():

    print("\n" + "=" * 50)
    print("Methode :", method)
    print("=" * 50)

    try:

        # Executer PaddleOCR
        result = extract_document(
            image_path,
            lang="fr"
        )

        # Recuperer les indicateurs
        confidence = round(
            result["average_confidence"] * 100, 2
        )

        lines = result["number_of_lines"]

        duration = result["processing_time_seconds"]

        # Afficher le texte reconnu
        print(result["raw_text"])

        print("\nConfiance :", confidence, "%")
        print("Nombre de textes :", lines)
        print("Temps :", duration, "s")

        # Enregistrer les resultats detailles
        json_path = OUTPUT_DIR / (
            f"ticket_002_{method}_ocr.json"
        )

        with open(
            json_path, "w", encoding="utf-8"
        ) as file:

            json.dump(
                result,
                file,
                ensure_ascii=False,
                indent=4
            )

        # Ajouter les indicateurs au rapport
        report.append({
            "method": method,
            "confidence_percent": confidence,
            "number_of_lines": lines,
            "time_seconds": duration,
            "status": "success" if lines else "no_text"
        })

    except Exception as e:

        print("Erreur :", str(e))

        report.append({
            "method": method,
            "confidence_percent": "",
            "number_of_lines": 0,
            "time_seconds": "",
            "status": str(e)
        })


# Enregistrer le rapport CSV
csv_path = OUTPUT_DIR / "comparison_results.csv"

with open(
    csv_path,
    "w",
    newline="",
    encoding="utf-8-sig"
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=[
            "method",
            "confidence_percent",
            "number_of_lines",
            "time_seconds",
            "status"
        ],
        delimiter=";"
    )

    writer.writeheader()
    writer.writerows(report)


# Afficher le resume final
print("\n===== COMPARAISON TERMINEE =====\n")

for row in report:

    print(
        row["method"],
        "| Confiance :", row["confidence_percent"],
        "| Textes :", row["number_of_lines"],
        "| Temps :", row["time_seconds"],
        "| Statut :", row["status"]
    )

print("\nRapport disponible :", csv_path)