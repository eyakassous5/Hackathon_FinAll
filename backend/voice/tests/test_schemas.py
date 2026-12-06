import unittest
from decimal import Decimal

from pydantic import ValidationError

from backend.voice.schemas import ConversationTurnInput, TransactionDraft


class SchemaTests(unittest.TestCase):
    def test_transaction_amount_must_be_finite_and_positive(self) -> None:
        for amount in (Decimal("0"), Decimal("-1"), Decimal("NaN"), Decimal("Infinity")):
            with self.subTest(amount=amount):
                with self.assertRaises(ValidationError):
                    TransactionDraft(amount_tnd=amount)

    def test_turn_input_rejects_blank_messages_and_user_ids(self) -> None:
        with self.assertRaises(ValidationError):
            ConversationTurnInput(message="   ")

        with self.assertRaises(ValidationError):
            ConversationTurnInput(message="Bonjour", user_id="user-123")

    def test_category_aliases_are_normalized_without_rewriting_unknown_values(
        self,
    ) -> None:
        self.assertEqual(
            TransactionDraft(category_name="Raw Materials").category_name,
            "materials",
        )
        self.assertEqual(
            TransactionDraft(category_name="materials for wood").category_name,
            "materials",
        )
        self.assertEqual(
            TransactionDraft(category_name="Matériaux").category_name,
            "materials",
        )
        self.assertEqual(
            TransactionDraft(category_name="Vente").category_name,
            "sales",
        )
        self.assertEqual(
            TransactionDraft(category_name="Vende").category_name,
            "sales",
        )
        self.assertEqual(
            TransactionDraft(category_name="Transport").category_name,
            "Transport",
        )


if __name__ == "__main__":
    unittest.main()
