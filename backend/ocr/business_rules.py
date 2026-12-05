import re
from decimal import Decimal


INCOME_CATEGORIES = {
    "Ventes produits",
    "Prestations"
}


EXPENSE_CATEGORIES = {
    "Matières premières",
    "Transport",
    "Loyer",
    "Électricité et eau",
    "Main-d'œuvre",
    "Emballage",
    "Marketing",
    "Autres charges"
}


def parse_tnd_amount(text):

    if not text:
        return None

    # Convertir les chiffres arabes
    text = text.translate(
        str.maketrans(
            "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹",
            "01234567890123456789"
        )
    )

    text = text.replace("٫", ".")
    text = text.replace("٬", " ")
    text = text.replace("\u202f", " ")

    pattern = (
        r"(?<![\d.,])"
        r"(\d{1,3}(?:[ \u00a0]\d{3})+|\d+)"
        r"([.,]\d{1,3})?"
        r"\s*(?:TND|DT|د\.?\s*ت\.?)"
        r"(?!\w)"
    )

    matches = list(re.finditer(
        pattern,
        text,
        re.IGNORECASE
    ))

    if len(matches) != 1:
        return None

    match = matches[0]

    integer = match.group(1)
    integer = integer.replace(" ", "")
    integer = integer.replace("\u00a0", "")

    decimal = match.group(2) or ""
    decimal = decimal.replace(",", ".")

    return Decimal(integer + decimal)


def validate_financial_data(data, raw_text):

    warnings = list(data["warnings"])

    category = data["category"]
    tx_type = data["transaction_type"]

    # 1. Verification de la categorie
    if category in INCOME_CATEGORIES:

        if tx_type != "Income":

            warnings.append(
                "Categorie incompatible avec le type."
            )

    if category in EXPENSE_CATEGORIES:

        if tx_type != "Expense":

            warnings.append(
                "Categorie incompatible avec le type."
            )

    # 2. Verification du montant
    source = data["amount_source"]

    normalized_text = " ".join(raw_text.split())
    normalized_source = " ".join(source.split()) if source else ""

    if normalized_source and normalized_source in normalized_text:

        parsed = parse_tnd_amount(normalized_source)

        if parsed is not None:

            proposed = data["amount_tnd"]

            if proposed is not None:

                if Decimal(str(proposed)) != parsed:

                    warnings.append(
                        "Montant LLM different du montant OCR."
                    )

        elif data["currency"] == "TND":

            warnings.append(
                "Format du montant TND a verifier."
            )

    else:

        warnings.append(
            "Montant source non verifiable dans le texte OCR."
        )

    # 3. Verification de la devise
    if data["currency"] != "TND":

        warnings.append(
            "Devise etrangere ou inconnue."
        )

    # 4. Verification des champs obligatoires
    required_fields = {
        "amount_tnd": "Montant TND manquant.",
        "transaction_date": "Date manquante.",
        "payment_status": "Paiement a confirmer.",
        "category": "Categorie a confirmer.",
        "transaction_type": "Type de transaction a confirmer."
    }

    for field, message in required_fields.items():

        if data[field] is None:
            warnings.append(message)

    # 5. Verification du caractere professionnel
    if data["is_business_transaction"] is not True:

        warnings.append(
            "Caractere professionnel a confirmer."
        )

    # 6. Verification du type de document
    if data["document_type"] in {
        "Quote", "DeliveryNote", "Unknown"
    }:

        warnings.append(
            "Ne pas enregistrer automatiquement ce document."
        )

    # 7. Verification du paiement
    amount = data["amount_tnd"]
    paid = data["paid_amount_tnd"]
    status = data["payment_status"]

    if amount is not None and paid is not None:

        total_value = Decimal(str(amount))
        paid_value = Decimal(str(paid))

        if paid_value > total_value:

            warnings.append(
                "Montant paye superieur au total."
            )

        if status == "Paid" and paid_value != total_value:

            warnings.append(
                "Paiement integral incoherent."
            )

        if status == "Partial" and not (
            0 < paid_value < total_value
        ):

            warnings.append(
                "Paiement partiel incoherent."
            )

        if status == "Pending" and paid_value != 0:

            warnings.append(
                "Statut non paye incoherent."
            )

    # 8. Respecter la precision de la base actuelle
    if amount is not None:

        value = Decimal(str(amount))

        if value != value.quantize(Decimal("0.01")):

            warnings.append(
                "La base actuelle ne conserve que deux decimales."
            )

        if value > Decimal("99999999.99"):

            warnings.append(
                "Montant trop grand pour la base actuelle."
            )

    # Supprimer les alertes en double
    data["warnings"] = list(dict.fromkeys(warnings))

    return data