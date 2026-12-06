import unittest
from decimal import Decimal

from pydantic import ValidationError

from backend.scoring.financing_simulation import calculate_financing_simulation
from backend.scoring.schemas import FinancingSimulationInput


class FinancingSimulationTests(unittest.TestCase):
    def scenario(self, **overrides):
        values = {
            "purpose": "raw_materials",
            "amount_tnd": Decimal("1000.00"),
            "duration_months": 12,
            "annual_interest_rate_pct": Decimal("12.00"),
            "fees_tnd": Decimal("10.00"),
        }
        values.update(overrides)
        return calculate_financing_simulation(**values)

    def test_simple_interest_fees_total_and_monthly_estimate(self):
        result = self.scenario()

        self.assertEqual(result["principal_tnd"], Decimal("1000.00"))
        self.assertEqual(result["interest_tnd"], Decimal("120.00"))
        self.assertEqual(result["fees_tnd"], Decimal("10.00"))
        self.assertEqual(result["total_repayment_tnd"], Decimal("1130.00"))
        self.assertEqual(
            result["estimated_monthly_payment_tnd"], Decimal("94.17")
        )
        self.assertEqual(result["interest_method"], "simple_flat")

    def test_zero_interest_and_zero_fees(self):
        result = self.scenario(
            amount_tnd=Decimal("600.00"),
            duration_months=6,
            annual_interest_rate_pct=Decimal("0"),
            fees_tnd=Decimal("0"),
        )

        self.assertEqual(result["interest_tnd"], Decimal("0.00"))
        self.assertEqual(result["total_repayment_tnd"], Decimal("600.00"))
        self.assertEqual(
            result["estimated_monthly_payment_tnd"], Decimal("100.00")
        )

    def test_capacity_is_not_calculated_when_hypotheses_are_missing(self):
        result = self.scenario()

        self.assertIsNone(result["capacity_analysis"])
        self.assertEqual(
            result["capacity_missing"],
            [
                "monthly_cash_available_tnd",
                "personal_expenses_monthly_tnd",
                "existing_debt_payments_monthly_tnd",
            ],
        )

    def test_capacity_uses_only_complete_explicit_hypotheses(self):
        result = self.scenario(
            monthly_cash_available_tnd=Decimal("2000.00"),
            personal_expenses_monthly_tnd=Decimal("500.00"),
            existing_debt_payments_monthly_tnd=Decimal("100.00"),
        )

        self.assertEqual(result["capacity_missing"], [])
        self.assertEqual(
            result["capacity_analysis"]["remaining_before_simulation_tnd"],
            Decimal("1400.00"),
        )
        self.assertEqual(
            result["capacity_analysis"]["remaining_after_simulation_tnd"],
            Decimal("1305.83"),
        )
        self.assertEqual(
            result["capacity_analysis"]["basis"],
            "user_entered_hypotheses",
        )

    def test_partial_capacity_hypotheses_do_not_produce_capacity_result(self):
        result = self.scenario(monthly_cash_available_tnd=Decimal("2000.00"))

        self.assertIsNone(result["capacity_analysis"])
        self.assertEqual(
            result["capacity_missing"],
            [
                "personal_expenses_monthly_tnd",
                "existing_debt_payments_monthly_tnd",
            ],
        )

    def test_invalid_scenario_values_are_rejected(self):
        invalid_scenarios = [
            {"amount_tnd": Decimal("0")},
            {"duration_months": 5},
            {"annual_interest_rate_pct": Decimal("100.01")},
            {"fees_tnd": Decimal("-0.01")},
            {"amount_tnd": Decimal("99999999.99"), "fees_tnd": Decimal("1.00")},
        ]
        for overrides in invalid_scenarios:
            with self.subTest(overrides=overrides):
                with self.assertRaises(ValueError):
                    self.scenario(**overrides)

    def test_api_schema_rejects_unsupported_duration_and_unknown_fields(self):
        with self.assertRaises(ValidationError):
            FinancingSimulationInput(
                purpose="raw_materials",
                amount_tnd=Decimal("1000.00"),
                duration_months=18,
                annual_interest_rate_pct=Decimal("0"),
                fees_tnd=Decimal("0"),
            )
        with self.assertRaises(ValidationError):
            FinancingSimulationInput(
                purpose="raw_materials",
                amount_tnd=Decimal("1000.00"),
                duration_months=12,
                annual_interest_rate_pct=Decimal("0"),
                fees_tnd=Decimal("0"),
                is_approved=True,
            )


if __name__ == "__main__":
    unittest.main()
