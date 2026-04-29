const API_BASE = "http://localhost:5000";

const dropZone = document.getElementById("dropZone");
const apiKeyInput = document.getElementById("apiKey");
const modelOverrideInput = document.getElementById("modelOverride");
const filenameInput = document.getElementById("filename");
const languageInput = document.getElementById("language");
const codeInput = document.getElementById("codeInput");
const analyzeBtn = document.getElementById("analyzeBtn");
const clearBtn = document.getElementById("clearBtn");
const statusEl = document.getElementById("status");
const resultsEl = document.getElementById("results");
const resultContentEl = document.getElementById("resultContent");
const metaEl = document.getElementById("meta");
const copyMdBtn = document.getElementById("copyMdBtn");
const exportMdBtn = document.getElementById("exportMdBtn");
const exportPdfBtn = document.getElementById("exportPdfBtn");
const tabsNav = document.getElementById("tabsNav");
const DEFAULT_MODEL = "gemini-3-flash-preview";
let currentResult = null;
let activeTab = "overview";

apiKeyInput.value = localStorage.getItem("gemini_api_key") || "";
modelOverrideInput.value = localStorage.getItem("gemini_model_override") || "";

function setStatus(text, isError = false) {
  statusEl.textContent = text;
  statusEl.style.color = isError ? "#ff9b9b" : "#aab4d3";
}

