# NEST — National Economic Scenario Simulation Engine

NEST is a transparent, self-contained macroeconomic scenario laboratory. It projects nominal GDP, real growth, inflation, public debt, fiscal balance, policy rates and unemployment from editable assumptions. A responsive browser dashboard combines a deterministic annual path, upside/downside benchmarks and seeded Monte Carlo uncertainty ranges.

> **Model boundary:** NEST is a stylized analytical and educational model. It is not an official economic forecast, a calibrated central-bank model, a substitute for national statistical data, or investment advice. Results are conditional on the supplied assumptions and simplified equations.

## Highlights

- Responsive dashboard with editable macroeconomic assumptions, scenario presets, benchmark comparison and accessible forecast charts.
- Deterministic year-by-year projection with transparent shock decay and policy transmission assumptions.
- Seeded Monte Carlo analysis with 5th, 50th and 95th percentile bands and clearly labelled risk indicators.
- Python standard-library HTTP server and JSON API. No runtime third-party packages or external data calls are required.
- Strict input validation, bounded numerical domains, request-size limits and browser security headers.
- Optional C++17 command-line projection runner for a lightweight deterministic baseline.
- Automated Python unit/integration tests, C++ build smoke test and GitHub Actions CI.
- Container deployment using a non-root user and a read-only application filesystem.

## Quick start

**Requirements:** Python 3.11 or newer. C++ builds additionally require CMake 3.20+ and a C++17 compiler.

```bash
# Clone the repository and enter its directory
git clone https://github.com/ATULPANDEYIITR/NEST_National_Economic_Scenario_Simulation_Engine.git
cd NEST_National_Economic_Scenario_Simulation_Engine

# Start the dashboard and API
python main.py serve
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). The dashboard runs an initial scenario on load. Stop the server with `Ctrl+C`.

No `pip install` step is needed: the Python application uses only the standard library. The project metadata is in `pyproject.toml`.

## Use the command line

Run the default five-year scenario:

```bash
python main.py simulate
```

Return machine-readable JSON:

```bash
python main.py simulate --format json
```

Provide custom assumptions in a JSON file:

```bash
python main.py simulate --input examples/recession_scenario.json
```

A sample file is included under `examples/`. The CLI exits with status `2` when an input file or model assumption is invalid.

## Dashboard and API

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/` | Browser dashboard |
| `GET` | `/api/health` | Process health and application/model versions |
| `GET` | `/api/model-info` | Model limits and data-policy summary |
| `POST` | `/api/simulate` | Run a scenario and return projections, benchmarks and Monte Carlo bands |

Example request:

```bash
curl -X POST http://127.0.0.1:8000/api/simulate \
  -H "Content-Type: application/json" \
  -d '{"horizon_years":5,"simulation_runs":500,"growth_shock_pp":-1.5,"inflation_shock_pp":0.8}'
```

The request body is a JSON object. Unknown properties are rejected rather than silently ignored. API errors use a JSON object with an `error` field and an appropriate HTTP status.

### Input reference

All rates and ratios are percentages unless the name ends in `_pp`, which means percentage points. Monetary GDP is nominal USD billion. Fields omitted from a request use these defaults.

| Field | Default | Accepted range | Meaning |
|---|---:|---:|---|
| `initial_gdp_usd_bn` | 3500 | 1–1,000,000,000 | Starting nominal GDP, USD bn |
| `initial_debt_to_gdp_pct` | 82 | 0–500 | Starting public debt / GDP |
| `initial_inflation_pct` | 4.5 | -10–100 | Starting inflation |
| `initial_unemployment_pct` | 5 | 0–50 | Starting unemployment |
| `baseline_real_growth_pct` | 6.5 | -10–25 | Baseline real GDP growth |
| `policy_rate_pct` | 6.5 | 0–30 | Starting policy interest rate |
| `fiscal_balance_pct_gdp` | -5.2 | -50–30 | Fiscal balance / GDP; negative means deficit |
| `growth_shock_pp` | 0 | -20–20 | Initial growth shock, decaying over time |
| `inflation_shock_pp` | 0 | -20–20 | Initial inflation shock, decaying over time |
| `fiscal_stimulus_pct_gdp` | 0 | -10–20 | Fiscal impulse; positive is expansionary |
| `policy_rate_change_pp` | 0 | -15–15 | Change to the policy rate, with gradual decay |
| `horizon_years` | 5 | 1–20 | Projection horizon |
| `simulation_runs` | 500 | 100–5,000 | Monte Carlo paths |
| `random_seed` | 42 | 0–4,294,967,295 | Reproducibility seed |

