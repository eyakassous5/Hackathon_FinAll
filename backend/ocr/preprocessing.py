import cv2
from pathlib import Path

# Racine du projet Hackathon_FinAll
BASE_DIR = Path(__file__).resolve().parents[2]


def preprocess_image(image_path, method="contrast"):

    # 1. Charger l'image originale
    image = cv2.imread(str(image_path))

    if image is None:
        raise ValueError(
            f"Impossible de lire : {image_path}"
        )

    # 2. Convertir en niveaux de gris
    gray = cv2.cvtColor(
        image, cv2.COLOR_BGR2GRAY
    )

    # 3. Choisir la methode de traitement
    if method == "gray":

        processed = gray

    elif method == "contrast":

        clahe = cv2.createCLAHE(
            clipLimit=2.0,
            tileGridSize=(8, 8)
        )

        processed = clahe.apply(gray)

    elif method == "denoise":

        processed = cv2.fastNlMeansDenoising(
            gray, None, 10, 7, 21
        )

    elif method == "threshold":

        processed = cv2.adaptiveThreshold(
            gray,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            31,
            11
        )

    else:
        raise ValueError("Methode inconnue")

    return processed


# Fonction pour enregistrer l'image traitee
def save_processed_image(image_path, method):

    processed = preprocess_image(
        image_path, method
    )

    # Creer automatiquement le dossier processed
    output_dir = BASE_DIR / "data" / "ocr" / "processed"

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    # Generer automatiquement le nom de l'image
    output_path = output_dir / (
        f"{Path(image_path).stem}_{method}.png"
    )

    # Enregistrer l'image
    if not cv2.imwrite(str(output_path), processed):
        raise IOError("Echec de sauvegarde")

    return output_path


# Programme principal pour tester les 4 methodes
if __name__ == "__main__":

    image_path = (
        BASE_DIR
        / "data"
        / "ocr"
        / "receipts"
        / "ticket_002.jpg"
    )

    methods = [
        "gray",
        "contrast",
        "denoise",
        "threshold"
    ]

    for method in methods:

        path = save_processed_image(
            image_path, method
        )

        print("Image enregistree :", path)

    print("\nPretraitement termine avec succes !")