function escapeHtml(str) {
  return String(str || "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function toList(items) {
  if (!items || !items.length) return "<p>None</p>";
  return `<ul>${items.map((it) => `<li>${escapeHtml(it)}</li>`).join("")}</ul>`;
}

function severityClass(severity) {
  const s = (severity || "").toLowerCase();
  if (s.includes("critical")) return "sev-critical";
  if (s.includes("high")) return "sev-high";
  if (s.includes("medium")) return "sev-medium";
  if (s.includes("low")) return "sev-low";
  return "sev-info";
}

function buildMarkdownReport(result) {
  const meta = result._meta || {};
  const issues = (result.issues || [])
    .map(
      (issue, idx) =>
        `${idx + 1}. **${issue.title}** (${issue.severity})\n   - Category: ${issue.category}\n   - Why: ${issue.why_it_matters}\n   - Fix: ${issue.suggested_fix}`
    )
    .join("\n");

  const perFunction = (result.time_complexity?.per_function || [])
    .map(
      (item) =>
        `- \`${item.function_name}\`: ${item.complexity} (${item.reasoning})`
    )
    .join("\n");

  const optimizations = (result.optimization_opportunities || [])
    .map(
      (item, idx) =>
        `${idx + 1}. **${item.idea}**\n   - Impact: ${item.expected_impact}\n   - Tradeoffs: ${item.tradeoffs}`
    )
    .join("\n");

  const robustness = (result.robustness_improvements || [])
    .map((item) => `- ${item}`)
    .join("\n");

  const tests = (result.tests_to_add || []).map((item) => `- ${item}`).join("\n");
  const assumptions = (result.assumptions || [])
    .map((item) => `- ${item}`)
    .join("\n");

  return `# Code Analysis Report

## Metadata
- Model: ${meta.model || "unknown"}
- Prompt tokens: ${meta.prompt_tokens ?? "n/a"}
- Response tokens: ${meta.response_tokens ?? "n/a"}

## Overview
${result.logic_summary || "n/a"}

## Issues
${issues || "No issues detected."}

## Robustness Improvements
${robustness || "None"}

## Complexity
- Overall: ${result.time_complexity?.overall || "n/a"}
- Notes: ${result.time_complexity?.notes || "n/a"}
${perFunction || "- No per-function complexity available"}

## Optimization Opportunities
${optimizations || "None"}

## Tests to Add
${tests || "None"}

## Assumptions
${assumptions || "None"}

## Confidence
${result.confidence || "n/a"}
`;
}

function detailsBlock(title, contentHtml, open = false) {
  return `
    <details class="collapse-block" ${open ? "open" : ""}>
      <summary>${escapeHtml(title)}</summary>
      <div class="collapse-content">${contentHtml}</div>
    </details>
  `;
}

function renderActiveTab() {
  if (!currentResult) return;

  const result = currentResult;
  const issues = (result.issues || [])
    .map(
      (issue) => `
        <li>
          <strong>${escapeHtml(issue.title)}</strong>
          <span class="severity ${severityClass(issue.severity)}">${escapeHtml(issue.severity)}</span><br/>
          Category: ${escapeHtml(issue.category)}<br/>
          Why: ${escapeHtml(issue.why_it_matters)}<br/>
          Fix: ${escapeHtml(issue.suggested_fix)}
        </li>
      `
    )
    .join("");

  const perFunction = (result.time_complexity?.per_function || [])
    .map(
      (f) =>
        `<li><code>${escapeHtml(f.function_name)}</code> - ${escapeHtml(
          f.complexity
        )} (${escapeHtml(f.reasoning)})</li>`
    )
    .join("");

  const optimizations = (result.optimization_opportunities || [])
    .map(
      (o) => `
        <li>
          <strong>${escapeHtml(o.idea)}</strong><br/>
          Impact: ${escapeHtml(o.expected_impact)}<br/>
          Tradeoffs: ${escapeHtml(o.tradeoffs)}
        </li>
      `
    )
    .join("");

  const tabTemplates = {
    overview: `
      ${detailsBlock("Logic Summary", `<p>${escapeHtml(result.logic_summary)}</p>`, true)}
      ${detailsBlock(
        "Robustness Improvements",
        toList(result.robustness_improvements),
        true
      )}
      ${detailsBlock("Tests to Add", toList(result.tests_to_add))}
      ${detailsBlock(
        "Assumptions & Confidence",
        `${toList(result.assumptions)}<p><strong>Confidence:</strong> ${escapeHtml(
          result.confidence
        )}</p>`
      )}
    `,
    issues: `
      <div class="card">
        <h3>Flaws / Issues</h3>
        ${
          issues
            ? `<ul class="result-list issue-list">${issues}</ul>`
            : "<p>No issues detected.</p>"
        }
      </div>
    `,
    complexity: `
      ${detailsBlock(
        "Complexity Summary",
        `<p><strong>Overall:</strong> ${escapeHtml(
          result.time_complexity?.overall
        )}</p>
        <p><strong>Notes:</strong> ${escapeHtml(result.time_complexity?.notes)}</p>`,
        true
      )}
      ${detailsBlock(
        "Per Function Complexity",
        perFunction ? `<ul class="result-list">${perFunction}</ul>` : "<p>None</p>",
        true
      )}
    `,
    optimizations: `
      ${detailsBlock(
        "Optimization Opportunities",
        optimizations ? `<ul class="result-list">${optimizations}</ul>` : "<p>None</p>",
        true
      )}
    `,
  };

  resultContentEl.innerHTML = tabTemplates[activeTab] || tabTemplates.overview;
}

function setActiveTab(tabName) {
  activeTab = tabName;
  const buttons = tabsNav.querySelectorAll(".tab-btn");
  buttons.forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.tab === tabName);
  });
  renderActiveTab();
}

function renderResult(result) {
  currentResult = result;
  const meta = result._meta || {};
  metaEl.innerHTML = `
    <p>
      <strong>Model:</strong> <code>${escapeHtml(meta.model || "unknown")}</code>
      | <strong>Prompt tokens:</strong> ${escapeHtml(meta.prompt_tokens ?? "n/a")}
      | <strong>Response tokens:</strong> ${escapeHtml(meta.response_tokens ?? "n/a")}
    </p>
  `;
  setActiveTab("overview");
  resultsEl.classList.remove("hidden");
}

function downloadFile(filename, content, mimeType) {
  const blob = new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  document.body.removeChild(anchor);
  URL.revokeObjectURL(url);
}

async function copyMarkdownReport() {
  if (!currentResult) {
    setStatus("No report available to copy.", true);
    return;
  }

  const markdown = buildMarkdownReport(currentResult);
  try {
    await navigator.clipboard.writeText(markdown);
    setStatus("Markdown report copied to clipboard.");
  } catch (error) {
    setStatus("Clipboard permission denied. Try Export Markdown.", true);
  }
}

