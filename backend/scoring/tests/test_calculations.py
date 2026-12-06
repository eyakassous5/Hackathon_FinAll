import unittest
from datetime import date
from decimal import Decimal

from backend.scoring.calculations import calculate_readiness
from backend.scoring.config import WEIGHTS


class ReadinessCalculationTests(unittest.TestCase):
    as_of = date(2026, 12, 6)

    def transaction(
        self,
        transaction_id,
        day,
        transaction_type,
        amount,
        confirmed=True,
        documented=False,
    ):
        return {
            "transaction_id": transaction_id,
            "transaction_date": day,
            "transaction_type": transaction_type,
            "amount_tnd": Decimal(amount),
            "confirmed": confirmed,
            "documented_flag": documented,
        }

    def monthly(self, transactions):
        totals = {}
        for row in transactions:
            month = row["transaction_date"][:7]
            totals.setdefault(
                month,
                {
                    "month": month,
                    "income_tnd": Decimal("0"),
                    "expense_tnd": Decimal("0"),
                },
            )
            if row["confirmed"]:
                key = "income_tnd" if row["transaction_type"] == "Income" else "expense_tnd"
                totals[month][key] += row["amount_tnd"]
        return list(totals.values())

    def calculate(self, transactions, evidence_records=()):
        return calculate_readiness(
            transactions=transactions,
            monthly_finances=self.monthly(transactions),
            evidence_records=list(evidence_records),
            as_of=self.as_of,
            data_source="csv-demo",
        )

    def component(self, result, key):
        return next(item for item in result["components"] if item["key"] == key)

    def test_all_component_formulas_and_weighted_score(self):
        transactions = [
            self.transaction("1", "2026-01-10", "Income", "1000.00", documented=True),
            self.transaction("2", "2026-02-10", "Income", "1000.00"),
            self.transaction("3", "2026-03-10", "Income", "1000.00", documented=True),
            self.transaction("4", "2026-04-10", "Income", "1000.00"),
            self.transaction("5", "2026-03-15", "Expense", "1000.00"),
            self.transaction("6", "2026-04-12", "Expense", "500.00", confirmed=False),
        ]
        evidence = [
            {"transaction_id": "1", "verification_method": "UserUploaded"},
            {"transaction_id": "3", "verification_method": "OCRValidated"},
            {"transaction_id": "5", "verification_method": "ManualReview"},
        ]

        result = self.calculate(transactions, evidence)

        self.assertEqual(sum(WEIGHTS.values()), 100)
        self.assertEqual(self.component(result, "history")["score"], Decimal("33.3"))
        self.assertEqual(self.component(result, "income_regularity")["score"], Decimal("100.0"))
        self.assertEqual(
            self.component(result, "income_expense_balance")["score"],
            Decimal("87.5"),
        )
        self.assertEqual(
            self.component(result, "transaction_confirmation")["score"],
            Decimal("83.3"),
        )
        self.assertEqual(
            self.component(result, "supporting_documents")["score"],
            Decimal("50.0"),
        )
        self.assertEqual(result["score"], Decimal("71.0"))
        self.assertEqual(result["coverage_percent"], Decimal("100"))

    def test_empty_history_marks_every_component_unevaluable(self):
        result = self.calculate([])

        self.assertIsNone(result["score"])
        self.assertEqual(result["coverage_percent"], Decimal("0"))
        self.assertTrue(all(not component["evaluable"] for component in result["components"]))

    def test_no_income_does_not_assign_zero_to_income_criteria(self):
        transactions = [
            self.transaction("1", "2026-01-10", "Expense", "20.00"),
            self.transaction("2", "2026-02-10", "Expense", "30.00"),
        ]

        result = self.calculate(transactions)

        self.assertFalse(self.component(result, "income_regularity")["evaluable"])
        self.assertFalse(self.component(result, "income_expense_balance")["evaluable"])
        self.assertEqual(result["data_used"]["confirmed_income_tnd"], Decimal("0"))
        self.assertEqual(result["data_used"]["confirmed_expenses_tnd"], Decimal("50.00"))

    def test_short_income_history_is_not_scored_as_irregular(self):
        transactions = [
            self.transaction("1", "2026-01-10", "Income", "100.00"),
            self.transaction("2", "2026-03-10", "Income", "100.00"),
        ]

        result = self.calculate(transactions)

        history = self.component(result, "history")
        regularity = self.component(result, "income_regularity")
        self.assertEqual(history["score"], Decimal("16.7"))
        self.assertFalse(regularity["evaluable"])
        self.assertEqual(regularity["reason"], "short_income_history")

    def test_document_status_flag_without_evidence_record_is_not_verified(self):
        transactions = [
            self.transaction("1", "2026-01-10", "Income", "100.00", documented=True),
        ]

        result = self.calculate(transactions)
        documents = self.component(result, "supporting_documents")

        self.assertFalse(documents["evaluable"])
        self.assertEqual(documents["reason"], "no_evidence_records")
        self.assertEqual(documents["data_used"]["transactions_flagged_documented"], 1)
        self.assertEqual(documents["data_used"]["flagged_without_evidence_record"], 1)
        self.assertEqual(result["data_used"]["physical_file_availability"], "unknown")

    def test_monthly_history_is_sorted_and_uses_confirmed_finances(self):
        transactions = [
            self.transaction("2", "2026-03-10", "Expense", "30.00"),
            self.transaction("1", "2026-01-10", "Income", "100.00"),
        ]

        result = self.calculate(transactions)

        self.assertEqual(
            result["monthly_history"],
            [
                {
                    "month": "2026-01",
                    "income_tnd": Decimal("100.00"),
                    "expense_tnd": Decimal("0"),
                },
                {
                    "month": "2026-03",
                    "income_tnd": Decimal("0"),
                    "expense_tnd": Decimal("30.00"),
                },
            ],
        )


if __name__ == "__main__":
    unittest.main()
