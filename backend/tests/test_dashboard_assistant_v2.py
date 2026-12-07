import os
import unittest
from decimal import Decimal
from unittest.mock import patch

from backend.assistant import llm, router as assistant
from backend.dashboard import kpis
from backend.main import app
from fastapi.testclient import TestClient


class DashboardKpiV2Tests(unittest.TestCase):
    def test_partial_and_unknown_payment_metrics_keep_three_decimals(self):
        rows = [
            {
                "TransactionID": 1, "Month": "2026-10", "TransactionDate": "2026-10-05",
                "TransactionType": "Income", "AmountTND": Decimal("523.440"),
                "ConfirmationStatus": "Confirmed", "PaymentStatus": "Partial",
                "EvidenceStatus": "DocumentSupported", "InputSource": "OCR",
                "CategoryID": 1, "OrderID": "",
            },
            {
                "TransactionID": 2, "Month": "2026-10", "TransactionDate": "2026-10-06",
                "TransactionType": "Expense", "AmountTND": Decimal("10.125"),
                "ConfirmationStatus": "Confirmed", "PaymentStatus": "Unknown",
                "EvidenceStatus": "NotSupported", "InputSource": "Manual",
                "CategoryID": 2, "OrderID": "",
            },
        ]
        metrics = {
            "recorded_sales_tnd": Decimal("523.440"),
            "recorded_expenses_tnd": Decimal("10.125"),
            "cash_received_known_tnd": Decimal("300.000"),
            "cash_paid_known_tnd": Decimal("0"),
            "receivables_known_tnd": Decimal("223.440"),
            "payables_known_tnd": Decimal("0"),
            "receivables_unknown_count": 0,
            "payables_unknown_count": 1,
            "confirmed_count": 2,
            "pending_count": 0,
            "confirmed_with_evidence": 1,
        }

        result = kpis.summary(rows, metrics)

        self.assertEqual(result["revenus_confirmes"], Decimal("523.440"))
        self.assertEqual(result["difference_ventes_depenses"], Decimal("513.315"))
        self.assertEqual(result["revenus_encaisses"], Decimal("300.000"))
        self.assertEqual(result["creances"], Decimal("223.440"))
        self.assertEqual(result["dettes"], Decimal("0.000"))
        self.assertEqual(result["paiements_historiques_inconnus"], 1)


