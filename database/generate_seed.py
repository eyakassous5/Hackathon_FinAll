"""Génère database/02_seed.sql à partir des CSV de backend/data/.

Usage (depuis la racine du projet) :
    python database/generate_seed.py

À relancer seulement si les CSV changent. Le fichier 02_seed.sql produit
se colle ensuite dans l'éditeur SQL de Supabase.
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "backend" / "data"
OUT = ROOT / "database" / "02_seed.sql"

# fichier CSV -> (table SQL, {colonne CSV: colonne SQL}), dans l'ordre des clés étrangères
TABLES = [
    ("clients", "clients", {
        "UserID": "user_id", "ClientName": "client_name", "BusinessName": "business_name",
        "Sector": "sector", "BusinessType": "business_type", "Governorate": "governorate",
        "RegistrationDate": "registration_date", "Currency": "currency"}),
    ("categories", "categories", {
        "CategoryID": "category_id", "CategoryName": "category_name", "FinancialType": "financial_type"}),
    ("customers", "customers", {
        "CustomerID": "customer_id", "CustomerName": "customer_name", "CustomerType": "customer_type"}),
    ("orders", "orders", {
        "OrderID": "order_id", "UserID": "user_id", "CustomerID": "customer_id", "OrderDate": "order_date",
        "ExpectedDeliveryDate": "expected_delivery_date", "OrderAmountTND": "order_amount_tnd",
        "CustomerAdvanceTND": "customer_advance_tnd", "OrderStatus": "order_status"}),
    ("order_costs", "order_costs", {
        "OrderCostID": "order_cost_id", "OrderID": "order_id", "CostDescription": "cost_description",
        "EstimatedCostTND": "estimated_cost_tnd", "ActualCostTND": "actual_cost_tnd",
        "OwnContributionTND": "own_contribution_tnd"}),
    ("transactions", "transactions", {
        "TransactionID": "transaction_id", "UserID": "user_id", "TransactionDate": "transaction_date",
        "TransactionType": "transaction_type", "CategoryID": "category_id", "AmountTND": "amount_tnd",
        "InputSource": "input_source", "ConfirmationStatus": "confirmation_status",
        "EvidenceStatus": "evidence_status", "PaymentStatus": "payment_status", "OrderID": "order_id"}),
    ("evidence", "evidence", {
        "EvidenceID": "evidence_id", "TransactionID": "transaction_id", "EvidenceType": "evidence_type",
        "EvidenceDate": "evidence_date", "VerificationMethod": "verification_method"}),
]

# Colonnes identifiants : "CL001", "TX0042", "OC-ORD003"… deviennent 1, 42, 3…
ID_COLUMNS = {"user_id", "category_id", "customer_id", "order_id", "order_cost_id",
              "transaction_id", "evidence_id"}
# Clé primaire de chaque table, pour recaler le compteur automatique après l'import
PRIMARY_KEYS = {"clients": "user_id", "categories": "category_id", "customers": "customer_id",
                "orders": "order_id", "order_costs": "order_cost_id",
                "transactions": "transaction_id", "evidence": "evidence_id"}

NUMERIC = {"order_amount_tnd", "customer_advance_tnd", "estimated_cost_tnd", "actual_cost_tnd",
           "own_contribution_tnd", "amount_tnd"}


def sql_value(column: str, value: str) -> str:
    if value == "":
        return "NULL"
    if column in ID_COLUMNS:
        digits = "".join(ch for ch in value if ch.isdigit())
        return str(int(digits))
    if column in NUMERIC:
        return str(float(value))
    return "'" + value.replace("'", "''") + "'"


def main() -> None:
    lines = [
        "-- =====================================================================",
        "-- RIZ9I – Données de démonstration (Atelier Baya, dataset fictif)",
        "-- Fichier généré par database/generate_seed.py : ne pas modifier à la main.",
        "-- À exécuter après 01_schema.sql.",
        "-- =====================================================================",
        "BEGIN;",
    ]
    for csv_name, table, mapping in TABLES:
        with open(DATA / f"{csv_name}.csv", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        cols = list(mapping.values())
        values = [
            "    (" + ", ".join(sql_value(sql, r[src]) for src, sql in mapping.items()) + ")"
            for r in rows
        ]
        lines += ["", f"-- {table} ({len(rows)} lignes)",
                  f"INSERT INTO {table} ({', '.join(cols)}) VALUES",
                  ",\n".join(values) + ";"]

    lines += [
        "",
        "-- Recaler les compteurs automatiques : la prochaine transaction (voix, OCR)",
        "-- recevra l'identifiant qui suit le dernier importé (154 pour les transactions).",
    ]
    lines += [
        f"SELECT setval(pg_get_serial_sequence('{t}', '{pk}'), (SELECT MAX({pk}) FROM {t}));"
        for t, pk in PRIMARY_KEYS.items()
    ]
    lines += [
        "",
        "COMMIT;",
    ]
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{OUT.relative_to(ROOT)} généré")


if __name__ == "__main__":
    main()
