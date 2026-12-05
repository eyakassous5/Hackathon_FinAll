import re
from decimal import Decimal
from pathlib import Path
import json


def normalize_digits(text):

    text = text.translate(
        str.maketrans(
            "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹",
            "01234567890123456789"
        )
    )

    return text.replace("٫", ".").replace("٬", " ")


def normalize_amount(value):

    value = normalize_digits(value)

    value = value.replace(" ", "")
    value = value.replace("\u00a0", "")
    value = value.replace("\u202f", "")

    value = value.replace(",", ".")

    return Decimal(value)


def extract_total_tnd(raw_text):

    text = normalize_digits(raw_text)

    # Rechercher un montant associe au total
    # et explicitement exprime en dinars.

    pattern = (
        r"(?im)^\s*"
        r"(?:TOTAL\s*TTC|MONTANT\s*TOTAL\s*TTC|"
        r"TOTAL\s+A\s+PAYER|المجموع|الإجمالي)"
        r"\s*[:=]?\s*"
        r"(\d{1,3}(?:[ \u00a0\u202f]\d{3})+|\d+)"
        r"([.,]\d{1,3})?"
        r"\s*(?:TND|DT|د\.?\s*ت\.?)"
        r"(?!\w)"
    )

    matches = list(re.finditer(pattern, text))

    candidates = []

    for match in matches:

        integer = match.group(1)
        decimal = match.group(2) or ""

        amount = normalize_amount(
            integer + decimal
        )

        candidates.append(amount)

    # Ne pas choisir arbitrairement
    # entre plusieurs montants differents.

    unique_amounts = set(candidates)

    if len(unique_amounts) != 1:
        return None

    return unique_amounts.pop()


if __name__ == "__main__":

    base_dir = Path(__file__).resolve().parents[2]

    input_file = (
        base_dir
        / "data"
        / "ocr"
        / "results"
        / "facture_001_ocr.json"
    )

    with open(input_file, encoding="utf-8") as file:

        data = json.load(file)

    amount = extract_total_tnd(
        data["raw_text"]
    )

    print("Montant detecte :", amount, "TND")