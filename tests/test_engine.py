"""Unit tests for model validation, projections and reproducibility."""

import unittest

from nest.engine import simulate
from nest.validation import DEFAULT_INPUTS, InputValidationError, validate_inputs


class ValidationTests(unittest.TestCase):
    def test_defaults_are_complete(self):
        self.assertEqual(validate_inputs({}), DEFAULT_INPUTS)

    def test_rejects_unknown_fields(self):
        with self.assertRaisesRegex(InputValidationError, "Unknown input"):
            validate_inputs({"surprise": 1})

    def test_rejects_boolean_for_numeric_field(self):
        with self.assertRaisesRegex(InputValidationError, "must be a number"):
            validate_inputs({"policy_rate_pct": True})

    def test_rejects_non_finite_values(self):
        with self.assertRaisesRegex(InputValidationError, "finite"):
            validate_inputs({"initial_gdp_usd_bn": float("nan")})

    def test_rejects_out_of_range_horizon(self):
        with self.assertRaisesRegex(InputValidationError, "between 1 and 20"):
            validate_inputs({"horizon_years": 21})


class EngineTests(unittest.TestCase):
    def test_projection_has_requested_horizon_and_finite_values(self):
        result = simulate({"horizon_years": 8, "simulation_runs": 100})
        self.assertEqual(len(result["projection"]), 8)
        for row in result["projection"]:
            for value in row.values():
                if isinstance(value, float):
                    self.assertTrue(value == value)

    def test_monte_carlo_is_reproducible(self):
        payload = {"horizon_years": 3, "simulation_runs": 120, "random_seed": 7}
        first = simulate(payload)["monte_carlo"]
        second = simulate(payload)["monte_carlo"]
        self.assertEqual(first, second)

    def test_adverse_shock_reduces_growth_and_raises_inflation(self):
        base = simulate({"horizon_years": 1, "simulation_runs": 100})["projection"][0]
        adverse = simulate(
            {"horizon_years": 1, "simulation_runs": 100, "growth_shock_pp": -3, "inflation_shock_pp": 2}
        )["projection"][0]
        self.assertLess(adverse["real_growth_pct"], base["real_growth_pct"])
        self.assertGreater(adverse["inflation_pct"], base["inflation_pct"])

    def test_cumulative_gdp_change_uses_initial_gdp(self):
        result = simulate({"horizon_years": 1, "simulation_runs": 100})
        expected = (result["projection"][0]["nominal_gdp_usd_bn"] / 3500.0 - 1.0) * 100.0
        self.assertAlmostEqual(result["summary"]["cumulative_nominal_gdp_change_pct"], expected, places=3)

    def test_larger_deficit_increases_debt_ratio(self):
        baseline = simulate({"horizon_years": 1, "simulation_runs": 100})["projection"][0]
        deficit = simulate(
            {"horizon_years": 1, "simulation_runs": 100, "fiscal_balance_pct_gdp": -10.0}
        )["projection"][0]
        self.assertGreater(deficit["debt_to_gdp_pct"], baseline["debt_to_gdp_pct"])


if __name__ == "__main__":
    unittest.main()
