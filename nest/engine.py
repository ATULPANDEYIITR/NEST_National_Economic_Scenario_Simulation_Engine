"""Deterministic macroeconomic projection and seeded uncertainty analysis.

NEST is an educational policy-simulation model, not an official forecast. The
model is deliberately transparent: equations and assumptions are documented
in the README and returned with each API response.
"""

from __future__ import annotations

import math
import random
from dataclasses import asdict
from typing import Any, Sequence

from .validation import LIMITS, validate_inputs

INFLATION_ANCHOR_PCT = 4.0
NEUTRAL_POLICY_RATE_PCT = 5.0
EFFECTIVE_INTEREST_SPREAD_PP = 1.25


def _percentile(values: Sequence[float], percentile: float) -> float:
    """Calculate a linearly interpolated percentile without third-party packages."""
    if not values:
        return 0.0
    ordered = sorted(values)
    position = (len(ordered) - 1) * percentile
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return ordered[lower]
    weight = position - lower
    return ordered[lower] * (1.0 - weight) + ordered[upper] * weight


def _project(
    inputs: dict[str, int | float],
    growth_errors: Sequence[float] | None = None,
    inflation_errors: Sequence[float] | None = None,
) -> list[dict[str, float | int]]:
    horizon = int(inputs["horizon_years"])
    gdp = float(inputs["initial_gdp_usd_bn"])
    debt = float(inputs["initial_debt_to_gdp_pct"])
    inflation = float(inputs["initial_inflation_pct"])
    unemployment = float(inputs["initial_unemployment_pct"])
    baseline_growth = float(inputs["baseline_real_growth_pct"])
    policy_rate_base = float(inputs["policy_rate_pct"])
    fiscal_balance_base = float(inputs["fiscal_balance_pct_gdp"])
    growth_shock = float(inputs["growth_shock_pp"])
    inflation_shock = float(inputs["inflation_shock_pp"])
    stimulus = float(inputs["fiscal_stimulus_pct_gdp"])
    policy_change = float(inputs["policy_rate_change_pp"])
    rows: list[dict[str, float | int]] = []

    for index in range(horizon):
        year = index + 1
        shock_decay = 0.78 ** index
        policy_decay = 0.82 ** index
        policy_rate = min(30.0, max(0.0, policy_rate_base + policy_change * policy_decay))

        real_growth = (
            baseline_growth
            + growth_shock * shock_decay
            + 0.22 * stimulus * shock_decay
            - 0.18 * policy_change * policy_decay
            - 0.12 * (policy_rate - NEUTRAL_POLICY_RATE_PCT)
        )
        if growth_errors is not None:
            real_growth += growth_errors[index]
        real_growth = min(25.0, max(-20.0, real_growth))

        inflation = (
            inflation
            + inflation_shock * shock_decay
            + 0.10 * (policy_rate - NEUTRAL_POLICY_RATE_PCT)
            + 0.04 * (real_growth - baseline_growth)
            - 0.18 * (inflation - INFLATION_ANCHOR_PCT)
        )
        if inflation_errors is not None:
            inflation += inflation_errors[index]
        inflation = min(100.0, max(-20.0, inflation))

        nominal_growth = ((1.0 + real_growth / 100.0) * (1.0 + inflation / 100.0) - 1.0) * 100.0
        gdp *= 1.0 + nominal_growth / 100.0
        effective_interest = max(0.0, policy_rate - EFFECTIVE_INTEREST_SPREAD_PP)
        fiscal_balance = (
            fiscal_balance_base
            + 0.15 * (real_growth - baseline_growth)
            - stimulus * shock_decay
        )
        debt = max(
            0.0,
            debt * (1.0 + effective_interest / 100.0) / (1.0 + nominal_growth / 100.0)
            - fiscal_balance,
        )
        unemployment = min(
            50.0,
            max(0.0, unemployment - 0.30 * (real_growth - baseline_growth)),
        )

        rows.append(
            {
                "year": year,
                "real_growth_pct": round(real_growth, 3),
                "inflation_pct": round(inflation, 3),
                "nominal_growth_pct": round(nominal_growth, 3),
                "nominal_gdp_usd_bn": round(gdp, 3),
                "debt_to_gdp_pct": round(debt, 3),
                "fiscal_balance_pct_gdp": round(fiscal_balance, 3),
                "policy_rate_pct": round(policy_rate, 3),
                "unemployment_pct": round(unemployment, 3),
            }
        )

    return rows


