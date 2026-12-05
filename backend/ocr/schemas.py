from datetime import date
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict


class FinancialExtraction(BaseModel):

    model_config = ConfigDict(extra="forbid")

    document_type: Literal[
        "Invoice",
        "Receipt",
        "Photo",
        "Quote",
        "DeliveryNote",
        "Unknown"
    ]

    document_number: str | None

    supplier_name: str | None

    transaction_date: date | None

    transaction_type: Literal[
        "Income", "Expense"
    ] | None

    category: Literal[
        "Ventes produits",
        "Prestations",
        "Matières premières",
        "Transport",
        "Loyer",
        "Électricité et eau",
        "Main-d'œuvre",
        "Emballage",
        "Marketing",
        "Autres charges"
    ] | None

    amount: float | None = Field(gt=0)

    currency: str | None

    amount_tnd: float | None = Field(gt=0)

    paid_amount_tnd: float | None = Field(ge=0)

    payment_status: Literal[
        "Paid", "Partial", "Pending"
    ] | None

    description: str | None

    is_business_transaction: bool | None

    amount_source: str | None

    warnings: list[str]