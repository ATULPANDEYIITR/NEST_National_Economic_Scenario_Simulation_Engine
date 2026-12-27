# Changelog

All notable project changes are documented here.

## [1.1.0] - 2026-12-27

### Added
- One-at-a-time sensitivity analysis for baseline growth, inflation shocks, fiscal balance, policy-rate changes and fiscal stimulus.
- A final-year debt-stabilizing fiscal balance diagnostic with an explicit one-period interpretation and adjustment gap.
- Dashboard tables for policy-driver impacts and fiscal sustainability diagnostics.
- Browser-side JSON and annual-projection CSV exports.
- API model-info capability metadata and Node.js syntax validation in CI.

### Notes
- The diagnostics are conditional on the stylized model and are not official forecasts, causal estimates or real-world fiscal advice.

## [1.0.0] - 2026-12-24

### Added
- Transparent macroeconomic scenario model with bounded inputs and annual projection paths.
- Seeded Monte Carlo uncertainty analysis and baseline/downside/upside benchmarks.
- Responsive dashboard with editable assumptions, forecast charts, risk signals and accessible status/error reporting.
- Standard-library HTTP API, health endpoint, model metadata endpoint and JSON CLI output.
- C++17 deterministic CSV runner and CMake/CTest integration.
- Python unit/integration tests, GitHub Actions CI, Dockerfile and hardened local Compose configuration.
- Project plan, engineering progress log, model documentation and sample recession scenario.

### Security
- Request-size and content-type checks, strict field validation, static path containment and security response headers.
- Container runs as non-root with read-only root filesystem and dropped Linux capabilities.
