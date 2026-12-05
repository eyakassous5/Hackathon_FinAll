import json
import re
from json import JSONDecodeError
from decimal import Decimal, InvalidOperation

from pydantic import ValidationError

from backend.voice.llm_provider import (
    LLMProviderNotConfigured,
    StructuredLLMProvider,
)
from backend.voice.prompts import build_system_prompt, build_user_prompt
from backend.voice.schemas import (
    ConversationState,
    Intent,
    Language,
    ModelExtraction,
    TransactionDraft,
    TransactionType,
)


class StructuredExtractionError(ValueError):
    """Raised when the model response is not valid structured extraction data."""


_PERSISTENCE_CLAIM_PATTERNS = (
    re.compile(
        r"\b(?:has|have|was|were|is|are)\s+(?:now\s+)?(?:been\s+)?"
        r"(?:successfully\s+)?(?:saved|recorded|stored|persisted)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:a été|ont été|est|sont)\s+(?:bien\s+)?"
        r"(?:enregistré(?:e|s|es)?|sauvegardé(?:e|s|es)?)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:tsajlet|tetsajlet|tsajlou|tetsajlou|ta9aydet)\b",
        re.IGNORECASE,
    ),
    re.compile(r"(?:تم|جرى)\s+(?:حفظ|تسجيل)"),
)


def contains_persistence_claim(message: str) -> bool:
    return any(pattern.search(message) for pattern in _PERSISTENCE_CLAIM_PATTERNS)


_NUMERIC_TOKEN = re.compile(r"(?<!\w)\d+(?:[.,]\d+)?(?!\w)")
_WRITTEN_NUMBER = re.compile(
    r"\b(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|"
    r"eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|"
    r"eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|"
    r"eighty|ninety|hundred|thousand|zéro|deux|trois|quatre|cinq|"
    r"six|sept|huit|neuf|dix|onze|douze|treize|quatorze|quinze|"
    r"seize|vingt|trente|quarante|cinquante|soixante|cent|mille|"
    r"zouz|thnin|thletha|tlatha|arb3a|khamsa|khamsin|setta|sab3a|"
    r"thmenya|tes3a|3achra|3ichrin)\b|[٠-٩]+",
    re.IGNORECASE,
)
_MONEY_CONTEXT = re.compile(
    r"\b(?:tnd|dt|dinars?|amount|montant|price|prix|cost|coût|"
    r"spent|spend|paid|pay|received|receive|earned|earn|"
    r"dépens[ée]|payé|reçu|gagné|صرف|خلص|ربحت|قبضت)\b",
    re.IGNORECASE,
)
_CURRENCY = re.compile(r"\b(?:tnd|dt|dinars?)\b|دينار|دنانير", re.IGNORECASE)
_NUMBER_PREPOSITION = re.compile(r"\b(?:for|pour|à)\s+\d", re.IGNORECASE)
_SAME_AMOUNT_REFERENCE = re.compile(
    r"\b(?:same amount|same as before|same as last time|même montant|"
    r"pareil|nafs(?:\s+el)? montant)\b|نفس المبلغ",
    re.IGNORECASE,
)
_AMOUNT_QUESTION = re.compile(
    r"\b(?:amount|montant|how much|combien|9addech)\b|قداش|مبلغ",
    re.IGNORECASE,
)
_PRODUCT_SALE = re.compile(
    r"\b(?:vente|vendre|vendu|vend|sale|selling|sold|bi3t|ba3t|bi3)\b"
    r"|بيع|بعت|باع",
    re.IGNORECASE,
)
_MATERIALS_REFERENCE = re.compile(
    r"\b(?:bois|wood|matériel|materiel|matériaux|materiaux|"
    r"matière première|matiere premiere|raw materials?)\b",
    re.IGNORECASE,
)


def _assistant_asked_for_amount(state: ConversationState) -> bool:
    return bool(
        state.history
        and state.history[-1].role == "assistant"
        and _AMOUNT_QUESTION.search(state.history[-1].content)
    )


def _has_amount_input(message: str, state: ConversationState) -> bool:
    has_amount_context = bool(
        _MONEY_CONTEXT.search(message)
        or _CURRENCY.search(message)
        or _NUMBER_PREPOSITION.search(message)
        or _assistant_asked_for_amount(state)
    )
    if _NUMERIC_TOKEN.search(message):
        return has_amount_context
    if _WRITTEN_NUMBER.search(message):
        return has_amount_context
    return bool(
        _SAME_AMOUNT_REFERENCE.search(message)
        and any(item.amount_tnd is not None for item in state.pending_transactions)
    )


def _amount_is_grounded(
    amount: Decimal, message: str, state: ConversationState
) -> bool:
    numeric_tokens = _NUMERIC_TOKEN.findall(message)
    if numeric_tokens:
        try:
            numeric_values = {
                Decimal(token.replace(",", ".")) for token in numeric_tokens
            }
        except InvalidOperation:
            return False
        return amount in numeric_values and _has_amount_input(message, state)

    if _WRITTEN_NUMBER.search(message):
        return _has_amount_input(message, state)

    return bool(
        _SAME_AMOUNT_REFERENCE.search(message)
        and any(item.amount_tnd is not None for item in state.pending_transactions)
    )


def _amount_clarification(language: Language, category_missing: bool) -> str:
    if language == Language.FRENCH:
        if category_missing:
            return "Quel était le montant et quelle catégorie dois-je utiliser ?"
        return "Quel était le montant de cette opération ?"
    if language == Language.TUNISIAN_ARABIC:
        if category_missing:
            return "9addech el montant, w chnowa el catégorie?"
        return "9addech el montant mta3 el opération?"
    if language == Language.MIXED:
        if category_missing:
            return "Quel était le montant / 9addech el montant, et quelle catégorie ?"
        return "Quel était le montant / 9addech el montant?"
    if category_missing:
        return "What was the amount, and which category should I use?"
    return "What was the amount for this transaction?"


