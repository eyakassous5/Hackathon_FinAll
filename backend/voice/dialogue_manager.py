from backend.voice.schemas import (
    ConversationMessage,
    ConversationState,
    ConversationStatus,
    DialogueResult,
    Intent,
    MissingField,
    MissingInformation,
    ModelExtraction,
    TransactionDraft,
    TransactionType,
    TransactionUpdate,
)


class DialogueManager:
    """Apply validated model decisions to one conversation's ephemeral state."""

    def apply(
        self,
        *,
        state: ConversationState,
        user_message: str,
        extraction: ModelExtraction,
    ) -> DialogueResult:
        updated = state.model_copy(deep=True)
        updated.history.append(
            ConversationMessage(role="user", content=user_message)
        )
        updated.history = updated.history[-100:]
        updated.language = extraction.language
        updated.current_intent = extraction.intent

        newly_confirmed: list[TransactionDraft] = []
        ready_to_persist = False

        if extraction.intent in (Intent.CREATE_EXPENSE, Intent.CREATE_INCOME):
            self._add_new_transactions(updated, extraction)
        elif extraction.intent == Intent.ADD_TRANSACTION_DETAIL:
            self._apply_updates(updated, extraction.updates)
            self._add_follow_up_transactions(updated, extraction)
        elif extraction.intent == Intent.MODIFY_TRANSACTION:
            self._apply_updates(updated, extraction.updates)
        elif extraction.intent in (Intent.CANCEL_TRANSACTION, Intent.REJECT_TRANSACTION):
            updated.pending_transactions.clear()
            updated.status = ConversationStatus.CANCELLED
        elif extraction.intent == Intent.CONFIRM_TRANSACTION:
            missing = self._find_missing_information(updated)
            if (
                updated.status == ConversationStatus.WAITING_CONFIRMATION
                and updated.pending_transactions
                and not missing
            ):
                newly_confirmed = [
                    transaction.model_copy(deep=True)
                    for transaction in updated.pending_transactions
                ]
                updated.confirmed_transactions.extend(newly_confirmed)
                updated.pending_transactions.clear()
                updated.status = ConversationStatus.CONFIRMED
                ready_to_persist = True
        else:
            self._refresh_status(updated)

        missing_information = self._find_missing_information(updated)
        if updated.pending_transactions and updated.status not in (
            ConversationStatus.CANCELLED,
            ConversationStatus.CONFIRMED,
        ):
            updated.status = (
                ConversationStatus.COLLECTING_INFORMATION
                if missing_information
                else ConversationStatus.WAITING_CONFIRMATION
            )

        updated.history.append(
            ConversationMessage(role="assistant", content=extraction.assistant_message)
        )
        updated.history = updated.history[-100:]

        return DialogueResult(
            state=updated,
            missing_information=missing_information,
            newly_confirmed_transactions=newly_confirmed,
            ready_to_persist=ready_to_persist,
        )

    @staticmethod
    def _add_new_transactions(
        state: ConversationState, extraction: ModelExtraction
    ) -> None:
        transaction_type = (
            TransactionType.EXPENSE
            if extraction.intent == Intent.CREATE_EXPENSE
            else TransactionType.INCOME
        )
        transactions = extraction.transactions or [
            TransactionDraft(transaction_type=transaction_type)
        ]
        for transaction in transactions:
            state.pending_transactions.append(
                transaction.model_copy(
                    update={"transaction_type": transaction_type}
                    if transaction.transaction_type is None
                    else {},
                    deep=True,
                )
            )

    @staticmethod
    def _add_follow_up_transactions(
        state: ConversationState, extraction: ModelExtraction
    ) -> None:
        if not extraction.transactions:
            return

        inherited_type = None
        if len(state.pending_transactions) == 1:
            inherited_type = state.pending_transactions[0].transaction_type

        for transaction in extraction.transactions:
            if transaction.transaction_type is None and inherited_type is not None:
                transaction = transaction.model_copy(
                    update={"transaction_type": inherited_type}
                )
            state.pending_transactions.append(transaction.model_copy(deep=True))

    @staticmethod
    def _apply_updates(
        state: ConversationState, updates: list[TransactionUpdate]
    ) -> None:
        for update in updates:
            index = update.target_transaction_index
            if index >= len(state.pending_transactions):
                raise ValueError(
                    f"Pending transaction index {index} does not exist"
                )
            current = state.pending_transactions[index]
            changes = {
                name: value
                for name, value in update.changes.model_dump().items()
                if value is not None
            }
            state.pending_transactions[index] = current.model_copy(
                update=changes, deep=True
            )

    @classmethod
    def _find_missing_information(
        cls, state: ConversationState
    ) -> list[MissingInformation]:
        missing: list[MissingInformation] = []
        for index, transaction in enumerate(state.pending_transactions):
            fields: list[MissingField] = []
            if transaction.transaction_type is None:
                fields.append(MissingField.TRANSACTION_TYPE)
            if transaction.amount_tnd is None:
                fields.append(MissingField.AMOUNT_TND)
            if transaction.category_name is None:
                fields.append(MissingField.CATEGORY_NAME)
            if fields:
                missing.append(MissingInformation(transaction_index=index, fields=fields))
        return missing

    @classmethod
    def _refresh_status(cls, state: ConversationState) -> None:
        if not state.pending_transactions:
            if state.status not in (
                ConversationStatus.CONFIRMED,
                ConversationStatus.CANCELLED,
            ):
                state.status = ConversationStatus.IDLE
            return
        state.status = (
            ConversationStatus.COLLECTING_INFORMATION
            if cls._find_missing_information(state)
            else ConversationStatus.WAITING_CONFIRMATION
        )