class AssistantDeterministicV2Tests(unittest.TestCase):
    def setUp(self):
        self.rows = [
            {
                "TransactionID": 1, "Month": "2026-10", "TransactionDate": "2026-10-05",
                "TransactionType": "Income", "AmountTND": Decimal("450.000"),
                "ConfirmationStatus": "Confirmed", "PaymentStatus": "Partial",
                "EvidenceStatus": "DocumentSupported", "InputSource": "OCR",
                "CategoryID": 1, "OrderID": "", "KnownPaidTND": Decimal("150.000"),
                "RemainingTND": Decimal("300.000"), "PaymentHistoryVerifiedAt": "2026-10-05",
            },
            {
                "TransactionID": 2, "Month": "2026-10", "TransactionDate": "2026-10-06",
                "TransactionType": "Expense", "AmountTND": Decimal("25.250"),
                "ConfirmationStatus": "Confirmed", "PaymentStatus": "Unknown",
                "EvidenceStatus": "NotSupported", "InputSource": "Manual",
                "CategoryID": 2, "OrderID": "", "KnownPaidTND": None,
                "RemainingTND": None, "PaymentHistoryVerifiedAt": None,
            },
            {
                "TransactionID": 3, "Month": "2026-11", "TransactionDate": "2026-11-02",
                "TransactionType": "Income", "AmountTND": Decimal("600.000"),
                "ConfirmationStatus": "Confirmed", "PaymentStatus": "Paid",
                "EvidenceStatus": "DocumentSupported", "InputSource": "Manual",
                "CategoryID": 1, "OrderID": "", "KnownPaidTND": Decimal("600.000"),
                "RemainingTND": Decimal("0.000"), "PaymentHistoryVerifiedAt": "2026-11-02",
            },
        ]
        october = {
            "recorded_sales_tnd": Decimal("450.000"),
            "recorded_expenses_tnd": Decimal("25.250"),
            "cash_received_known_tnd": Decimal("150.000"),
            "cash_paid_known_tnd": Decimal("0"),
            "receivables_known_tnd": Decimal("300.000"),
            "payables_known_tnd": Decimal("0"),
            "receivables_unknown_count": 0,
            "payables_unknown_count": 1,
            "confirmed_count": 2,
            "pending_count": 0,
            "confirmed_with_evidence": 1,
            "recorded_payments": 1,
        }
        november = {
            **october,
            "recorded_sales_tnd": Decimal("600.000"),
            "recorded_expenses_tnd": Decimal("0"),
            "cash_received_known_tnd": Decimal("600.000"),
            "cash_paid_known_tnd": Decimal("0"),
            "receivables_known_tnd": Decimal("0"),
            "payables_known_tnd": Decimal("0"),
            "receivables_unknown_count": 0,
            "payables_unknown_count": 0,
            "confirmed_count": 1,
            "confirmed_with_evidence": 1,
            "recorded_payments": 1,
        }
        self.metrics = {
            "months": {"2026-10": october, "2026-11": november},
            "all": {
                "recorded_sales_tnd": Decimal("1050.000"),
                "recorded_expenses_tnd": Decimal("25.250"),
                "cash_received_known_tnd": Decimal("750.000"),
                "cash_paid_known_tnd": Decimal("0"),
                "receivables_known_tnd": Decimal("300.000"),
                "payables_known_tnd": Decimal("0"),
                "receivables_unknown_count": 0,
                "payables_unknown_count": 1,
                "confirmed_count": 3,
                "pending_count": 0,
                "confirmed_with_evidence": 2,
                "recorded_payments": 2,
            },
        }
        self.categories = {
            1: {"CategoryName": "Ventes produits", "FinancialType": "Income"},
            2: {"CategoryName": "Matières premières", "FinancialType": "Expense"},
        }

    def ask_directly(self, question, lang="fr"):
        with (
            patch("backend.assistant.router.data.client", return_value={"ClientName": "Baya"}),
            patch("backend.assistant.router.data.transactions", return_value=self.rows),
            patch("backend.assistant.router.data.financial_metrics", return_value=self.metrics),
            patch("backend.assistant.router.data.categories", return_value=self.categories),
            patch("backend.assistant.router.ask_llm") as llm_call,
        ):
            result = assistant.ask(assistant.AskRequest(user_id="1", question=question, lang=lang))
        llm_call.assert_not_called()
        self.assertEqual(result.source, "calcul")
        return result.reponse

    def test_october_question_uses_confirmed_sales_in_requested_month(self):
        answer = self.ask_directly("Combien ai-je gagné en octobre ?")
        self.assertIn("octobre 2026", answer)
        self.assertIn("450 DT", answer)

    def test_largest_category_uses_confirmed_expenses(self):
        answer = self.ask_directly("Quelle est ma plus grande catégorie de dépenses ?")
        self.assertIn("Matières premières", answer)
        self.assertIn("25.25 DT", answer)

    def test_amount_owed_reports_known_balance_and_unknown_history(self):
        answer = self.ask_directly("Combien mes clients me doivent-ils ?")
        self.assertIn("300 DT", answer)
        self.assertNotIn("total dû", answer)

        self.metrics["all"]["receivables_unknown_count"] = 1
        answer = self.ask_directly("Combien mes clients me doivent-ils ?")
        self.assertIn("1 opération", answer)
        self.assertIn("ne peut pas être établi", answer)

    def test_best_month_and_activity_summary_use_calculated_data(self):
        best_month = self.ask_directly("Quel est mon meilleur mois ?")
        self.assertIn("novembre 2026", best_month)
        self.assertIn("600 DT", best_month)
        summary = self.ask_directly("Résume mon activité.")
        self.assertIn("1 050 DT", summary)
        self.assertIn("ne représente pas ta trésorerie", summary)

    def test_dashboard_route_exposes_verified_balances_and_cash_kpis(self):
        with (
            patch("backend.dashboard.data.client", return_value={
                "ClientName": "Baya", "BusinessName": "Atelier Baya", "Sector": "Artisanat",
                "Governorate": "Tunis", "Currency": "TND",
            }),
            patch("backend.dashboard.data.transactions", return_value=self.rows),
            patch("backend.dashboard.data.financial_metrics", return_value=self.metrics),
            patch("backend.dashboard.data.categories", return_value=self.categories),
            patch("backend.dashboard.data.orders", return_value=[]),
            patch("backend.dashboard.data.source", return_value="local_v2"),
        ):
            response = TestClient(app).get("/dashboard/1")

        self.assertEqual(response.status_code, 200, response.text)
        payload = response.json()
        self.assertEqual(payload["database_mode"], "local_v2")
        self.assertEqual(payload["kpis"]["difference_ventes_depenses"], 1024.75)
        self.assertEqual(payload["kpis"]["revenus_encaisses"], 750)
        self.assertEqual(payload["transactions"][0]["montant_regle"], 600)
        self.assertIsNone(payload["transactions"][1]["montant_regle"])


class LocalOllamaTests(unittest.TestCase):
    def test_only_local_ollama_is_used_and_legacy_external_url_is_ignored(self):
        response = unittest.mock.Mock()
        response.json.return_value = {"message": {"content": "Réponse locale"}}
        with patch.dict(os.environ, {
            "OLLAMA_BASE_URL": "http://localhost:11434",
            "OLLAMA_MODEL": "qwen2.5:3b-instruct",
            "LLM_BASE_URL": "https://example.invalid",
        }, clear=True):
            with patch("backend.assistant.llm.httpx.post", return_value=response) as post:
                self.assertEqual(llm.ask_llm([{"role": "user", "content": "test"}]), "Réponse locale")

        self.assertEqual(post.call_args.args[0], "http://localhost:11434/api/chat")
        self.assertEqual(post.call_args.kwargs["json"]["model"], "qwen2.5:3b-instruct")

    def test_external_ollama_url_is_rejected_without_network_request(self):
        with patch.dict(os.environ, {"OLLAMA_BASE_URL": "https://example.invalid"}, clear=True):
            with patch("backend.assistant.llm.httpx.post") as post:
                with self.assertRaises(llm.LLMNotConfigured):
                    llm.ask_llm([{"role": "user", "content": "test"}])
        post.assert_not_called()


if __name__ == "__main__":
    unittest.main()