function exportMarkdownReport() {
  if (!currentResult) {
    setStatus("No report available to export.", true);
    return;
  }
  const markdown = buildMarkdownReport(currentResult);
  downloadFile("code-analysis-report.md", markdown, "text/markdown");
  setStatus("Markdown report exported.");
}

function exportPdfReport() {
  if (!currentResult) {
    setStatus("No report available to export.", true);
    return;
  }
  const markdown = buildMarkdownReport(currentResult);
  const printable = `
    <!doctype html>
    <html>
      <head>
        <meta charset="UTF-8" />
        <title>Code Analysis Report</title>
        <style>
          body { font-family: Arial, sans-serif; padding: 24px; line-height: 1.45; color: #111; }
          h1, h2 { margin: 0 0 10px; }
          pre { white-space: pre-wrap; word-break: break-word; font-family: Consolas, monospace; }
        </style>
      </head>
      <body>
        <h1>Code Analysis Report</h1>
        <pre>${escapeHtml(markdown)}</pre>
      </body>
    </html>
  `;
  const printWindow = window.open("", "_blank");
  if (!printWindow) {
    setStatus("Popup blocked. Allow popups to export PDF.", true);
    return;
  }
  printWindow.document.open();
  printWindow.document.write(printable);
  printWindow.document.close();
  printWindow.focus();
  printWindow.print();
}

async function analyzeCode() {
  const code = codeInput.value.trim();
  const apiKey = apiKeyInput.value.trim();
  const modelOverride = modelOverrideInput.value.trim();
  if (!code) {
    setStatus("Please paste code first.", true);
    return;
  }
  if (!apiKey) {
    setStatus("Please enter Gemini API key.", true);
    return;
  }

  analyzeBtn.disabled = true;
  setStatus("Analyzing with Gemini...");

  try {
    const response = await fetch(`${API_BASE}/api/analyze`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        code,
        language: languageInput.value,
        filename: filenameInput.value.trim(),
        gemini_api_key: apiKey,
        model_override: modelOverride,
      }),
    });

    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.error || "Analysis failed");
    }

    renderResult(data);
    setStatus("Analysis completed.");
    localStorage.setItem("gemini_api_key", apiKey);
    localStorage.setItem("gemini_model_override", modelOverride);
  } catch (error) {
    setStatus(error.message || "Failed to analyze code.", true);
  } finally {
    analyzeBtn.disabled = false;
  }
}

function clearAll() {
  codeInput.value = "";
  languageInput.value = "";
  filenameInput.value = "";
  resultContentEl.innerHTML = "";
  metaEl.innerHTML = "";
  currentResult = null;
  activeTab = "overview";
  resultsEl.classList.add("hidden");
  setStatus("");
}

dropZone.addEventListener("dragover", (event) => {
  event.preventDefault();
  dropZone.classList.add("drag-over");
});

dropZone.addEventListener("dragleave", () => {
  dropZone.classList.remove("drag-over");
});

dropZone.addEventListener("drop", async (event) => {
  event.preventDefault();
  dropZone.classList.remove("drag-over");
  const file = event.dataTransfer.files?.[0];
  if (!file) return;

  const text = await file.text();
  codeInput.value = text;
  filenameInput.value = file.name;
  setStatus(`Loaded ${file.name}`);
});

modelOverrideInput.addEventListener("blur", () => {
  if (!modelOverrideInput.value.trim()) {
    setStatus(`Using default model: ${DEFAULT_MODEL}`);
  }
});

tabsNav.addEventListener("click", (event) => {
  const tabButton = event.target.closest(".tab-btn");
  if (!tabButton) return;
  setActiveTab(tabButton.dataset.tab);
});

analyzeBtn.addEventListener("click", analyzeCode);
clearBtn.addEventListener("click", clearAll);
copyMdBtn.addEventListener("click", copyMarkdownReport);
exportMdBtn.addEventListener("click", exportMarkdownReport);
exportPdfBtn.addEventListener("click", exportPdfReport);
