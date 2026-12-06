import unittest
from datetime import date
from decimal import Decimal
from unittest.mock import patch

from backend.scoring.data import load_user_finances


class ScoringDataTests(unittest.TestCase):
    def test_database_loader_uses_financial_views_and_evidence_metadata(self):
        transactions = [
            {
                "transaction_id": 41,
                "transaction_date": date(2026, 12, 1),
                "confirmee": True,
                "justificatif": True,
            }
        ]
        monthly = [
            {
                "mois": "2026-12",
                "revenus_confirmes": Decimal("500.00"),
                "depenses_confirmees": Decimal("100.00"),
            }
        ]
        evidence = [
            {"transaction_id": 41, "verification_method": "ManualReview"}
        ]
        with (
            patch("backend.scoring.data.db.is_configured", return_value=True),
            patch(
                "backend.scoring.data.db.query",
                side_effect=[transactions, monthly, evidence],
            ) as query,
        ):
            result = load_user_finances("1", date(2026, 12, 6))

        self.assertEqual(result["data_source"], "supabase")
        self.assertEqual(result["monthly_finances"][0]["income_tnd"], Decimal("500.00"))
        self.assertEqual(
            result["evidence_records"][0]["verification_method"],
            "ManualReview",
        )
        self.assertIn("v_transactions_detail", query.call_args_list[0].args[0])
        self.assertIn("v_kpi_mensuel", query.call_args_list[1].args[0])
        self.assertIn("FROM evidence", query.call_args_list[2].args[0])
        self.assertEqual(query.call_args_list[0].args[1][0], 1)


if __name__ == "__main__":
    unittest.main()