def _monte_carlo(inputs: dict[str, int | float]) -> dict[str, Any]:
    """Generate seeded paths and summarize forecast uncertainty by year."""
    rng = random.Random(int(inputs["random_seed"]))
    runs = int(inputs["simulation_runs"])
    horizon = int(inputs["horizon_years"])
    gdp_paths: list[list[float]] = []
    debt_paths: list[list[float]] = []
    contraction_count = 0
    debt_increase_count = 0

    for _ in range(runs):
        growth_errors = [rng.gauss(0.0, 1.0) for _ in range(horizon)]
        inflation_errors = [rng.gauss(0.0, 0.55) for _ in range(horizon)]
        path = _project(inputs, growth_errors, inflation_errors)
        gdp_paths.append([float(row["nominal_gdp_usd_bn"]) for row in path])
        debt_paths.append([float(row["debt_to_gdp_pct"]) for row in path])
        if any(float(row["real_growth_pct"]) < 0.0 for row in path):
            contraction_count += 1
        if float(path[-1]["debt_to_gdp_pct"]) > float(inputs["initial_debt_to_gdp_pct"]):
            debt_increase_count += 1

    bands: list[dict[str, float | int]] = []
    for index in range(horizon):
        gdp_values = [path[index] for path in gdp_paths]
        debt_values = [path[index] for path in debt_paths]
        bands.append(
            {
                "year": index + 1,
                "gdp_p05_usd_bn": round(_percentile(gdp_values, 0.05), 3),
                "gdp_p50_usd_bn": round(_percentile(gdp_values, 0.50), 3),
                "gdp_p95_usd_bn": round(_percentile(gdp_values, 0.95), 3),
                "debt_p05_pct": round(_percentile(debt_values, 0.05), 3),
                "debt_p50_pct": round(_percentile(debt_values, 0.50), 3),
                "debt_p95_pct": round(_percentile(debt_values, 0.95), 3),
            }
        )

    return {
        "runs": runs,
        "seed": int(inputs["random_seed"]),
        "bands": bands,
        "probability_any_year_contraction_pct": round(100.0 * contraction_count / runs, 2),
        "probability_debt_ratio_above_start_pct": round(100.0 * debt_increase_count / runs, 2),
    }


def _summary(
    projection: list[dict[str, float | int]], initial_gdp_usd_bn: float
) -> dict[str, float]:
    final = projection[-1]
    return {
        "final_nominal_gdp_usd_bn": float(final["nominal_gdp_usd_bn"]),
        "cumulative_nominal_gdp_change_pct": round(
            (float(final["nominal_gdp_usd_bn"]) / initial_gdp_usd_bn - 1.0) * 100.0,
            3,
        ),
        "average_real_growth_pct": round(
            sum(float(row["real_growth_pct"]) for row in projection) / len(projection), 3
        ),
        "average_inflation_pct": round(
            sum(float(row["inflation_pct"]) for row in projection) / len(projection), 3
        ),
        "final_debt_to_gdp_pct": float(final["debt_to_gdp_pct"]),
        "final_unemployment_pct": float(final["unemployment_pct"]),
        "final_fiscal_balance_pct_gdp": float(final["fiscal_balance_pct_gdp"]),
    }


def _benchmark_inputs(inputs: dict[str, int | float], name: str) -> dict[str, int | float]:
    adjusted = dict(inputs)
    adjusted["simulation_runs"] = 100
    if name == "downside":
        adjusted["growth_shock_pp"] = max(-20.0, float(inputs["growth_shock_pp"]) - 2.0)
        adjusted["inflation_shock_pp"] = min(20.0, float(inputs["inflation_shock_pp"]) + 1.5)
        adjusted["policy_rate_change_pp"] = min(15.0, float(inputs["policy_rate_change_pp"]) + 1.0)
    elif name == "upside":
        adjusted["growth_shock_pp"] = min(20.0, float(inputs["growth_shock_pp"]) + 1.0)
        adjusted["inflation_shock_pp"] = max(-20.0, float(inputs["inflation_shock_pp"]) - 0.5)
        adjusted["policy_rate_change_pp"] = max(-15.0, float(inputs["policy_rate_change_pp"]) - 0.5)
    return adjusted



SENSITIVITY_DRIVERS = (
    ("baseline_real_growth_pct", "Baseline real growth"),
    ("inflation_shock_pp", "Inflation shock"),
    ("fiscal_balance_pct_gdp", "Fiscal balance"),
    ("policy_rate_change_pp", "Policy-rate change"),
    ("fiscal_stimulus_pct_gdp", "Fiscal stimulus"),
)


