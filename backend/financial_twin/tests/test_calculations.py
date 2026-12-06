import unittest
from decimal import Decimal

from backend.financial_twin.calculations import simulate_financial_scenario


class FinancialTwinCalculationTests(unittest.TestCase):
    def base(self) -> dict:
        return {
            "quantity": 10,
            "sale_price_tnd": Decimal("20.00"),
            "materials_cost_tnd": Decimal("100.00"),
            "other_costs_tnd": Decimal("50.00"),
            "customer_advance_tnd": Decimal("80.00"),
            "own_contribution_tnd": Decimal("20.00"),
        }

    def test_material_increase_changes_cost_gain_and_funding(self) -> None:
        result = simulate_financial_scenario(
            **self.base(),
            material_increase_pct=Decimal("25"),
        )

        self.assertEqual(result["before"]["total_cost_tnd"], Decimal("150.00"))
        self.assertEqual(result["after"]["materials_cost_tnd"], Decimal("125.00"))
        self.assertEqual(result["after"]["total_cost_tnd"], Decimal("175.00"))
        self.assertEqual(result["after"]["estimated_gain_tnd"], Decimal("25.00"))
        self.assertEqual(result["after"]["financing_need_tnd"], Decimal("75.00"))

    def test_sale_price_change_uses_quantity_times_adjusted_unit_price(self) -> None:
        result = simulate_financial_scenario(
            **self.base(),
            sale_price_change_pct=Decimal("10"),
        )

        self.assertEqual(result["after"]["unit_sale_price_tnd"], Decimal("22.00"))
        self.assertEqual(result["after"]["revenue_tnd"], Decimal("220.00"))
        self.assertEqual(result["changes"]["estimated_gain_tnd"], Decimal("20.00"))

    def test_financing_need_never_falls_below_zero(self) -> None:
        result = simulate_financial_scenario(
            **{**self.base(), "customer_advance_tnd": Decimal("200.00")},
        )

        self.assertEqual(result["after"]["financing_need_tnd"], Decimal("0.00"))

    def test_microfinance_is_explicit_simple_interest_plus_fees(self) -> None:
        result = simulate_financial_scenario(
            **self.base(),
            microfinance={
                "principal_tnd": Decimal("1000.00"),
                "annual_interest_rate_pct": Decimal("12.00"),
                "duration_months": 12,
                "fees_tnd": Decimal("10.00"),
            },
        )

        self.assertEqual(result["repayment"]["principal_tnd"], Decimal("1000.00"))
        self.assertEqual(result["repayment"]["interest_tnd"], Decimal("120.00"))
        self.assertEqual(result["repayment"]["fees_tnd"], Decimal("10.00"))
        self.assertEqual(result["repayment"]["total_repayment_tnd"], Decimal("1130.00"))
        self.assertEqual(
            result["repayment"]["average_monthly_payment_tnd"],
            Decimal("94.17"),
        )

    def test_results_above_supported_money_precision_are_rejected(self) -> None:
        with self.assertRaises(ValueError):
            simulate_financial_scenario(
                **{
                    **self.base(),
                    "quantity": 100000,
                    "sale_price_tnd": Decimal("99999.99"),
                },
            )


if __name__ == "__main__":
    unittest.main()
