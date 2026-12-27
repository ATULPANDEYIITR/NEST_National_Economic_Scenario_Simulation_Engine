# NEST completion plan

## Definition of done

- [x] Preserve the initial repository revision before implementation using the `backup-before-agent` branch.
- [x] Establish a documented model scope and input contract.
- [x] Implement bounded, validated macroeconomic projection inputs.
- [x] Provide deterministic annual GDP, growth, inflation, debt, fiscal, policy-rate and unemployment paths.
- [x] Provide seeded Monte Carlo uncertainty bands and explicit downside/upside benchmarks.
- [x] Deliver a responsive, keyboard-accessible browser dashboard without third-party runtime dependencies.
- [x] Expose health, model-information and simulation API endpoints with request validation and security headers.
- [x] Retain and upgrade the C++17 runner.
- [x] Add unit, API integration and C++ smoke tests.
- [x] Add reproducible local/container setup and persistent CI.
- [x] Document assumptions, limitations, configuration, architecture, deployment and troubleshooting.
- [x] Verify a fresh GitHub-hosted checkout with Python 3.11/3.12 tests and C++17 build/CTest.
- [x] Verify the application server startup and health endpoint locally; the expanded GitHub Actions check is queued in run `51501389937`.
- [ ] Create a release tag. The connected GitHub interface does not expose tag/release creation; the original revision is preserved by the backup branch.

## Prioritized milestones

1. **P0 — Preserve and inspect:** record initial commit, inspect repository contents and permissions.
2. **P1 — Core engine:** input schema, deterministic model, benchmarks, Monte Carlo and CLI.
3. **P2 — Product experience:** responsive dashboard, charts, API, validation and security headers.
4. **P3 — Engineering quality:** tests, C++ build, CI, container configuration and project documentation.
5. **P4 — Release verification:** publish stable commits, inspect CI, verify README commands and record platform limitations.

## Decisions

- Python standard library is the authoritative model/API implementation to avoid a dependency installation or network requirement.
- The browser UI uses native HTML, CSS and JavaScript; no external fonts, CDNs, trackers or chart libraries are loaded.
- The C++ target remains a lightweight deterministic CSV runner, not a duplicate web server.
- The model is explicitly labelled stylized and non-official; outputs are not presented as government forecasts.
- Existing repository visibility and licensing are left unchanged.
- Direct pushes were fast-forward only. No branch protection was bypassed; the temporary GitHub Actions token's workflow permission restriction was handled by publishing the workflow through the authenticated GitHub integration.
- No paid hosting or external service was introduced. A Docker deployment starting point is present, but no live deployment was attempted without an existing target and credentials.


## Version 1.1 extension

- [x] Add bounded one-at-a-time sensitivity analysis for five policy drivers.
- [x] Add the debt-stabilizing fiscal balance identity and adjustment-gap diagnostic.
- [x] Surface sensitivity and debt diagnostics in the browser dashboard.
- [x] Add client-side JSON and CSV exports without server-side scenario persistence.
- [x] Extend unit and HTTP integration coverage and validate browser JavaScript syntax in CI.
- [x] Confirm the new Python 3.11/3.12, C++17 and Node.js checks on the feature branch before merging.
