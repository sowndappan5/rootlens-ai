const form = document.querySelector("#investigation-form");
const submitButton = document.querySelector("#submit-button");
const errorMessage = document.querySelector("#error-message");
const resultSection = document.querySelector("#result-section");
const resultContent = document.querySelector("#result-content");
const resultStatus = document.querySelector("#result-status");

const githubUrlInput = document.querySelector("#github_url");
const projectZipInput = document.querySelector("#project_zip");
const zipFileLabel = document.querySelector("#zip-file-label");
const projectStatus = document.querySelector("#project-status");

const logFileInput = document.querySelector("#log_file");
const logFileStatus = document.querySelector("#log-file-status");
const logTextInput = document.querySelector("#log_text");

const stackFileInput = document.querySelector("#stack_trace_file");
const stackFileStatus = document.querySelector("#stack-file-status");
const optionalDetails = document.querySelector("#optional-sources-details");

const confidenceBadge = document.querySelector("#confidence-badge");
const confidenceScoreNum = document.querySelector("#confidence-score-num");
const confidenceRationale = document.querySelector("#confidence-rationale");
const confidenceMeterFill = document.querySelector("#confidence-meter-fill");
const reinvestigateBanner = document.querySelector("#reinvestigate-banner");
const reinvestigateHint = document.querySelector("#reinvestigate-hint");
const reinvestigateButton = document.querySelector("#reinvestigate-button");

const rootCauseContent = document.querySelector("#root-cause-content");
const pipelineStepsList = document.querySelector("#pipeline-steps-list");

let lastRecommendedSources = [];

