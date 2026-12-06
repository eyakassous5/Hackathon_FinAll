
from decimal import Decimal

from backend.ocr.financial_parser import (
    extract_financial_fields,
    parse_tnd_amount
)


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


# ==========================================
# NORMALISATION DE LA DEVISE
# ==========================================

def normalize_currency(currency):

    if not currency:
        return None

    currency = currency.strip().upper()

    tunisian_currencies = {
        "DT",
        "D.T",
        "D.T.",
        "TND",
        "DINAR TUNISIEN",
        "DINARS TUNISIENS",
        "د.ت",
        "د.ت."
    }

    if currency in tunisian_currencies:
        return "TND"

    return currency


# ==========================================
# VALIDATION FINANCIERE
# ==========================================

def validate_financial_data(data, raw_text):

    data = dict(data)

    warnings = list(data.get("warnings") or [])

    # 1. Normaliser la devise avant les controles

    data["currency"] = normalize_currency(
        data.get("currency")
    )

    # 2. Extraction deterministe Python

    checks = extract_financial_fields(raw_text)

    warnings.extend(checks["warnings"])

    supported = data["document_type"] in {
        "Invoice",
        "Receipt",
        "Photo"
    }

    # ==========================================
    # CORRECTION DES DONNEES FINANCIERES
    # ==========================================

    if (
        supported
        and not checks["multiple_documents"]
        and data["currency"] == "TND"
    ):

        total = checks["total_tnd"]

        # 3. Correction du montant total

        if total is not None:

            corrected_total = float(total)

            amount_changed = (
                data.get("amount_tnd") != corrected_total
            )

            if amount_changed:

                warnings.append(
                    "Montant corrige a partir du texte OCR : "
                    "a confirmer."
                )

                # Ne pas conserver un ancien montant paye
                # potentiellement incorrect.

                data["paid_amount_tnd"] = None
                data["payment_status"] = None

            # Synchroniser les deux champs

            data["amount"] = corrected_total
            data["amount_tnd"] = corrected_total

            data["amount_source"] = checks["amount_source"]

        # 4. Correction du paiement

        if (
            checks["payment_status"] is not None
            and checks["paid_amount_tnd"] is not None
        ):

            if (
                data["payment_status"]
                != checks["payment_status"]
            ):

                warnings.append(
                    "Statut de paiement rectifie "
                    "selon les montants OCR."
                )

            data["payment_status"] = checks["payment_status"]

            data["paid_amount_tnd"] = float(
                checks["paid_amount_tnd"]
            )

        elif (
            checks["remaining_amount_tnd"] is not None
            and checks["remaining_amount_tnd"] > 0
        ):

            data["payment_status"] = None
            data["paid_amount_tnd"] = None

            warnings.append(
                "Solde positif : paiement a verifier."
            )

        # 5. Controle prudent de la date

        detected_date = checks["transaction_date"]

        normalized_text = raw_text.lower()

        due_date_markers = (
            "échéance",
            "echeance",
            "à payer avant",
            "a payer avant",
            "date limite",
            "due date",
            "تاريخ الاستحقاق"
        )

        has_due_date = any(
            marker in normalized_text
            for marker in due_date_markers
        )

        if detected_date is not None:

            if has_due_date:

                # Ne pas remplacer la date de facturation
                # par une date qui pourrait etre une echeance.

                warnings.append(
                    "Date de facturation et echeance "
                    "a distinguer."
                )

                if data["transaction_date"] != detected_date:
                    data["transaction_date"] = None

            else:

                if data["transaction_date"] != detected_date:

                    warnings.append(
                        "Date proposee selon le format "
                        "tunisien JJ/MM/AAAA."
                    )

                data["transaction_date"] = detected_date

    # ==========================================
    # DOCUMENTS MULTIPLES
    # ==========================================

    if checks["multiple_documents"]:

        for field in (
            "document_number",
            "transaction_type",
            "category",
            "amount",
            "amount_tnd",
            "paid_amount_tnd",
            "payment_status",
            "transaction_date",
            "amount_source"
        ):

            data[field] = None

        warnings.append(
            "Plusieurs documents detectes : "
            "analyser les documents separement."
        )

    # ==========================================
    # VERIFICATION DE LA CATEGORIE
    # ==========================================

    category = data["category"]
    tx_type = data["transaction_type"]

    if (
        category in INCOME_CATEGORIES
        and tx_type != "Income"
    ) or (
        category in EXPENSE_CATEGORIES
        and tx_type != "Expense"
    ):

        warnings.append(
            "Categorie incompatible avec le type."
        )

        data["category"] = None

    # ==========================================
    # VERIFICATION DU MONTANT SOURCE
    # ==========================================

    source = data["amount_source"]

    if (
        not source
        or " ".join(source.split())
        not in " ".join(raw_text.split())
    ):

        warnings.append(
            "Montant source non verifiable "
            "dans le texte OCR."
        )

    elif data["currency"] == "TND":

        parsed = parse_tnd_amount(source)

        if (
            parsed is None
            or (
                data["amount_tnd"] is not None
                and parsed != Decimal(
                    str(data["amount_tnd"])
                )
            )
        ):

            warnings.append(
                "Montant source a verifier."
            )

    # ==========================================
    # VERIFICATION DE LA DEVISE
    # ==========================================

    if data["currency"] != "TND":

        warnings.append(
            "Devise etrangere ou inconnue."
        )

    # ==========================================
    # VERIFICATION DES CHAMPS MANQUANTS
    # ==========================================

    for field in (
        "amount_tnd",
        "transaction_date",
        "payment_status",
        "category",
        "transaction_type"
    ):

        if data[field] is None:

            warnings.append(
                f"{field} a confirmer."
            )

    # ==========================================
    # CARACTERE PROFESSIONNEL
    # ==========================================

    if data["is_business_transaction"] is not True:

        warnings.append(
            "Caractere professionnel a confirmer."
        )

    if not supported:

        warnings.append(
            "Ne pas enregistrer automatiquement "
            "ce document."
        )

    # ==========================================
    # COHERENCE DU PAIEMENT
    # ==========================================

    amount = data["amount_tnd"]
    paid = data["paid_amount_tnd"]
    status = data["payment_status"]

    if amount is not None and paid is not None:

        a = Decimal(str(amount))
        p = Decimal(str(paid))

        incoherent = (
            p < 0
            or p > a
            or (status == "Paid" and p != a)
            or (status == "Partial" and not 0 < p < a)
            or (status == "Pending" and p != 0)
        )

        if incoherent:

            warnings.append(
                "Paiement incoherent : a confirmer."
            )

            data["payment_status"] = None
            data["paid_amount_tnd"] = None

    # ==========================================
    # COMPATIBILITE AVEC SUPABASE
    # ==========================================

    if amount is not None:

        a = Decimal(str(amount))

        if a != a.quantize(Decimal("0.01")):

            warnings.append(
                "La base actuelle ne conserve "
                "que deux decimales."
            )

        if a > Decimal("99999999.99"):

            warnings.append(
                "Montant trop grand "
                "pour la base actuelle."
            )

    # Supprimer les alertes dupliquees

    data["warnings"] = list(
        dict.fromkeys(warnings)
    )

    return data
