"use strict";

const form = document.querySelector("#scenario-form");
const runButton = document.querySelector("#run-button");
const errorMessage = document.querySelector("#error-message");
const updatedLabel = document.querySelector("#updated-label");
let lastSimulation = null;
const numberFields = [
  "initial_gdp_usd_bn", "initial_debt_to_gdp_pct", "initial_inflation_pct",
  "baseline_real_growth_pct", "policy_rate_pct",
  "fiscal_balance_pct_gdp", "growth_shock_pp", "inflation_shock_pp",
  "fiscal_stimulus_pct_gdp", "policy_rate_change_pp", "horizon_years",
  "simulation_runs", "random_seed"
];

const presets = {
  base: { growth_shock_pp: 0, inflation_shock_pp: 0, fiscal_stimulus_pct_gdp: 0, policy_rate_change_pp: 0 },
  downside: { growth_shock_pp: -2, inflation_shock_pp: 1.5, fiscal_stimulus_pct_gdp: 0, policy_rate_change_pp: 1 },
  upside: { growth_shock_pp: 1, inflation_shock_pp: -0.5, fiscal_stimulus_pct_gdp: 0.5, policy_rate_change_pp: -0.5 }
};

function readInputs() {
  const values = {};
  for (const name of numberFields) {
    const field = form.elements.namedItem(name);
    const value = field.valueAsNumber;
    if (!Number.isFinite(value)) throw new Error(`Enter a valid number for ${name.replaceAll("_", " ")}.`);
    values[name] = value;
  }
  return values;
}

function formatNumber(value, digits = 1) {
  return Number(value).toLocaleString(undefined, { minimumFractionDigits: digits, maximumFractionDigits: digits });
}

function setText(id, value) {
  const element = document.getElementById(id);
  if (element) element.textContent = value;
}

function makePath(points, x, y) {
  return points.map((point, index) => `${index === 0 ? "M" : "L"}${x(index)},${y(point)}`).join(" ");
}

function renderChart(targetId, rows, bandRows, key, bandLowKey, bandHighKey, color, unit, description) {
  const container = document.getElementById(targetId);
  if (!rows.length) return;
  const width = 650;
  const height = 225;
  const margin = { top: 15, right: 16, bottom: 30, left: 55 };
  const plotWidth = width - margin.left - margin.right;
  const plotHeight = height - margin.top - margin.bottom;
  const actual = rows.map(row => Number(row[key]));
  const lower = bandRows.map(row => Number(row[bandLowKey]));
  const upper = bandRows.map(row => Number(row[bandHighKey]));
  const minValue = Math.min(...actual, ...lower);
  const maxValue = Math.max(...actual, ...upper);
  const range = Math.max(maxValue - minValue, Math.abs(maxValue) * 0.08, 1);
  const floor = minValue - range * 0.12;
  const ceiling = maxValue + range * 0.12;
  const x = index => margin.left + (actual.length === 1 ? plotWidth / 2 : index * plotWidth / (actual.length - 1));
  const y = value => margin.top + (ceiling - value) * plotHeight / (ceiling - floor);
  const line = makePath(actual, x, y);
  const bandTop = upper.map((value, index) => `${x(index)},${y(value)}`).join(" ");
  const bandBottom = lower.map((value, index) => `${x(index)},${y(value)}`).reverse().join(" ");
  const band = `${bandTop} ${bandBottom}`;
  const grid = Array.from({ length: 4 }, (_, index) => {
    const value = floor + (ceiling - floor) * index / 3;
    return `<g><line x1="${margin.left}" y1="${y(value)}" x2="${width - margin.right}" y2="${y(value)}" stroke="rgba(155,178,204,.13)" stroke-dasharray="3 5"/><text x="${margin.left - 9}" y="${y(value) + 3}" fill="#71869e" text-anchor="end" font-size="9">${formatNumber(value, 0)}</text></g>`;
  }).join("");
  const xLabels = rows.map((row, index) => `<text x="${x(index)}" y="${height - 8}" fill="#71869e" text-anchor="middle" font-size="9">Y${row.year}</text>`).join("");
  const circles = actual.map((value, index) => `<circle cx="${x(index)}" cy="${y(value)}" r="3.5" fill="#0e1a2b" stroke="${color}" stroke-width="2"><title>Year ${rows[index].year}: ${formatNumber(value, 2)} ${unit}</title></circle>`).join("");
  container.innerHTML = `<svg viewBox="0 0 ${width} ${height}" role="img" aria-label="${description}"><title>${description}</title>${grid}<polygon points="${band}" fill="rgba(138,184,255,.13)" stroke="none"/><path d="${line}" fill="none" stroke="${color}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>${circles}${xLabels}</svg>`;
}