function element(tagName, className, text) {
  const node = document.createElement(tagName);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

// Step 1: Project connection feedback
function updateProjectStatus() {
  const zipFile = projectZipInput.files?.[0];
  const githubUrl = githubUrlInput.value.trim();

  if (zipFile) {
    zipFileLabel.textContent = `${zipFile.name} (${Math.max(1, Math.round(zipFile.size / 1024))} KB)`;
    projectStatus.textContent = `Project ZIP selected: ${zipFile.name} · ready for read-only inspection.`;
    projectStatus.className = "inline-status success";
  } else if (githubUrl) {
    zipFileLabel.textContent = "Private to this local server · up to 20 MB";
    projectStatus.textContent = `GitHub repository linked: ${githubUrl}`;
    projectStatus.className = "inline-status success";
  } else {
    zipFileLabel.textContent = "Private to this local server · up to 20 MB";
    projectStatus.textContent = "No project connected yet. You can still investigate with logs.";
    projectStatus.className = "inline-status";
  }
}

projectZipInput.addEventListener("change", updateProjectStatus);
githubUrlInput.addEventListener("input", updateProjectStatus);

// Step 2: File upload status
logFileInput.addEventListener("change", () => {
  const file = logFileInput.files?.[0];
  if (file) {
    logFileStatus.textContent = `Selected log file: ${file.name}`;
    logFileStatus.className = "inline-status success";
  } else {
    logFileStatus.textContent = "";
    logFileStatus.className = "inline-status";
  }
});

stackFileInput.addEventListener("change", () => {
  const file = stackFileInput.files?.[0];
  stackFileStatus.textContent = file ? `Selected: ${file.name}` : "";
  stackFileStatus.className = file ? "inline-status success" : "inline-status";
});

// Optional evidence source toggles
document.querySelectorAll(".optional-toggle").forEach((toggle) => {
  toggle.addEventListener("change", () => {
    const target = document.getElementById(toggle.dataset.target);
    const card = toggle.closest(".optional-source-card");
    const stateBadge = card?.querySelector(".source-state");
    if (target) target.hidden = !toggle.checked;
    if (stateBadge) {
      stateBadge.textContent = toggle.checked ? "Enabled" : "Optional";
      stateBadge.classList.toggle("available", toggle.checked);
    }
  });
});

// Render Confidence
function renderConfidence(confidence) {
  const score = Math.max(0, Math.min(100, Number(confidence?.score ?? 0)));
  const level = (confidence?.level || "low").toLowerCase();
  const rationale = confidence?.rationale || "Confidence reflects available evidence and correlation.";
  const reinvestigate = Boolean(confidence?.reinvestigate_recommended) || level === "low";
  lastRecommendedSources = confidence?.recommended_sources || [];

  confidenceScoreNum.textContent = `${score}%`;
  confidenceRationale.textContent = rationale;
  confidenceMeterFill.style.width = `${score}%`;
  confidenceMeterFill.className = `confidence-meter-fill level-${level}`;

  confidenceBadge.textContent = `${level.toUpperCase()} CONFIDENCE (${score}%)`;
  confidenceBadge.className = `confidence-badge level-${level}`;

  if (reinvestigate) {
    reinvestigateBanner.hidden = false;
    reinvestigateHint.textContent = lastRecommendedSources.length
      ? `Recommended: add ${lastRecommendedSources.join(", ")} and re-run for higher confidence.`
      : "Add optional evidence sources (stack traces, database info, or API/network logs) and re-run.";
  } else {
    reinvestigateBanner.hidden = true;
  }
}

// Reinvestigate CTA
reinvestigateButton.addEventListener("click", () => {
  optionalDetails.open = true;
  document.querySelectorAll(".optional-source-card").forEach((card) => {
    card.classList.add("highlight-reinvestigate");
  });
  optionalDetails.scrollIntoView({ behavior: "smooth", block: "center" });
});

// Render 7-Step Pipeline
function renderPipeline(steps) {
  pipelineStepsList.replaceChildren();
  const items = steps?.length
    ? steps
    : [
        { step: 1, name: "Incident Intake", status: "completed", summary: "Captured incident context." },
        { step: 2, name: "Log Analyzer", status: "completed", summary: "Analyzed application logs." },
        { step: 3, name: "Stack Trace Analyzer", status: "skipped", summary: "No stack trace provided." },
        { step: 4, name: "Evidence Builder", status: "completed", summary: "Normalized observed facts." },
        { step: 5, name: "Evidence Correlation", status: "completed", summary: "Correlated timestamps and services." },
        { step: 6, name: "Investigation Supervisor", status: "completed", summary: "Evaluated evidence sufficiency." },
        { step: 7, name: "Hypothesis Agent", status: "completed", summary: "Synthesized root cause." },
      ];

  for (const item of items) {
    const li = element("li", `pipeline-step status-${item.status || "completed"}`);
    const header = element("div", "pipeline-step-header");
    header.append(
      element("span", "pipeline-step-num", `0${item.step}`),
      element("strong", "pipeline-step-name", item.name),
      element("span", `pipeline-step-status ${item.status}`, item.status === "skipped" ? "Skipped" : "Completed"),
    );
    li.append(header, element("p", "pipeline-step-summary", item.summary || ""));
    pipelineStepsList.append(li);
  }
}

// Render Root Cause ("why it happened, not just where")
function renderRootCause(report) {
  rootCauseContent.replaceChildren();
  const findings = report.verified_findings ?? [];
  const unverified = report.unverified_hypotheses ?? [];
  const hypotheses = report.hypotheses ?? [];

  if (findings.length) {
    for (const finding of findings) {
      const box = element("div", "root-cause-item verified");
      box.append(
        element("p", "root-cause-statement", finding.statement),
        element("p", "root-cause-reason", finding.verification_reason || ""),
      );
      if (finding.evidence_ids?.length) {
        box.append(element("p", "evidence-meta", `Grounded in: ${finding.evidence_ids.join(", ")}`));
      }
      rootCauseContent.append(box);
    }
  } else if (unverified.length) {
    for (const item of unverified) {
      const box = element("div", "root-cause-item unverified");
      box.append(
        element("p", "root-cause-statement", item.statement),
        element("p", "root-cause-reason", item.reason || ""),
      );
      rootCauseContent.append(box);
    }
  } else if (hypotheses.length) {
    for (const hyp of hypotheses) {
      const box = element("div", "root-cause-item");
      box.append(
        element("p", "root-cause-statement", hyp.statement || hyp),
        element("p", "root-cause-reason", hyp.rationale || hyp.reason || ""),
      );
      rootCauseContent.append(box);
    }
  } else {
    rootCauseContent.append(
      element(
        "p",
        "root-cause-reason",
        report.decision_reason || "No verified root cause yet. Add more evidence or enable external AI for deeper synthesis.",
      ),
    );
  }
}

function addListCard(title, items) {
  if (!items?.length) return;
  const card = element("section", "result-card");
  card.append(element("h3", "", title));
  const list = element("ul");
  for (const item of items) list.append(element("li", "", item));
  card.append(list);
  resultContent.append(card);
}

function addEvidence(evidence) {
  if (!evidence?.length) return;
  const card = element("section", "result-card");
  card.append(element("h3", "", "Observed evidence"));
  for (const item of evidence) {
    const row = element("div", "evidence-item");
    row.append(
      element("p", "evidence-meta", `${item.evidence_id} · ${item.source_reference} · ${item.location}`),
      element("p", "evidence-text", item.content),
    );
    card.append(row);
  }
  resultContent.append(card);
}

function addCorrelations(correlations) {
  if (!correlations?.length) return;
  const card = element("section", "result-card");
  card.append(element("h3", "", "Correlated clues"));
  for (const correlation of correlations) {
    const row = element("div", "evidence-item");
    row.append(
      element("p", "evidence-meta", `${correlation.strength} · ${correlation.evidence_ids.join(" ↔ ")}`),
      element("p", "", correlation.reason),
    );
    card.append(row);
  }
  resultContent.append(card);
}

function renderReport(report) {
  resultContent.replaceChildren();
  resultStatus.textContent = (report.status || "completed").replaceAll("_", " ");
  resultSection.hidden = false;

  renderConfidence(report.confidence);
  renderRootCause(report);
  renderPipeline(report.pipeline_steps);

  addEvidence(report.observed_facts);
  addCorrelations(report.correlations);
  addListCard("Evidence gaps", report.evidence_gaps);

  resultSection.scrollIntoView({ behavior: "smooth", block: "start" });
}

// Form submission
form.addEventListener("submit", async (event) => {
  event.preventDefault();
  errorMessage.hidden = true;

  const hasLogFile = Boolean(logFileInput.files?.[0]);
  const hasLogText = Boolean(logTextInput.value.trim());
  if (!hasLogFile && !hasLogText) {
    errorMessage.textContent = "Application log is mandatory. Please upload a log file or paste log lines.";
    errorMessage.hidden = false;
    logTextInput.focus();
    return;
  }

  submitButton.disabled = true;
  submitButton.querySelector("span").textContent = "Investigating…";

  const formData = new FormData();
  formData.append("environment", "production");
  formData.append("use_ai", document.querySelector("#use_ai").checked ? "true" : "false");

  if (githubUrlInput.value.trim()) {
    formData.append("github_url", githubUrlInput.value.trim());
  }
  if (projectZipInput.files?.[0]) {
    formData.append("project_zip", projectZipInput.files[0]);
  }
  if (hasLogFile) {
    formData.append("log_file", logFileInput.files[0]);
  }
  if (hasLogText) {
    formData.append("log_text", logTextInput.value.trim());
  }
  if (stackFileInput.files?.[0]) {
    formData.append("stack_trace_file", stackFileInput.files[0]);
  }
  const stackText = document.querySelector("#stack_trace_text").value.trim();
  if (stackText) formData.append("stack_trace_text", stackText);

  const dbInfo = document.querySelector("#db_info").value.trim();
  if (dbInfo) formData.append("db_info", dbInfo);

  const apiLogs = document.querySelector("#api_network_logs").value.trim();
  if (apiLogs) formData.append("api_network_logs", apiLogs);

  const otherNotes = document.querySelector("#other_notes").value.trim();
  if (otherNotes) formData.append("other_notes", otherNotes);

  try {
    const response = await fetch("/api/investigations", {
      method: "POST",
      body: formData,
    });
    const result = await response.json();
    if (!response.ok) {
      const detail = Array.isArray(result.detail)
        ? result.detail.map((item) => item.msg).join("; ")
        : result.detail;
      throw new Error(detail || "Investigation request failed.");
    }
    renderReport(result);
  } catch (error) {
    errorMessage.textContent = error.message || "Could not reach RootLens AI.";
    errorMessage.hidden = false;
  } finally {
    submitButton.disabled = false;
    submitButton.querySelector("span").textContent = "Investigate";
  }
});
