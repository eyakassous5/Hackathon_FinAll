from datetime import date
from decimal import Decimal
from typing import Literal
from uuid import UUID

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


class OCRTransactionConfirmation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    submission_id: UUID
    user_id: int = Field(default=1, gt=0)
    document_type: Literal["Invoice"]
    currency: Literal["TND"]
    transaction_date: date
    transaction_type: Literal["Income", "Expense"]
    category: str = Field(min_length=1, max_length=100)
    amount_tnd: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    paid_amount_tnd: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    payment_status: Literal["Paid"]
    is_business_transaction: Literal[True]