def _sensitivity_analysis(
    inputs: dict[str, int | float], baseline_summary: dict[str, float]
) -> dict[str, Any]:
    """Measure local one-point input changes against the deterministic baseline."""
    results: list[dict[str, Any]] = []
    initial_gdp = float(inputs["initial_gdp_usd_bn"])
    for parameter, label in SENSITIVITY_DRIVERS:
        lower_bound, upper_bound = LIMITS[parameter]
        current = float(inputs[parameter])
        variants: dict[str, dict[str, float]] = {}
        for direction, requested_delta in (("lower", -1.0), ("higher", 1.0)):
            candidate = min(upper_bound, max(lower_bound, current + requested_delta))
            adjusted = dict(inputs)
            adjusted[parameter] = candidate
            summary = _summary(_project(adjusted), initial_gdp)
            variants[direction] = {
                "input_value": round(candidate, 3),
                "input_delta": round(candidate - current, 3),
                "final_gdp_change_pct": round(
                    (summary["final_nominal_gdp_usd_bn"]
                     / baseline_summary["final_nominal_gdp_usd_bn"] - 1.0) * 100.0,
                    3,
                ),
                "final_debt_change_pp": round(
                    summary["final_debt_to_gdp_pct"] - baseline_summary["final_debt_to_gdp_pct"], 3
                ),
                "average_real_growth_change_pp": round(
                    summary["average_real_growth_pct"] - baseline_summary["average_real_growth_pct"], 3
                ),
                "average_inflation_change_pp": round(
                    summary["average_inflation_pct"] - baseline_summary["average_inflation_pct"], 3
                ),
            }
        results.append({"parameter": parameter, "label": label, "unit": "percentage points",
                        "lower": variants["lower"], "higher": variants["higher"]})
    return {
        "method": "One-at-a-time deterministic perturbation around the submitted assumptions.",
        "step_size_pp": 1.0, "baseline": baseline_summary, "drivers": results,
    }


def _debt_sustainability(final_projection: dict[str, float | int]) -> dict[str, Any]:
    """Estimate the fiscal balance consistent with a stable next-period debt ratio."""
    debt = float(final_projection["debt_to_gdp_pct"])
    nominal_growth = float(final_projection["nominal_growth_pct"])
    effective_interest = max(
        0.0, float(final_projection["policy_rate_pct"]) - EFFECTIVE_INTEREST_SPREAD_PP
    )
    growth_factor = 1.0 + nominal_growth / 100.0
    interest_factor = 1.0 + effective_interest / 100.0
    stabilizing_balance = debt * (interest_factor / growth_factor - 1.0)
    projected_balance = float(final_projection["fiscal_balance_pct_gdp"])
    adjustment_needed = stabilizing_balance - projected_balance
    if adjustment_needed > 0.1:
        assessment = "adjustment_required"
        interpretation = (
            "The fiscal balance would need to improve by "
            f"{adjustment_needed:.2f} percentage points of GDP to stabilize the "
            "debt ratio in the next period under the final-year model assumptions."
        )
    elif adjustment_needed < -0.1:
        assessment = "buffer_available"
        interpretation = (
            "The projected fiscal balance is stronger than the model-implied "
            f"stabilizing balance by {-adjustment_needed:.2f} percentage points "
            "of GDP under the final-year assumptions."
        )
    else:
        assessment = "approximately_stable"
        interpretation = (
            "The projected fiscal balance is close to the model-implied balance "
            "that stabilizes the debt ratio in the next period."
        )
    return {
        "year": int(final_projection["year"]),
        "effective_interest_rate_pct": round(effective_interest, 3),
        "nominal_growth_pct": round(nominal_growth, 3),
        "projected_fiscal_balance_pct_gdp": round(projected_balance, 3),
        "stabilizing_fiscal_balance_pct_gdp": round(stabilizing_balance, 3),
        "adjustment_needed_pct_gdp": round(adjustment_needed, 3),
        "assessment": assessment, "interpretation": interpretation,
        "method": (
            "Debt-stabilizing fiscal balance = debt ratio × "
            "((1 + effective interest rate) / (1 + nominal GDP growth) − 1). "
            "This is a one-period diagnostic, not a calibrated debt forecast."
        ),
    }


def simulate(payload: Any) -> dict[str, Any]:
    """Run the deterministic projection, uncertainty analysis and benchmarks."""
    inputs = validate_inputs(payload)
    projection = _project(inputs)
    baseline_summary = _summary(projection, float(inputs["initial_gdp_usd_bn"]))
    sensitivity = _sensitivity_analysis(inputs, baseline_summary)
    debt_sustainability = _debt_sustainability(projection[-1])
    benchmarks: dict[str, dict[str, float]] = {}
    for name in ("baseline", "downside", "upside"):
        benchmark_projection = _project(_benchmark_inputs(inputs, name))
        benchmarks[name] = _summary(benchmark_projection, float(inputs["initial_gdp_usd_bn"]))

    return {
        "model_version": "1.1",
        "inputs": inputs,
        "summary": baseline_summary,
        "sensitivity_analysis": sensitivity,
        "debt_sustainability": debt_sustainability,
        "projection": projection,
        "monte_carlo": _monte_carlo(inputs),
        "benchmarks": benchmarks,
        "model_assumptions": {
            "description": "Stylized annual macroeconomic model for scenario exploration, not an official forecast.",
            "shock_decay": 0.78,
            "policy_change_decay": 0.82,
            "inflation_anchor_pct": INFLATION_ANCHOR_PCT,
            "neutral_policy_rate_pct": NEUTRAL_POLICY_RATE_PCT,
            "effective_interest_spread_pp": EFFECTIVE_INTEREST_SPREAD_PP,
            "monte_carlo_growth_sigma_pp": 1.0,
            "monte_carlo_inflation_sigma_pp": 0.55,
        },
    }