### Model mechanics

The model is intentionally compact and interpretable:

1. The initial growth shock and fiscal impulse decay by `0.78^(year-1)`. The policy-rate change decays by `0.82^(year-1)`.
2. Real growth starts from baseline growth, then receives the decaying growth shock, a `0.22` fiscal-impulse multiplier, a policy-change effect and a `0.12` percentage-point response to the policy rate relative to a 5% neutral-rate assumption.
3. Inflation evolves from its previous value through the decaying inflation shock, a `0.10` response to the policy-rate gap, a `0.04` response to the growth gap and `0.18` mean reversion toward a 4% anchor.
4. Nominal GDP compounds by `(1 + real growth) × (1 + inflation) - 1`.
5. The debt ratio evolves using a simplified interest-growth differential and the fiscal balance. The effective interest rate is the policy rate less a 1.25 percentage-point spread, floored at zero.
6. Unemployment follows a simplified Okun-style relationship: a `0.30` percentage-point reduction for each percentage point of growth above baseline, bounded to the accepted domain.
7. Monte Carlo paths add independently drawn annual growth disturbances (standard deviation 1.0 percentage point) and inflation disturbances (standard deviation 0.55 percentage point). A fixed seed reproduces the same paths.

The downside benchmark applies a 2 percentage-point growth shock, a 1.5 percentage-point inflation shock and a 1 percentage-point policy-rate increase relative to the submitted assumptions. The upside benchmark applies a 1 percentage-point growth improvement, a 0.5 percentage-point inflation reduction and a 0.5 percentage-point policy-rate reduction. These are illustrative stress cases, not probabilities.

## Configuration

Copy `.env.example` to `.env` when you want a local configuration reference. The application does not automatically load `.env`; environment variables are read from the process environment.

| Variable | Default | Description |
|---|---|---|
| `HOST` | `127.0.0.1` | Interface to bind when using the CLI default |
| `PORT` | `8000` | HTTP port |
| `NEST_LOG_LEVEL` | `INFO` | Python logging level |
| `NEST_ACCESS_LOG` | `0` | Set to `1` to enable request access logs; request bodies are never logged |

Use `python main.py serve --host 0.0.0.0 --port 8000` when running inside a container. Do not expose an unauthenticated instance to an untrusted public network without adding an authentication and deployment perimeter appropriate to the environment.

## Architecture

```text
main.py                 CLI entry point
nest/
  engine.py             deterministic projection, scenario benchmarks, Monte Carlo
  validation.py         input schema, defaults and domain constraints
  server.py             standard-library HTTP API and static file handler
web/
  index.html            semantic dashboard structure
  styles.css            responsive dark interface and reduced-motion support
  app.js                API integration, charts and result rendering
main.cpp                optional C++17 deterministic CSV runner
CMakeLists.txt          C++ target and CTest smoke test
tests/
  test_engine.py        input, model and reproducibility tests
  test_server.py        API and security-header integration tests
examples/               reusable JSON scenario inputs
.github/workflows/ci.yml CI for Python and C++
```

## Tests and quality checks

Run all tests from the repository root:

```bash
python -m compileall -q main.py nest tests
python -m unittest discover -s tests -v
```

