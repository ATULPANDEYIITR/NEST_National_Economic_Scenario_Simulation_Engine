"""NEST command-line entry point."""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from pathlib import Path
from typing import Any

from nest.engine import simulate
from nest.server import serve
from nest.validation import InputValidationError


def _read_payload(path: str | None) -> dict[str, Any]:
    if path is None:
        return {}
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
    except OSError as exc:
        raise InputValidationError(f"Unable to read input file: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise InputValidationError(f"Input file is not valid JSON: {exc.msg}") from exc
    if not isinstance(payload, dict):
        raise InputValidationError("Input file must contain a JSON object.")
    return payload


def _print_table(result: dict[str, Any]) -> None:
    summary = result["summary"]
    print("NEST | National Economic Scenario Simulation Engine")
    print("Model version:", result["model_version"])
    print("\nSummary")
    print(f"  Final nominal GDP:       ${summary['final_nominal_gdp_usd_bn']:,.2f} bn")
    print(f"  Average real growth:     {summary['average_real_growth_pct']:.2f}%")
    print(f"  Average inflation:       {summary['average_inflation_pct']:.2f}%")
    print(f"  Final debt / GDP:        {summary['final_debt_to_gdp_pct']:.2f}%")
    print(f"  Final unemployment:      {summary['final_unemployment_pct']:.2f}%")
    print("\nAnnual projection")
    print("Year | Real growth | Inflation | Nominal GDP (USD bn) | Debt / GDP")
    print("-----|-------------|-----------|---------------------|-----------")
    for row in result["projection"]:
        print(
            f"{row['year']:>4} | {row['real_growth_pct']:>10.2f}% | "
            f"{row['inflation_pct']:>8.2f}% | {row['nominal_gdp_usd_bn']:>19,.2f} | "
            f"{row['debt_to_gdp_pct']:>9.2f}%"
        )
    monte_carlo = result["monte_carlo"]
    print("\nUncertainty analysis")
    print(f"  Simulations:             {monte_carlo['runs']:,}")
    print(f"  Probability of contraction in any year: {monte_carlo['probability_any_year_contraction_pct']:.1f}%")
    print("\nInterpretation: scenario outputs are model estimates, not official forecasts.")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="NEST national economic scenario simulator")
    subparsers = parser.add_subparsers(dest="command")

    simulate_parser = subparsers.add_parser("simulate", help="run a scenario from JSON inputs or defaults")
    simulate_parser.add_argument("--input", help="path to a JSON file containing model inputs")
    simulate_parser.add_argument("--format", choices=("table", "json"), default="table")

    serve_parser = subparsers.add_parser("serve", help="start the local dashboard and HTTP API")
    serve_parser.add_argument("--host", default=os.environ.get("HOST", "127.0.0.1"))
    serve_parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8000")))
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    command = args.command or "simulate"
    try:
        if command == "serve":
            logging.basicConfig(level=os.environ.get("NEST_LOG_LEVEL", "INFO").upper())
            serve(args.host, args.port)
            return 0
        payload = _read_payload(getattr(args, "input", None))
        result = simulate(payload)
        if getattr(args, "format", "table") == "json":
            print(json.dumps(result, indent=2, allow_nan=False))
        else:
            _print_table(result)
        return 0
    except (InputValidationError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