def _remove_unsupported_amounts(
    extraction: ModelExtraction,
    *,
    message: str,
    state: ConversationState,
) -> ModelExtraction:
    amount_was_removed = False
    transactions = []
    for transaction in extraction.transactions:
        if (
            transaction.amount_tnd is not None
            and not _amount_is_grounded(transaction.amount_tnd, message, state)
        ):
            transaction = transaction.model_copy(update={"amount_tnd": None})
            amount_was_removed = True
        transactions.append(transaction)

    updates = []
    for update in extraction.updates:
        changes = update.changes
        if (
            changes.amount_tnd is not None
            and not _amount_is_grounded(changes.amount_tnd, message, state)
        ):
            changes = changes.model_copy(update={"amount_tnd": None})
            update = update.model_copy(update={"changes": changes})
            amount_was_removed = True
        updates.append(update)

    if not amount_was_removed:
        return extraction

    category_missing = any(
        transaction.category_name is None for transaction in transactions
    )
    return extraction.model_copy(
        update={
            "transactions": transactions,
            "updates": updates,
            "assistant_message": _amount_clarification(
                extraction.language,
                category_missing,
            ),
        }
    )


def _ensure_create_amount_question(
    extraction: ModelExtraction,
    *,
    message: str,
    state: ConversationState,
) -> ModelExtraction:
    if (
        extraction.intent not in (Intent.CREATE_EXPENSE, Intent.CREATE_INCOME)
        or _has_amount_input(message, state)
        or (
            extraction.transactions
            and all(item.amount_tnd is not None for item in extraction.transactions)
        )
    ):
        return extraction

    category_missing = not extraction.transactions or any(
        transaction.category_name is None
        for transaction in extraction.transactions
    )
    return extraction.model_copy(
        update={
            "assistant_message": _amount_clarification(
                extraction.language,
                category_missing,
            )
        }
    )


def _normalize_product_sale_category(
    extraction: ModelExtraction, message: str
) -> ModelExtraction:
    if (
        extraction.intent != Intent.CREATE_INCOME
        or not _PRODUCT_SALE.search(message)
    ):
        return extraction
    transactions = [
        transaction.model_copy(update={"category_name": "sales"})
        for transaction in extraction.transactions
    ]
    return extraction.model_copy(update={"transactions": transactions})


def _repair_explicit_create_details(
    extraction: ModelExtraction,
    *,
    message: str,
    state: ConversationState,
) -> ModelExtraction:
    expected_type = {
        Intent.CREATE_EXPENSE: TransactionType.EXPENSE,
        Intent.CREATE_INCOME: TransactionType.INCOME,
    }.get(extraction.intent)
    if expected_type is None:
        return extraction

    explicit_amount: Decimal | None = None
    numeric_tokens = _NUMERIC_TOKEN.findall(message)
    if len(numeric_tokens) == 1 and _has_amount_input(message, state):
        try:
            candidate = Decimal(numeric_tokens[0].replace(",", "."))
        except InvalidOperation:
            candidate = None
        if candidate is not None and candidate.is_finite() and candidate > 0:
            explicit_amount = candidate

    transactions = list(extraction.transactions)
    if not transactions and (explicit_amount is not None or _MATERIALS_REFERENCE.search(message) or _PRODUCT_SALE.search(message)):
        transactions.append(
            TransactionDraft(
                transaction_type=expected_type,
                amount_tnd=explicit_amount,
                category_name=(
                    "materials"
                    if expected_type == TransactionType.EXPENSE
                    and _MATERIALS_REFERENCE.search(message)
                    else "sales"
                    if expected_type == TransactionType.INCOME
                    and _PRODUCT_SALE.search(message)
                    else None
                ),
                description=message.strip(),
            )
        )
    elif len(transactions) == 1:
        transaction = transactions[0]
        updates: dict[str, object] = {}
        if transaction.amount_tnd is None and explicit_amount is not None:
            updates["amount_tnd"] = explicit_amount
        if (
            expected_type == TransactionType.EXPENSE
            and _MATERIALS_REFERENCE.search(message)
        ):
            updates["category_name"] = "materials"
        if updates:
            transactions[0] = transaction.model_copy(update=updates)

    if transactions != extraction.transactions:
        extraction = extraction.model_copy(update={"transactions": transactions})
    return extraction


class FinancialExtractionService:
    def __init__(self, provider: StructuredLLMProvider | None) -> None:
        self._provider = provider

    async def extract(
        self, *, message: str, state: ConversationState
    ) -> ModelExtraction:
        if self._provider is None:
            raise LLMProviderNotConfigured(
                "No voice LLM provider is configured. Intent detection and "
                "financial extraction are unavailable until a provider is injected."
            )

        raw_response = await self._provider.generate_structured(
            system_prompt=build_system_prompt(),
            user_prompt=build_user_prompt(message, state),
        )
        try:
            extraction = ModelExtraction.model_validate(json.loads(raw_response))
        except (JSONDecodeError, ValidationError) as error:
            raise StructuredExtractionError(
                "The LLM response was not valid FinAll extraction data."
            ) from error
        extraction = _remove_unsupported_amounts(
            extraction,
            message=message,
            state=state,
        )
        extraction = _normalize_product_sale_category(extraction, message)
        extraction = _repair_explicit_create_details(
            extraction,
            message=message,
            state=state,
        )
        extraction = _ensure_create_amount_question(
            extraction,
            message=message,
            state=state,
        )
        if contains_persistence_claim(extraction.assistant_message):
            raise StructuredExtractionError(
                "The LLM response claimed persistence although no database is connected."
            )
        return extraction
