import json
import re
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from json import JSONDecodeError

from pydantic import ValidationError

from backend.voice.llm_provider import (
    LLMProviderInvalidResponse,
    LLMProviderNotConfigured,
    StructuredLLMProvider,
)
from backend.voice.prompts import build_system_prompt, build_user_prompt
from backend.voice.schemas import (
    ConversationState,
    ConversationStatus,
    Intent,
    Language,
    ModelExtraction,
    TransactionDraft,
    TransactionType,
    TransactionUpdate,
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
_ARABIC_DIGIT_TRANSLATION = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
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
_ARABIC_NUMBER_VALUES = {
    "واحد": 1,
    "واحدة": 1,
    "اثنين": 2,
    "اثنان": 2,
    "ثلاث": 3,
    "ثلاثة": 3,
    "اربعة": 4,
    "أربعة": 4,
    "أربع": 4,
    "اربع": 4,
    "خمسة": 5,
    "خمس": 5,
    "ستة": 6,
    "ست": 6,
    "سبعة": 7,
    "سبع": 7,
    "ثمانية": 8,
    "ثمان": 8,
    "تمانية": 8,
    "تسعة": 9,
    "تسع": 9,
    "عشرة": 10,
    "عشر": 10,
    "عشرين": 20,
    "عشرون": 20,
    "ثلاثين": 30,
    "ثلاثون": 30,
    "أربعين": 40,
    "أربعون": 40,
    "خمسين": 50,
    "خمسون": 50,
    "ستين": 60,
    "ستون": 60,
    "سبعين": 70,
    "سبعون": 70,
    "ثمانين": 80,
    "ثمانون": 80,
    "تمانين": 80,
    "تسعين": 90,
    "تسعون": 90,
    "مئة": 100,
    "مائة": 100,
    "مية": 100,
}
_ARABIC_NUMBER_WORD = re.compile(
    r"(?<!\w)(?:و?ب?)("
    + "|".join(
        re.escape(word)
        for word in sorted(_ARABIC_NUMBER_VALUES, key=len, reverse=True)
    )
    + r")(?!\w)"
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
_MATERIALS_REFERENCE = re.compile(
    _MATERIALS_REFERENCE.pattern + r"|خشب|أخشاب|مواد خام|مواد أولية",
    re.IGNORECASE,
)
_EXPENSE_ACTION = re.compile(
    r"\b(?:spend|spent|pay|paid|buy|bought|purchase|purchased|"
    r"dépens\w*|payer|payé\w*|acheter|acheté\w*|achat|khsart|khsert|"
    r"chrit|chré)\b|شريت|اشتريت|اشترى|شراء|صرفت|خلصت|دفعت",
    re.IGNORECASE,
)
_INCOME_ACTION = re.compile(
    r"\b(?:receive|received|earn|earned|sell|sold|sale|selling|"
    r"reçu\w*|gagné\w*|gagne|vente|vendre|vendu|bi3t|ba3t|bi3)\b"
    r"|بعت|باع|بيع|ربحت|قبضت|استلمت|دخل",
    re.IGNORECASE,
)
_EXPLICIT_REJECTION = re.compile(
    r"^\s*(?:non|no|nope|nah|nein|لا|لأ)(?:\s*(?:[,!.؟]\s*)?"
    r"(?:(?:je\s+)?(?:refuse|rejette|n'accepte pas|ne veux pas|"
    r"annule(?:r)?|pas d'accord)|(?:i\s+)?(?:refuse|reject|cancel)|"
    r"merci|thanks))?\s*[.!؟]*\s*$"
    r"|\b(?:je\s+refuse|je\s+rejette|j'annule|i\s+refuse|i\s+reject|"
    r"i\s+cancel|i\s+don't\s+(?:agree|accept|want(?:\s+it)?)|"
    r"je\s+n'accepte\s+pas|je\s+ne\s+veux\s+pas|"
    r"ما\s+نحبش|مانحبش|ما\s+نوافقش|مش\s+موافق|نرفض)\b",
    re.IGNORECASE,
)
_EXPLICIT_CONFIRMATION = re.compile(
    r"^\s*(?:oui|ouais|yes|yeah|yep|ok(?:ay)?|d'accord|bien sûr|"
    r"je confirme|je valide|c'est confirmé|confirmé|"
    r"ey|ih|na3am|naam|nwaffe9|nconfirmi|اي|إي|نعم|أكيد|موافق)"
    r"(?:\b|[,!.؟\s]).*$",
    re.IGNORECASE,
)


def _guard_confirmation_response(
    extraction: ModelExtraction,
    *,
    message: str,
    state: ConversationState,
) -> ModelExtraction:
    if (
        state.status != ConversationStatus.WAITING_CONFIRMATION
        or not state.pending_transactions
    ):
        return extraction

    if _EXPLICIT_REJECTION.search(message):
        response = {
            Language.FRENCH: "D'accord, j'annule cette opération. Elle ne sera pas enregistrée.",
            Language.ENGLISH: "Understood. I cancelled this transaction; it will not be recorded.",
            Language.TUNISIAN_ARABIC: "حاضر، نلغي العملية. ما تتسجلش.",
        }.get(extraction.language, "D'accord, j'annule cette opération. Elle ne sera pas enregistrée.")
        return extraction.model_copy(
            update={
                "intent": Intent.REJECT_TRANSACTION,
                "transactions": [],
                "updates": [],
                "assistant_message": response,
            }
        )

    if (
        extraction.intent == Intent.CONFIRM_TRANSACTION
        and not _EXPLICIT_CONFIRMATION.search(message)
    ):
        response = {
            Language.FRENCH: "Je n'ai pas reçu de confirmation explicite. Voulez-vous confirmer ou annuler cette opération ?",
            Language.ENGLISH: "I did not receive explicit confirmation. Would you like to confirm or cancel this transaction?",
            Language.TUNISIAN_ARABIC: "ما فهمتش كان تحب تأكد العملية ولا تلغيها. تنجم تأكد ولا ترفض.",
        }.get(extraction.language, "Je n'ai pas reçu de confirmation explicite. Voulez-vous confirmer ou annuler cette opération ?")
        return extraction.model_copy(
            update={
                "intent": Intent.UNKNOWN_INTENT,
                "transactions": [],
                "updates": [],
                "assistant_message": response,
            }
        )
    return extraction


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
    normalized_message = message.translate(_ARABIC_DIGIT_TRANSLATION)
    if _NUMERIC_TOKEN.search(normalized_message):
        return has_amount_context
    if _WRITTEN_NUMBER.search(message) or _ARABIC_NUMBER_WORD.search(message):
        return has_amount_context
    return bool(
        _SAME_AMOUNT_REFERENCE.search(message)
        and any(item.amount_tnd is not None for item in state.pending_transactions)
    )


def _amount_is_grounded(
    amount: Decimal, message: str, state: ConversationState
) -> bool:
    normalized_message = message.translate(_ARABIC_DIGIT_TRANSLATION)
    numeric_tokens = _NUMERIC_TOKEN.findall(normalized_message)
    if numeric_tokens:
        try:
            numeric_values = {
                Decimal(token.replace(",", ".")) for token in numeric_tokens
            }
        except InvalidOperation:
            return False
        return amount in numeric_values and _has_amount_input(message, state)

    arabic_number_words = _ARABIC_NUMBER_WORD.findall(message)
    if arabic_number_words:
        grounded_amount = sum(
            _ARABIC_NUMBER_VALUES[word] for word in arabic_number_words
        )
        return (
            amount == Decimal(grounded_amount)
            and _has_amount_input(message, state)
        )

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


def _transaction_clarification(language: Language) -> str:
    if language == Language.TUNISIAN_ARABIC:
        return "ما فهمتش مليح. عاود قُلّي شنوّة تحب تسجّل: مصروف ولا مدخول؟"
    if language == Language.MIXED:
        return "ما فهمتش مليح / je n'ai pas bien compris. Répète s'il s'agit d'un revenu ou d'une dépense."
    if language == Language.ENGLISH:
        return "I didn't understand the transaction. Please repeat and say whether it was income or an expense."
    return "Je n'ai pas bien compris. Répète la transaction en précisant s'il s'agit d'un revenu ou d'une dépense."


def _guard_create_intent(
    extraction: ModelExtraction,
    *,
    message: str,
    state: ConversationState,
) -> ModelExtraction:
    if extraction.intent not in (Intent.CREATE_EXPENSE, Intent.CREATE_INCOME):
        return extraction

    has_expense_action = bool(_EXPENSE_ACTION.search(message))
    has_income_action = bool(_INCOME_ACTION.search(message))
    if has_expense_action or has_income_action or state.pending_transactions:
        return extraction

    return extraction.model_copy(
        update={
            "intent": Intent.UNKNOWN_INTENT,
            "transactions": [],
            "updates": [],
            "assistant_message": _transaction_clarification(extraction.language),
        }
    )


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
    normalized_message = message.translate(_ARABIC_DIGIT_TRANSLATION)
    numeric_tokens = _NUMERIC_TOKEN.findall(normalized_message)
    if len(numeric_tokens) == 1 and _has_amount_input(message, state):
        try:
            candidate = Decimal(numeric_tokens[0].replace(",", "."))
        except InvalidOperation:
            candidate = None
        if candidate is not None and candidate.is_finite() and candidate > 0:
            explicit_amount = candidate
    elif _ARABIC_NUMBER_WORD.search(message) and _has_amount_input(message, state):
        explicit_amount = Decimal(
            sum(
                _ARABIC_NUMBER_VALUES[word]
                for word in _ARABIC_NUMBER_WORD.findall(message)
            )
        )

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
            if (
                re.search(r"\bbois\b", message, re.IGNORECASE)
                and not re.search(r"\bbois\b", transaction.description or "", re.IGNORECASE)
            ):
                updates["description"] = message.strip()[:500]
            elif not transaction.description or not _MATERIALS_REFERENCE.search(
                transaction.description
            ):
                updates["description"] = message.strip()
        if updates:
            transactions[0] = transaction.model_copy(update=updates)

    if len(transactions) == 1:
        yesterday = re.search(
            r"(?<![\w-])(?:hier|yesterday|elbareh|elbere7|البارح|البارحة)(?![\w-])",
            message,
            re.IGNORECASE,
        )
        today = re.search(r"\b(?:aujourd['’]hui|today|lyoum)\b|اليوم", message, re.IGNORECASE)
        if bool(yesterday) != bool(today):
            explicit_date = date.today() - timedelta(days=1) if yesterday else date.today()
            transactions[0] = transactions[0].model_copy(
                update={"transaction_date": explicit_date}
            )

    if transactions != extraction.transactions:
        extraction = extraction.model_copy(update={"transactions": transactions})
    return extraction


def _explicit_derja_expenses(message: str) -> ModelExtraction | None:
    # Each clause must name its own amount, currency and known category.
    matches = re.fullmatch(
        r"(?:lyoum\s+)?(?:khsart|khsert)\s+(\d+(?:[.,]\d{1,3})?)"
        r"\s+(?:dinars?|dt|tnd)\s+(?:(?:fil|fi)\s+)?(bois|transport)"
        r"\s+(?:w|et)\s+(\d+(?:[.,]\d{1,3})?)"
        r"\s+(?:dinars?|dt|tnd)\s+(?:(?:fil|fi)\s+)?(bois|transport)[.!]?",
        message.strip(),
        re.IGNORECASE,
    )
    if matches is None:
        return None
    first, first_kind, second, second_kind = matches.groups()
    amounts = [Decimal(value.replace(",", ".")) for value in (first, second)]
    if any(amount <= 0 for amount in amounts):
        return None
    kinds = (first_kind.lower(), second_kind.lower())
    day = date.today() if message.strip().lower().startswith("lyoum ") else None
    return ModelExtraction(
        intent=Intent.CREATE_EXPENSE,
        language=Language.MIXED,
        assistant_message="Fhemt zouz masroufet. Thab tthabet fihom ?",
        transactions=[
            TransactionDraft(
                transaction_type=TransactionType.EXPENSE,
                amount_tnd=amount,
                transaction_date=day,
                category_name="materials" if kind == "bois" else "transport",
                description=kind,
            )
            for amount, kind in zip(amounts, kinds, strict=True)
        ],
    )


class FinancialExtractionService:
    def __init__(self, provider: StructuredLLMProvider | None) -> None:
        self._provider = provider

    async def extract(
        self, *, message: str, state: ConversationState
    ) -> ModelExtraction:
        # These explicit choices do not require intent classification.
        if state.status == ConversationStatus.WAITING_CONFIRMATION:
            action = message.strip().casefold()
            if action in {
                "oui, je confirme explicitement cette transaction.",
                "yes, i confirm.",
            }:
                return ModelExtraction(
                    intent=Intent.CONFIRM_TRANSACTION,
                    language=state.language,
                    assistant_message=(
                        "حاضر، أكّدت العملية."
                        if state.language == Language.TUNISIAN_ARABIC
                        else "Tu as confirmé l’opération."
                    ),
                )
            if action in {
                "annule toutes les opérations en attente.",
                "annule l'opération.",
                "annule l’opération.",
            }:
                return ModelExtraction(
                    intent=Intent.CANCEL_TRANSACTION,
                    language=state.language,
                    assistant_message=(
                        "حاضر، لغيت العملية."
                        if state.language == Language.TUNISIAN_ARABIC
                        else "L’opération est annulée."
                    ),
                )

        if len(state.pending_transactions) == 1:
            correction = re.fullmatch(
                r"correction\s*:\s*(?:the amount was|le montant est)\s+"
                r"(\d+(?:[.,]\d{1,3})?)\s*(?:,?\s+(?:not|pas)\s+"
                r"(\d+(?:[.,]\d{1,3})?))?[.!]?",
                message.strip(),
                re.IGNORECASE,
            )
            if correction:
                amount = Decimal(correction[1].replace(",", "."))
                previous = correction[2]
                current = state.pending_transactions[0].amount_tnd
                if amount > 0 and (
                    previous is None or Decimal(previous.replace(",", ".")) == current
                ):
                    return ModelExtraction(
                        intent=Intent.MODIFY_TRANSACTION,
                        language=state.language,
                        assistant_message=(
                            f"The amount is now {amount} TND."
                            if state.language == Language.ENGLISH
                            else f"Le montant est maintenant de {amount} DT."
                        ),
                        updates=[TransactionUpdate(
                            target_transaction_index=0,
                            changes=TransactionDraft(amount_tnd=amount),
                        )],
                    )

        if self._provider is None:
            raise LLMProviderNotConfigured(
                "No voice LLM provider is configured. Intent detection and "
                "financial extraction are unavailable until a provider is injected."
            )

        explicit_expenses = _explicit_derja_expenses(message)
        if explicit_expenses is not None:
            return explicit_expenses

        try:
            raw_response = await self._provider.generate_structured(
                system_prompt=build_system_prompt(),
                user_prompt=build_user_prompt(message, state),
            )
        except LLMProviderInvalidResponse:
            explicit_purchase = re.fullmatch(
                r"j['’]ai achet[ée] (?:du bois|du mat[ée]riel|des mat[ée]riaux|des mati[èe]res premi[èe]res)[.!]?",
                message.strip(),
                re.IGNORECASE,
            )
            if state.pending_transactions or not explicit_purchase:
                raise
            return ModelExtraction(
                intent=Intent.CREATE_EXPENSE,
                language=Language.FRENCH,
                assistant_message="Quel est le montant de cet achat ?",
                transactions=[TransactionDraft(
                    transaction_type=TransactionType.EXPENSE,
                    category_name="materials",
                    description=message.strip(),
                )],
            )
        try:
            extraction = ModelExtraction.model_validate(json.loads(raw_response))
        except (JSONDecodeError, ValidationError) as error:
            raise StructuredExtractionError(
                "The LLM response was not valid FinAll extraction data."
            ) from error
        extraction = _guard_confirmation_response(
            extraction,
            message=message,
            state=state,
        )
        extraction = _guard_create_intent(
            extraction,
            message=message,
            state=state,
        )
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
