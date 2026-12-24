"""Input validation for NEST's public simulation contract."""

from __future__ import annotations

import math
from typing import Any

DEFAULT_INPUTS: dict[str, int | float] = {
    "initial_gdp_usd_bn": 3500.0,
    "initial_debt_to_gdp_pct": 82.0,
    "initial_inflation_pct": 4.5,
    "initial_unemployment_pct": 5.0,
    "baseline_real_growth_pct": 6.5,
    "policy_rate_pct": 6.5,
    "fiscal_balance_pct_gdp": -5.2,
    "growth_shock_pp": 0.0,
    "inflation_shock_pp": 0.0,
    "fiscal_stimulus_pct_gdp": 0.0,
    "policy_rate_change_pp": 0.0,
    "horizon_years": 5,
    "simulation_runs": 500,
    "random_seed": 42,
}

# Inclusive limits make the accepted domain explicit and protect the model
# from pathological inputs that can produce misleading or unstable outputs.
LIMITS: dict[str, tuple[float, float]] = {
    "initial_gdp_usd_bn": (1.0, 1_000_000_000.0),
    "initial_debt_to_gdp_pct": (0.0, 500.0),
    "initial_inflation_pct": (-10.0, 100.0),
    "initial_unemployment_pct": (0.0, 50.0),
    "baseline_real_growth_pct": (-10.0, 25.0),
    "policy_rate_pct": (0.0, 30.0),
    "fiscal_balance_pct_gdp": (-50.0, 30.0),
    "growth_shock_pp": (-20.0, 20.0),
    "inflation_shock_pp": (-20.0, 20.0),
    "fiscal_stimulus_pct_gdp": (-10.0, 20.0),
    "policy_rate_change_pp": (-15.0, 15.0),
}

INTEGER_LIMITS: dict[str, tuple[int, int]] = {
    "horizon_years": (1, 20),
    "simulation_runs": (100, 5000),
    "random_seed": (0, 4_294_967_295),
}


class InputValidationError(ValueError):
    """Raised when a request violates the documented model input contract."""


def validate_inputs(payload: Any) -> dict[str, int | float]:
    """Return a complete validated input object, filling documented defaults."""
    if not isinstance(payload, dict):
        raise InputValidationError("Request body must be a JSON object.")

    unknown = sorted(set(payload) - set(DEFAULT_INPUTS))
    if unknown:
        raise InputValidationError(f"Unknown input field(s): {', '.join(unknown)}.")

    values = dict(DEFAULT_INPUTS)
    for key, value in payload.items():
        if key in INTEGER_LIMITS:
            lower, upper = INTEGER_LIMITS[key]
            if isinstance(value, bool) or not isinstance(value, int):
                raise InputValidationError(f"{key} must be an integer.")
            if not lower <= value <= upper:
                raise InputValidationError(f"{key} must be between {lower} and {upper}.")
            values[key] = value
            continue

        lower, upper = LIMITS[key]
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise InputValidationError(f"{key} must be a number.")
        number = float(value)
        if not math.isfinite(number):
            raise InputValidationError(f"{key} must be finite.")
        if not lower <= number <= upper:
            raise InputValidationError(f"{key} must be between {lower:g} and {upper:g}.")
        values[key] = number

    return values
