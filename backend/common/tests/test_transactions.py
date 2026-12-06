import unittest
from datetime import date
from unittest.mock import patch

from backend.common.schemas import TransactionCreate
from backend.common.transactions import create_transaction


class CreateTransactionTests(unittest.TestCase):
    def test_create_returns_the_inserted_transaction_with_category(self) -> None:
        expected = {
            "transaction_id": 25,
            "user_id": 1,
            "transaction_date": date.today(),
            "transaction_type": "Expense",
            "category": "Matières premières",
            "amount_tnd": 123.45,
            "input_source": "OCR",
            "confirmation_status": "Pending",
            "evidence_status": "NoDocument",
            "payment_status": "Paid",
            "order_id": None,
        }
        transaction = TransactionCreate(
            user_id=1,
            transaction_type="Expense",
            category="Matières premières",
            amount_tnd=123.45,
            input_source="OCR",
            transaction_date=date.today(),
            payment_status="Paid",
        )

        with (
            patch("backend.common.transactions.category_id", return_value=3),
            patch("backend.common.transactions.db.execute", return_value=[expected]) as execute,
            patch("backend.common.transactions.get_transaction") as get_transaction,
        ):
            result = create_transaction(transaction)

        self.assertEqual(result, expected)
        self.assertIn("WITH inserted AS", execute.call_args.args[0])
        get_transaction.assert_not_called()


if __name__ == "__main__":
    unittest.main()