function renderBenchmarks(benchmarks) {
  const entries = [
    ["Baseline", "baseline", "scenario-tag"],
    ["Downside", "downside", "scenario-tag scenario-downside"],
    ["Upside", "upside", "scenario-tag scenario-upside"]
  ];
  const body = document.getElementById("benchmark-table");
  body.replaceChildren();
  for (const [label, key, className] of entries) {
    const values = benchmarks[key];
    const row = document.createElement("tr");
    const cells = [
      `<span class="${className}" aria-hidden="true"></span>${label}`,
      `${formatNumber(values.average_real_growth_pct)}%`,
      `${formatNumber(values.average_inflation_pct)}%`,
      `${formatNumber(values.final_debt_to_gdp_pct)}%`
    ];
    cells.forEach((value, index) => {
      const cell = document.createElement("td");
      if (index === 0) cell.innerHTML = value;
      else cell.textContent = value;
      row.append(cell);
    });
    body.append(row);
  }
}


function formatSigned(value, digits = 1) {
  const number = Number(value);
  return (number > 0 ? "+" : "") + formatNumber(number, digits);
}

function renderSensitivity(analysis) {
  const body = document.getElementById("sensitivity-table");
  body.replaceChildren();
  for (const driver of analysis.drivers) {
    const row = document.createElement("tr");
    const label = document.createElement("td");
    label.textContent = driver.label;
    row.append(label);
    for (const outcome of [driver.lower, driver.higher]) {
      const cell = document.createElement("td");
      const inputDirection = formatSigned(outcome.input_delta) + " pp";
      cell.textContent =
        inputDirection + " · GDP " + formatSigned(outcome.final_gdp_change_pct) +
        "% · Debt " + formatSigned(outcome.final_debt_change_pp) + " pp";
      row.append(cell);
    }
    body.append(row);
  }
}

function renderFiscalSustainability(diagnostic) {
  const labels = {
    adjustment_required: "Adjustment required",
    buffer_available: "Fiscal buffer",
    approximately_stable: "Approximately stable"
  };
  setText("fiscal-status", labels[diagnostic.assessment] || "Diagnostic available");
  setText("projected-balance", formatSigned(diagnostic.projected_fiscal_balance_pct_gdp) + "% GDP");
  setText("stabilizing-balance", formatSigned(diagnostic.stabilizing_fiscal_balance_pct_gdp) + "% GDP");
  setText("fiscal-adjustment", formatSigned(diagnostic.adjustment_needed_pct_gdp) + " pp GDP");
  setText("fiscal-interpretation", diagnostic.interpretation);
  document.getElementById("fiscal-status").dataset.state = diagnostic.assessment;
}

