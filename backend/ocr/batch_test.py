import csv
from pathlib import Path

# Racine du projet
BASE_DIR = Path(__file__).resolve().parents[2]

DATA_DIR = BASE_DIR / "data" / "ocr"

# Dossiers et langues a utiliser
folders = {
    "printed": "fr",
    "receipts": "fr",
    "handwritten": "fr",
    "arabic": "ar",
    "mixed": "fr",
    "digital": "fr"
}

# Extensions acceptees
extensions = {".jpg", ".jpeg", ".png"}

def main():
    from backend.ocr.ocr_engine import extract_document, save_result

    # Liste des performances
    report = []

    for folder, lang in folders.items():

        folder_path = DATA_DIR / folder

        if not folder_path.exists():
            continue

        for image in sorted(folder_path.iterdir()):

            if not image.is_file():
                continue

            if image.suffix.lower() not in extensions:
                continue

            print("\n" + "=" * 50)
            print("Document :", image.name)
            print("Langue :", lang)
            print("=" * 50)

            try:
                # Executer le moteur OCR existant
                result = extract_document(image, lang=lang)

                # Enregistrer le resultat JSON
                save_result(result)

                # Afficher le texte
                print(result["raw_text"])

                # Afficher les performances
                confidence = result["average_confidence"]
                duration = result["processing_time_seconds"]

                print("\nConfiance :", round(confidence * 100, 2), "%")
                print("Temps :", duration, "s")

                # Ajouter les performances au rapport
                report.append({
                    "filename": image.name,
                    "document_type": folder,
                    "language": lang,
                    "lines": result["number_of_lines"],
                    "confidence_percent": round(confidence * 100, 2),
                    "time_seconds": duration,
                    "status": "success" if result["number_of_lines"] else "no_text",
                    "error": ""
                })

            except Exception as e:

                print("Erreur :", str(e))

                report.append({
                    "filename": image.name,
                    "document_type": folder,
                    "language": lang,
                    "lines": 0,
                    "confidence_percent": "",
                    "time_seconds": "",
                    "status": "error",
                    "error": str(e)
                })

    # Enregistrer un rapport CSV global
    output_dir = DATA_DIR / "results"
    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = output_dir / "evaluation_ocr.csv"

    if report:

        with open(
            output_file,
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

        print("\n===== TESTS TERMINES =====")
        print("Documents analyses :", len(report))
        print("Rapport disponible :", output_file)

    else:
        print("Aucune image trouvee.")

if __name__ == "__main__":
    main()