Build and test the C++ runner:

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release
ctest --test-dir build --output-on-failure
```

The CI workflow runs Python compilation and tests on Python 3.11 and 3.12, plus the CMake build and CTest smoke test.

## Container deployment

Build and start with Docker Compose:

```bash
docker compose up --build
```

The dashboard is available at [http://localhost:8000](http://localhost:8000). Stop it with `docker compose down`. The container runs as an unprivileged user, drops Linux capabilities, enables `no-new-privileges`, and mounts the application filesystem read-only. No database or external service is required.

For a production deployment, terminate TLS at a trusted reverse proxy or managed ingress, restrict network access, monitor health checks, and configure resource limits. The included compose file is a secure local starting point, not a complete multi-tenant hosting platform.

## Security and data handling

- No API keys, credentials or external service integrations are required.
- Scenario requests are validated and processed in memory. No user-provided scenario is persisted.
- JSON request bodies are limited to 64 KiB; unsupported content types and unknown API routes are rejected.
- Static file requests are resolved beneath the dashboard directory to prevent path traversal.
- Responses include content-type, frame, referrer, permissions and content-security policy headers.
- Request bodies are not written to application logs.

## Troubleshooting

**Port 8000 is already in use:** run `python main.py serve --port 8010` and open `http://127.0.0.1:8010`.

**The dashboard cannot reach the API:** access the dashboard and API through the same origin. The built-in server intentionally does not enable permissive cross-origin requests.

**The API returns `400`:** check that the payload is a JSON object, field names match the input reference, values are finite numbers, integer fields are integers and each value is in range.

**CMake cannot find a compiler:** install a C++17-capable compiler and CMake 3.20 or newer. Python operation does not depend on the C++ toolchain.

**Container health check fails:** confirm port 8000 is not remapped incorrectly and inspect `docker compose logs` for startup errors.

## License

No license is currently declared in this repository. All rights are reserved by default unless the repository owner adds a license.


## Version 1.1 analysis capabilities

NEST 1.1 adds two deterministic diagnostics to each successful simulation response.

### Policy sensitivity analysis

The sensitivity module changes five inputs independently by one percentage point in either direction, subject to each input's documented validation limits:

- Baseline real growth
- Inflation shock
- Fiscal balance
- Policy-rate change
- Fiscal stimulus

For every input change, NEST reports the relative change in final nominal GDP, the percentage-point change in final debt / GDP, and the changes in average real growth and inflation. This is a local, one-at-a-time sensitivity check. It does not estimate causal effects, parameter uncertainty or interactions between multiple simultaneous changes.

### Debt-stabilizing fiscal balance

The final-year diagnostic calculates the fiscal balance implied by a stable next-period debt ratio, using the model's effective interest rate and nominal GDP growth:

stabilizing balance = debt ratio × ((1 + effective interest rate) / (1 + nominal GDP growth) − 1)

The difference between this balance and the projected fiscal balance is reported as the fiscal improvement needed (or buffer available), in percentage points of GDP. It is a one-period arithmetic diagnostic under the model assumptions, not a debt sustainability assessment for a real government and not a fiscal-policy recommendation.

### Dashboard exports

After a successful run, use **Export CSV** to download annual projection rows or **Export JSON** to download the complete response, including assumptions, benchmarks, Monte Carlo bands and diagnostics. Export is performed in the browser; scenario files are not uploaded or stored by the server.

### Updated API response

The existing POST /api/simulate endpoint retains its input contract and adds:

- sensitivity_analysis: five one-at-a-time driver comparisons against the submitted baseline.
- debt_sustainability: final-year effective interest, nominal growth, projected and stabilizing fiscal balances, adjustment gap and interpretation.

The GET /api/model-info endpoint now advertises these analysis modules. The Python API and dashboard remain dependency-free at runtime.

Reusable scenario inputs include examples/recession_scenario.json, examples/stagflation_scenario.json and examples/debt_consolidation_scenario.json.
