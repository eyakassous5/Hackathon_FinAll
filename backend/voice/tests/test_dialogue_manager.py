import unittest
from decimal import Decimal

from backend.voice.dialogue_manager import DialogueManager
from backend.voice.schemas import (
    ConversationState,
    ConversationStatus,
    Intent,
    Language,
    MissingField,
    ModelExtraction,
    TransactionDraft,
    TransactionType,
    TransactionUpdate,
)


def extraction(
    intent: Intent,
    *,
    transactions: list[TransactionDraft] | None = None,
    updates: list[TransactionUpdate] | None = None,
    language: Language = Language.FRENCH,
) -> ModelExtraction:
    return ModelExtraction(
        intent=intent,
        language=language,
        assistant_message="Réponse de test.",
        transactions=transactions or [],
        updates=updates or [],
    )


class DialogueManagerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.manager = DialogueManager()

    def test_incomplete_expense_requests_missing_category(self) -> None:
        result = self.manager.apply(
            state=ConversationState(),
            user_message="J'ai dépensé 80 TND.",
            extraction=extraction(
                Intent.CREATE_EXPENSE,
                transactions=[TransactionDraft(amount_tnd=Decimal("80"))],
            ),
        )

        self.assertEqual(
            result.state.status, ConversationStatus.COLLECTING_INFORMATION
        )
        self.assertEqual(
            result.missing_information[0].fields, [MissingField.CATEGORY_NAME]
        )
        self.assertEqual(
            result.state.pending_transactions[0].transaction_type,
            TransactionType.EXPENSE,
        )
        self.assertFalse(result.ready_to_persist)

    def test_correction_then_confirmation_is_only_ready_once(self) -> None:
        started = self.manager.apply(
            state=ConversationState(),
            user_message="J'ai dépensé 80 TND pour le bois.",
            extraction=extraction(
                Intent.CREATE_EXPENSE,
                transactions=[
                    TransactionDraft(
                        amount_tnd=Decimal("80"),
                        category_name="Matériaux",
                    )
                ],
            ),
        )
        corrected = self.manager.apply(
            state=started.state,
            user_message="Le montant est 85.",
            extraction=extraction(
                Intent.MODIFY_TRANSACTION,
                updates=[
                    TransactionUpdate(
                        target_transaction_index=0,
                        changes=TransactionDraft(amount_tnd=Decimal("85")),
                    )
                ],
            ),
        )

        self.assertEqual(
            corrected.state.pending_transactions[0].amount_tnd, Decimal("85")
        )
        self.assertEqual(
            corrected.state.status, ConversationStatus.WAITING_CONFIRMATION
        )

        confirmed = self.manager.apply(
            state=corrected.state,
            user_message="Oui, je confirme.",
            extraction=extraction(Intent.CONFIRM_TRANSACTION),
        )
        repeated_confirmation = self.manager.apply(
            state=confirmed.state,
            user_message="Oui.",
            extraction=extraction(Intent.CONFIRM_TRANSACTION),
        )

        self.assertTrue(confirmed.ready_to_persist)
        self.assertEqual(len(confirmed.newly_confirmed_transactions), 1)
        self.assertEqual(confirmed.state.status, ConversationStatus.CONFIRMED)
        self.assertFalse(repeated_confirmation.ready_to_persist)
        self.assertEqual(repeated_confirmation.newly_confirmed_transactions, [])

    def test_multiple_transactions_are_kept_separate(self) -> None:
        result = self.manager.apply(
            state=ConversationState(),
            user_message="80 TND pour le bois et 20 pour le transport.",
            extraction=extraction(
                Intent.CREATE_EXPENSE,
                language=Language.MIXED,
                transactions=[
                    TransactionDraft(
                        amount_tnd=Decimal("80"), category_name="Bois"
                    ),
                    TransactionDraft(
                        amount_tnd=Decimal("20"), category_name="Transport"
                    ),
                ],
            ),
        )

        self.assertEqual(len(result.state.pending_transactions), 2)
        self.assertEqual(
            [item.amount_tnd for item in result.state.pending_transactions],
            [Decimal("80"), Decimal("20")],
        )
        self.assertEqual(
            result.state.status, ConversationStatus.WAITING_CONFIRMATION
        )

    def test_follow_up_can_add_a_separate_transaction(self) -> None:
        first_turn = self.manager.apply(
            state=ConversationState(),
            user_message="J'ai dépensé 80 TND pour le bois.",
            extraction=extraction(
                Intent.CREATE_EXPENSE,
                transactions=[
                    TransactionDraft(
                        amount_tnd=Decimal("80"), category_name="Bois"
                    )
                ],
            ),
        )
        second_turn = self.manager.apply(
            state=first_turn.state,
            user_message="W zid 20 dinars transport.",
            extraction=extraction(
                Intent.ADD_TRANSACTION_DETAIL,
                language=Language.MIXED,
                transactions=[
                    TransactionDraft(
                        amount_tnd=Decimal("20"), category_name="Transport"
                    )
                ],
            ),
        )

        self.assertEqual(len(second_turn.state.pending_transactions), 2)
        self.assertEqual(
            [item.transaction_type for item in second_turn.state.pending_transactions],
            [TransactionType.EXPENSE, TransactionType.EXPENSE],
        )
        self.assertEqual(
            [item.amount_tnd for item in second_turn.state.pending_transactions],
            [Decimal("80"), Decimal("20")],
        )

    def test_cancellation_clears_only_pending_transactions(self) -> None:
        state = ConversationState(
            status=ConversationStatus.WAITING_CONFIRMATION,
            pending_transactions=[
                TransactionDraft(
                    transaction_type=TransactionType.EXPENSE,
                    amount_tnd=Decimal("25"),
                    category_name="Transport",
                )
            ],
        )
        result = self.manager.apply(
            state=state,
            user_message="Annule l'opération.",
            extraction=extraction(Intent.CANCEL_TRANSACTION),
        )

        self.assertEqual(result.state.status, ConversationStatus.CANCELLED)
        self.assertEqual(result.state.pending_transactions, [])
        self.assertFalse(result.ready_to_persist)


if __name__ == "__main__":
    unittest.main()
