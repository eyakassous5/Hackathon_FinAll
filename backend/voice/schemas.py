import unicodedata
from datetime import date
from decimal import Decimal
from enum import Enum
from typing import Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class Intent(str, Enum):
    GREETING = "GREETING"
    CREATE_EXPENSE = "CREATE_EXPENSE"
    CREATE_INCOME = "CREATE_INCOME"
    ADD_TRANSACTION_DETAIL = "ADD_TRANSACTION_DETAIL"
    MODIFY_TRANSACTION = "MODIFY_TRANSACTION"
    DELETE_TRANSACTION_REQUEST = "DELETE_TRANSACTION_REQUEST"
    CANCEL_TRANSACTION = "CANCEL_TRANSACTION"
    CONFIRM_TRANSACTION = "CONFIRM_TRANSACTION"
    REJECT_TRANSACTION = "REJECT_TRANSACTION"
    CONSULT_TRANSACTIONS = "CONSULT_TRANSACTIONS"
    CONSULT_BALANCE = "CONSULT_BALANCE"
    GENERAL_QUESTION = "GENERAL_QUESTION"
    UNKNOWN_INTENT = "UNKNOWN_INTENT"


class ConversationStatus(str, Enum):
    IDLE = "IDLE"
    COLLECTING_INFORMATION = "COLLECTING_INFORMATION"
    WAITING_CONFIRMATION = "WAITING_CONFIRMATION"
    CONFIRMED = "CONFIRMED"
    CANCELLED = "CANCELLED"
    ERROR = "ERROR"


class Language(str, Enum):
    TUNISIAN_ARABIC = "TUNISIAN_ARABIC"
    FRENCH = "FRENCH"
    ENGLISH = "ENGLISH"
    MIXED = "MIXED"
    UNKNOWN = "UNKNOWN"


class TransactionType(str, Enum):
    EXPENSE = "expense"
    INCOME = "income"


class PaymentStatus(str, Enum):
    PAID = "paid"
    PARTIALLY_PAID = "partially_paid"
    UNPAID = "unpaid"


class MissingField(str, Enum):
    TRANSACTION_TYPE = "transaction_type"
    AMOUNT_TND = "amount_tnd"
    CATEGORY_NAME = "category_name"


_CATEGORY_ALIASES = {
    "material": "materials",
    "materials": "materials",
    "raw material": "materials",
    "raw materials": "materials",
    "wood": "materials",
    "bois": "materials",
    "materiau": "materials",
    "materiaux": "materials",
    "matiere premiere": "materials",
    "matieres premieres": "materials",
    "sale": "sales",
    "sales": "sales",
    "vente": "sales",
    "vente de meubles": "sales",
    "ventes": "sales",
    "vende": "sales",
    "vendre": "sales",
}


class TransactionDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")

    transaction_type: TransactionType | None = None
    amount_tnd: Decimal | None = None
    transaction_date: date | None = None
    category_name: str | None = Field(default=None, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    payment_status: PaymentStatus | None = None
    order_reference: str | None = Field(default=None, max_length=100)

    @field_validator("amount_tnd")
    @classmethod
    def amount_must_be_finite_and_positive(
        cls, value: Decimal | None
    ) -> Decimal | None:
        if value is not None and (not value.is_finite() or value <= 0):
            raise ValueError("amount_tnd must be a finite positive amount")
        return value

    @field_validator("category_name", "description", "order_reference")
    @classmethod
    def normalize_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        return stripped or None

    @field_validator("category_name")
    @classmethod
    def normalize_category_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = unicodedata.normalize("NFKD", value)
        normalized = (
            normalized.encode("ascii", "ignore").decode("ascii").casefold()
        )
        if normalized.startswith(("materials for ", "raw materials for ")):
            return "materials"
        if normalized.startswith(("sales of ", "sale of ")):
            return "sales"
        return _CATEGORY_ALIASES.get(normalized, value)


class TransactionUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    target_transaction_index: int = Field(ge=0)
    changes: TransactionDraft

    @model_validator(mode="after")
    def update_must_change_a_value(self) -> "TransactionUpdate":
        if not any(value is not None for value in self.changes.model_dump().values()):
            raise ValueError("changes must contain at least one non-null value")
        return self


class ModelExtraction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    intent: Intent
    language: Language
    assistant_message: str = Field(min_length=1, max_length=2000)
    transactions: list[TransactionDraft] = Field(default_factory=list, max_length=10)
    updates: list[TransactionUpdate] = Field(default_factory=list, max_length=10)

    @field_validator("assistant_message")
    @classmethod
    def assistant_message_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("assistant_message must not be blank")
        return value.strip()

    @model_validator(mode="after")
    def transaction_types_must_match_create_intent(self) -> "ModelExtraction":
        expected_type = {
            Intent.CREATE_EXPENSE: TransactionType.EXPENSE,
            Intent.CREATE_INCOME: TransactionType.INCOME,
        }.get(self.intent)
        if expected_type is not None and any(
            transaction.transaction_type not in (None, expected_type)
            for transaction in self.transactions
        ):
            raise ValueError("transaction type conflicts with the extraction intent")
        return self


class ConversationMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=5000)


class ConversationState(BaseModel):
    model_config = ConfigDict(extra="forbid")

    conversation_id: UUID = Field(default_factory=uuid4)
    status: ConversationStatus = ConversationStatus.IDLE
    language: Language = Language.UNKNOWN
    current_intent: Intent = Intent.UNKNOWN_INTENT
    pending_transactions: list[TransactionDraft] = Field(default_factory=list)
    confirmed_transactions: list[TransactionDraft] = Field(default_factory=list)
    history: list[ConversationMessage] = Field(default_factory=list, max_length=100)


class ConversationTurnInput(BaseModel):
    """Internal service input; state must come from trusted conversation storage."""

    model_config = ConfigDict(extra="forbid")

    message: str = Field(min_length=1, max_length=5000)
    state: ConversationState | None = None

    @field_validator("message")
    @classmethod
    def message_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("message must not be blank")
        return value.strip()


class VoiceChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str = Field(min_length=1, max_length=5000)
    response_language: Literal["fr", "ar"] | None = None
    conversation_id: UUID | None = None

    @field_validator("message")
    @classmethod
    def message_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("message must not be blank")
        return value.strip()


class TranscriptionResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1, max_length=5000)
    language: str | None = Field(default=None, max_length=20)
    language_probability: float | None = Field(default=None, ge=0, le=1)
    model_name: str | None = Field(default=None, exclude_if=lambda value: value is None)
    processing_seconds: float | None = Field(
        default=None, ge=0, exclude_if=lambda value: value is None
    )


class MissingInformation(BaseModel):
    transaction_index: int = Field(ge=0)
    fields: list[MissingField]


class ConversationTurnOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    state: ConversationState
    intent: Intent
    assistant_message: str
    missing_information: list[MissingInformation] = Field(default_factory=list)
    newly_confirmed_transactions: list[TransactionDraft] = Field(default_factory=list)
    ready_to_persist: bool = False
    persistence_status: Literal["not_attempted"] = "not_attempted"


class VoiceAudioResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    transcription: TranscriptionResult
    conversation: ConversationTurnOutput


class SpeechRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1, max_length=2000)
    language: Language = Language.UNKNOWN

    @field_validator("text")
    @classmethod
    def text_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("text must not be blank")
        return value.strip()


class DialogueResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    state: ConversationState
    missing_information: list[MissingInformation] = Field(default_factory=list)
    newly_confirmed_transactions: list[TransactionDraft] = Field(default_factory=list)
    ready_to_persist: bool = False
