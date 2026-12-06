import unittest
from decimal import Decimal
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.main import app


class FinancialTwinRouteTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def test_calculate_endpoint_returns_decimal_based_scenario(self) -> None:
        response = self.client.post(
            "/financial-twin/calculate",
            json={
                "quantity": 10,
                "sale_price_tnd": "20.00",
                "materials_cost_tnd": "100.00",
                "other_costs_tnd": "50.00",
                "customer_advance_tnd": "80.00",
                "own_contribution_tnd": "20.00",
                "material_increase_pct": "25.00",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            Decimal(response.json()["after"]["revenue_tnd"]),
            Decimal("200.00"),
        )
        self.assertEqual(
            Decimal(response.json()["after"]["financing_need_tnd"]),
            Decimal("75.00"),
        )

    def test_order_rows_with_multiple_cost_records_are_not_combined(self) -> None:
        view_rows = [
            {
                "order_id": 8,
                "client": "Cliente",
                "order_date": None,
                "expected_delivery_date": None,
                "montant": Decimal("300.00"),
                "avance_client": Decimal("40.00"),
                "cout": Decimal("100.00"),
                "cout_estime": True,
                "apport": Decimal("20.00"),
                "statut": "InProgress",
            },
            {
                "order_id": 8,
                "client": "Cliente",
                "order_date": None,
                "expected_delivery_date": None,
                "montant": Decimal("300.00"),
                "avance_client": Decimal("40.00"),
                "cout": Decimal("50.00"),
                "cout_estime": True,
                "apport": Decimal("10.00"),
                "statut": "InProgress",
            },
        ]
        with (
            patch("backend.financial_twin.router.db.is_configured", return_value=True),
            patch(
                "backend.financial_twin.router.db.query",
                side_effect=[
                    view_rows,
                    [{"order_id": 8, "linked_transactions": 2}],
                ],
            ) as query,
        ):
            response = self.client.get("/financial-twin/1/orders")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 1)
        self.assertTrue(response.json()[0]["cost_data_ambiguous"])
        self.assertIsNone(response.json()[0]["known_cost_tnd"])
        self.assertEqual(response.json()[0]["linked_transactions"], 2)
        self.assertEqual(query.call_count, 2)

    def test_csv_orders_keep_linked_transactions_out_of_cost_calculation(self) -> None:
        order = {
            "OrderID": "8",
            "OrderAmountTND": 300.00,
            "CustomerAdvanceTND": 40.00,
            "EstimatedCostTND": 150.25,
            "ActualCostTND": None,
            "OwnContributionTND": 20.00,
            "CustomerName": "Cliente",
            "OrderDate": "2026-01-01",
            "ExpectedDeliveryDate": "",
            "OrderStatus": "InProgress",
        }
        transactions = [
            {"OrderID": "8"},
            {"OrderID": ""},
        ]
        with (
            patch("backend.financial_twin.router.db.is_configured", return_value=False),
            patch("backend.financial_twin.router.data.orders", return_value=[order]),
            patch("backend.financial_twin.router.data.transactions", return_value=transactions),
        ):
            response = self.client.get("/financial-twin/1/orders")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()[0]["known_cost_tnd"], "150.25")
        self.assertEqual(response.json()[0]["linked_transactions"], 1)


if __name__ == "__main__":
    unittest.main()
