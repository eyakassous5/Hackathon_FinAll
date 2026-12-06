import unittest
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.scoring.router import router


class FinancingSimulationRouteTests(unittest.TestCase):
    def setUp(self):
        app = FastAPI()
        app.include_router(router)
        self.client = TestClient(app)

    def test_simulation_route_returns_estimate_without_persisting_a_loan(self):
        response = self.client.post(
            "/scoring/simulate-financing",
            json={
                "purpose": "machine",
                "amount_tnd": "1000.00",
                "duration_months": 12,
                "annual_interest_rate_pct": "12.00",
                "fees_tnd": "10.00",
            },
        )

        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertEqual(result["principal_tnd"], "1000.00")
        self.assertEqual(result["interest_tnd"], "120.00")
        self.assertEqual(result["fees_tnd"], "10.00")
        self.assertEqual(result["total_repayment_tnd"], "1130.00")
        self.assertEqual(result["estimated_monthly_payment_tnd"], "94.17")
        self.assertIsNone(result["capacity_analysis"])

    def test_simulation_route_rejects_unsupported_duration(self):
        response = self.client.post(
            "/scoring/simulate-financing",
            json={
                "purpose": "machine",
                "amount_tnd": "1000.00",
                "duration_months": 18,
                "annual_interest_rate_pct": "12.00",
                "fees_tnd": "0.00",
            },
        )

        self.assertEqual(response.status_code, 422)

    def test_readiness_route_returns_monthly_history_shape(self):
        financial_data = {
            "transactions": [],
            "monthly_finances": [],
            "evidence_records": [],
            "data_source": "csv-demo",
        }
        with patch(
            "backend.scoring.router.load_user_finances",
            return_value=financial_data,
        ):
            response = self.client.get("/scoring/1")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["monthly_history"], [])
        self.assertIsNone(response.json()["score"])


if __name__ == "__main__":
    unittest.main()