function downloadFile(filename, content, mimeType) {
  const blob = new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.append(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}

function exportSimulationJson() {
  if (!lastSimulation) return;
  downloadFile(
    "nest-simulation.json",
    JSON.stringify(lastSimulation, null, 2) + "\n",
    "application/json;charset=utf-8"
  );
}

function exportProjectionCsv() {
  if (!lastSimulation) return;
  const columns = [
    "year", "real_growth_pct", "inflation_pct", "nominal_growth_pct",
    "nominal_gdp_usd_bn", "debt_to_gdp_pct", "fiscal_balance_pct_gdp",
    "policy_rate_pct", "unemployment_pct"
  ];
  const rows = [columns.join(",")];
  for (const projection of lastSimulation.projection) {
    rows.push(columns.map(column => String(projection[column])).join(","));
  }
  downloadFile("nest-projection.csv", rows.join("\n") + "\n", "text/csv;charset=utf-8");
}


function renderResults(result) {
  const summary = result.summary;
  const monteCarlo = result.monte_carlo;
  const last = result.projection[result.projection.length - 1];
  setText("kpi-gdp", `$${formatNumber(summary.final_nominal_gdp_usd_bn, 0)}bn`);
  setText("kpi-gdp-note", `Year ${last.year} · nominal USD`);
  setText("kpi-growth", `${formatNumber(summary.average_real_growth_pct)}%`);
  setText("kpi-inflation", `${formatNumber(summary.average_inflation_pct)}%`);
  setText("kpi-debt", `${formatNumber(summary.final_debt_to_gdp_pct)}%`);

  renderChart("gdp-chart", result.projection, monteCarlo.bands, "nominal_gdp_usd_bn", "gdp_p05_usd_bn", "gdp_p95_usd_bn", "#75e0c1", "USD bn", "Nominal GDP projection with Monte Carlo percentile range");
  renderChart("debt-chart", result.projection, monteCarlo.bands, "debt_to_gdp_pct", "debt_p05_pct", "debt_p95_pct", "#8ab8ff", "% of GDP", "Public debt to GDP projection with Monte Carlo percentile range");
  renderBenchmarks(result.benchmarks);
  renderSensitivity(result.sensitivity_analysis);
  renderFiscalSustainability(result.debt_sustainability);
  lastSimulation = result;
  document.getElementById("export-csv").disabled = false;
  document.getElementById("export-json").disabled = false;

  const contraction = monteCarlo.probability_any_year_contraction_pct;
  const debtIncrease = monteCarlo.probability_debt_ratio_above_start_pct;
  setText("risk-contraction", `${formatNumber(contraction)}%`);
  setText("risk-debt", `${formatNumber(debtIncrease)}%`);
  setText("risk-contraction-bar", "");
  setText("risk-debt-bar", "");
  document.getElementById("risk-contraction-bar").style.width = `${Math.min(100, Math.max(0, contraction))}%`;
  document.getElementById("risk-debt-bar").style.width = `${Math.min(100, Math.max(0, debtIncrease))}%`;
  setText("run-count", `${monteCarlo.runs.toLocaleString()} RUNS`);
  setText("updated-label", `Updated ${new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}`);
}

async function runSimulation(event) {
  if (event) event.preventDefault();
  errorMessage.hidden = true;
  runButton.disabled = true;
  runButton.querySelector("span:first-child").textContent = "Calculating scenario…";
  try {
    const payload = readInputs();
    const response = await fetch("/api/simulate", {
      method: "POST",
      headers: { "Content-Type": "application/json", "Accept": "application/json" },
      body: JSON.stringify(payload)
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || `Simulation failed (${response.status}).`);
    renderResults(result);
  } catch (error) {
    errorMessage.textContent = error instanceof Error ? error.message : "An unexpected error occurred.";
    errorMessage.hidden = false;
  } finally {
    runButton.disabled = false;
    runButton.querySelector("span:first-child").textContent = "Run simulation";
  }
}

form.addEventListener("submit", runSimulation);
document.getElementById("export-csv").addEventListener("click", exportProjectionCsv);
document.getElementById("export-json").addEventListener("click", exportSimulationJson);
document.querySelectorAll("[data-preset]").forEach(button => {
  button.addEventListener("click", () => {
    const preset = presets[button.dataset.preset];
    for (const [name, value] of Object.entries(preset)) form.elements.namedItem(name).value = value;
    document.querySelectorAll("[data-preset]").forEach(item => item.classList.toggle("active", item === button));
    runSimulation();
  });
});

runSimulation();
