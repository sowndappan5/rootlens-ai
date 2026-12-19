import { useEffect, useRef, useState, type ChangeEvent } from "react";
import { discoverProjectFiles, formatFileSize, type ProjectFileCandidate } from "./projectFiles";

type Candidate = {
  candidate_id: string;
  service_name: string;
  root_cause: string;
  score: number;
  factors: Record<string, number>;
  evidence: Array<{ event_template: string; service_name: string; count: number; event_ids: string[] }>;
  explanation: string;
};

type Report = {
  status: "localized" | "inconclusive";
  incident_summary: string;
  processed_event_count: number;
  relevant_event_count: number;
  affected_services: string[];
  ranked_candidates: Candidate[];
  evidence_timeline: Array<{ timestamp: string; service: string; severity: string; message: string }>;
  dependency_relationships: Array<{ from: string; to: string }>;
  suggested_steps: string[];
  limitations: string[];
  validation_issues: Array<{ code: string; message: string }>;
};

type ProjectEvidence = {
  evidence_id: string;
  path: string;
  line: number | null;
  kind: string;
  excerpt: string;
};

type ProjectHypothesis = {
  title: string;
  explanation: string;
  likelihood: "low" | "medium" | "high" | "unknown";
  evidence_ids: string[];
  suggested_fixes: string[];
};

type ProjectReport = {
  status: "evidence_ready" | "hypotheses_available" | "inconclusive";
  mode: "local_evidence" | "external_llm";
  summary: string;
  what_happened: string;
  where: string[];
  likely_causes: ProjectHypothesis[];
  evidence: ProjectEvidence[];
  files_reviewed: number;
  file_kinds: Record<string, number>;
  log_events_found: number;
  trace_references_found: number;
  redaction_counts: Record<string, number>;
  missing_evidence: string[];
  limitations: string[];
};

export default function App() {
  const [scenarios, setScenarios] = useState<string[]>([]);
  const [selected, setSelected] = useState("");
  const [upload, setUpload] = useState<File | null>(null);
  const [report, setReport] = useState<Report | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [folderPickerSupported, setFolderPickerSupported] = useState(
    () => typeof document !== "undefined" && "webkitdirectory" in document.createElement("input"),
  );
  const [projectName, setProjectName] = useState("");
  const [projectFiles, setProjectFiles] = useState<ProjectFileCandidate[]>([]);
  const [selectedProjectPaths, setSelectedProjectPaths] = useState<Set<string>>(new Set());
  const [ignoredProjectFileCount, setIgnoredProjectFileCount] = useState(0);
  const [omittedProjectFileCount, setOmittedProjectFileCount] = useState(0);
  const [unscannedProjectFileCount, setUnscannedProjectFileCount] = useState(0);
  const [projectApproved, setProjectApproved] = useState(false);
  const [projectReport, setProjectReport] = useState<ProjectReport | null>(null);
  const [projectAnalyzing, setProjectAnalyzing] = useState(false);
  const [externalModelConfigured, setExternalModelConfigured] = useState(false);
  const [externalModelConfigurationError, setExternalModelConfigurationError] = useState("");
  const [allowExternalModel, setAllowExternalModel] = useState(false);
  const projectFolderInput = useRef<HTMLInputElement>(null);

  useEffect(() => {
    const folderInput = document.createElement("input");
    const canSelectFolders = "webkitdirectory" in folderInput;
    setFolderPickerSupported(canSelectFolders);
    if (canSelectFolders) projectFolderInput.current?.setAttribute("webkitdirectory", "");

    fetch("/api/v1/project/llm-status")
      .then((response) => response.json())
      .then((data) => {
        setExternalModelConfigured(Boolean(data.configured));
        setExternalModelConfigurationError(data.configuration_error || "");
      })
      .catch(() => {
        setExternalModelConfigured(false);
        setExternalModelConfigurationError("Could not check external AI configuration.");
      });

    fetch("/api/v1/scenarios")
      .then((response) => response.json())
      .then((data) => {
        setScenarios(data.scenarios || []);
        setSelected(data.scenarios?.[0] || "");
      })
      .catch(() => setError("Unable to reach the API at /api/v1."));
  }, []);

  function chooseProjectFolder(event: ChangeEvent<HTMLInputElement>) {
    const files = Array.from(event.currentTarget.files || []);
    const discovery = discoverProjectFiles(files);
    setProjectName(discovery.rootName);
    setProjectFiles(discovery.candidates);
    setSelectedProjectPaths(new Set(discovery.candidates.map((candidate) => candidate.path)));
    setIgnoredProjectFileCount(discovery.ignoredCount);
    setOmittedProjectFileCount(discovery.omittedCount);
    setUnscannedProjectFileCount(discovery.unscannedCount);
    setProjectApproved(false);
    setAllowExternalModel(false);
    setProjectReport(null);
    setReport(null);
    event.currentTarget.value = "";
  }

  function toggleProjectFile(path: string) {
    setSelectedProjectPaths((current) => {
      const next = new Set(current);
      if (next.has(path)) next.delete(path);
      else next.add(path);
      return next;
    });
    setProjectApproved(false);
    setAllowExternalModel(false);
    setProjectReport(null);
  }

  function approveProjectFiles() {
    setProjectApproved(true);
    setAllowExternalModel(false);
    setProjectReport(null);
  }

  async function analyzeApprovedProject() {
    if (!projectApproved || selectedProjectPaths.size === 0) return;
    const approvedFiles = projectFiles.filter((candidate) => selectedProjectPaths.has(candidate.path));
    if (approvedFiles.length > 100) {
      setError("Select no more than 100 files for one analysis.");
      return;
    }
    if (approvedFiles.some((candidate) => candidate.file.size > 1_000_000)) {
      setError("Each selected file must be 1 MB or smaller. Remove large files and try again.");
      return;
    }
    if (approvedFiles.reduce((total, candidate) => total + candidate.file.size, 0) > 5_000_000) {
      setError("Selected files exceed the 5 MB analysis limit. Remove files and try again.");
      return;
    }

    setProjectAnalyzing(true);
    setError("");
    setReport(null);
    setProjectReport(null);
    try {
      const files = await Promise.all(approvedFiles.map(async (candidate) => ({
        path: candidate.path,
        content: await candidate.file.text(),
      })));
      const requestBody = JSON.stringify({ files, allow_external_model: allowExternalModel });
      if (new TextEncoder().encode(requestBody).length > 11_000_000) {
        throw new Error("Encoded request exceeds the 11 MB limit. Remove files and try again.");
      }
      const response = await fetch("/api/v1/project/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: requestBody,
      });
      if (!response.ok) {
        const detail = await response.json();
        throw new Error(typeof detail.detail === "string" ? detail.detail : "Project analysis failed validation.");
      }
      setProjectReport(await response.json());
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Project analysis failed.");
    } finally {
      setProjectAnalyzing(false);
    }
  }

  async function investigateSample() {
    setLoading(true);
    setError("");
    setReport(null);
    setProjectReport(null);
    try {
      const scenario = await fetch(`/api/v1/scenarios/${selected}`).then((response) => response.json());
      const response = await fetch("/api/v1/investigate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ telemetry: JSON.stringify(scenario.records), window_seconds: 300 }),
      });
      if (!response.ok) throw new Error("Investigation request failed");
      setReport(await response.json());
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Investigation failed");
    } finally {
      setLoading(false);
    }
  }

  async function investigateUpload() {
    if (!upload) return;
    setLoading(true);
    setError("");
    setReport(null);
    setProjectReport(null);
    try {
      const form = new FormData();
      form.append("file", upload);
      const response = await fetch("/api/v1/investigate/upload", { method: "POST", body: form });
      if (!response.ok) throw new Error((await response.json()).detail || "Upload failed");
      setReport(await response.json());
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Upload failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main>
      <header>
        <div className="brand-lockup">
          <img src="/root-lens.png" alt="RootLens" />
        </div>
        <span className="environment">LOCAL MVP</span>
      </header>
      <section className="project-access">
        <div className="panel project-panel">
          <div>
            <h2>Select a project folder</h2>
            <p>Choose a local folder. RootLens will list likely source files, logs, traces, and project metadata for your review.</p>
          </div>
          <input
            ref={projectFolderInput}
            id="project-folder"
            className="visually-hidden"
            type="file"
            multiple
            onChange={chooseProjectFolder}
            aria-describedby="folder-privacy"
          />
          {folderPickerSupported ? (
            <button onClick={() => projectFolderInput.current?.click()}>Choose project folder</button>
          ) : (
            <p className="alert">This browser does not support folder selection. Use a current desktop browser with directory upload support.</p>
          )}
          <p id="folder-privacy" className="privacy-note">
            Folder review checks names and sizes only. Contents are read and sent to your local RootLens API only after you approve files and start analysis.
          </p>
        </div>
        {projectName && (
          <div className="panel project-review">
            <div className="project-review-heading">
              <div>
                <h2>Review files in {projectName}</h2>
                <p>{projectFiles.length} shown · {selectedProjectPaths.size} selected · {ignoredProjectFileCount} excluded as irrelevant or sensitive</p>
              </div>
              <div className="project-actions">
                <button className="secondary-button" onClick={() => {
                  setSelectedProjectPaths(new Set(projectFiles.map((candidate) => candidate.path)));
                  setProjectApproved(false);
                  setAllowExternalModel(false);
                }}>Select all shown</button>
                <button className="secondary-button" onClick={() => {
                  setSelectedProjectPaths(new Set());
                  setProjectApproved(false);
                  setAllowExternalModel(false);
                }}>Clear selection</button>
              </div>
            </div>
            {omittedProjectFileCount > 0 && (
              <p className="selection-warning">
                {omittedProjectFileCount} more relevant files were not listed (review limit: 500). Choose a smaller project folder to review them.
              </p>
            )}
            {unscannedProjectFileCount > 0 && (
              <p className="selection-warning">
                {unscannedProjectFileCount} files were not scanned (folder scan limit: 20,000). Choose a smaller project folder.
              </p>
            )}
            {projectFiles.length > 0 ? (
              <ul className="project-file-list">
                {projectFiles.map((candidate) => (
                  <li key={candidate.path}>
                    <label>
                      <input
                        type="checkbox"
                        checked={selectedProjectPaths.has(candidate.path)}
                        onChange={() => toggleProjectFile(candidate.path)}
                      />
                      <span className="project-file-name">{candidate.path}</span>
                      <span className="project-file-meta">{candidate.kind} · {formatFileSize(candidate.file.size)}</span>
                    </label>
                  </li>
                ))}
              </ul>
            ) : (
              <p>No likely source, log, trace, or project context files were found in this folder.</p>
            )}
            <div className="project-approval">
              <button onClick={approveProjectFiles} disabled={selectedProjectPaths.size === 0}>
                Approve {selectedProjectPaths.size} file{selectedProjectPaths.size === 1 ? "" : "s"}
              </button>
              {projectApproved && (
                <p className="approval-confirmation">
                  Selection approved. No contents have been sent yet; start analysis below when ready.
                </p>
              )}
            </div>
            {projectApproved && (
              <div className="project-analysis-controls">
                {externalModelConfigured ? (
                  <label className="external-consent">
                    <input
                      type="checkbox"
                      checked={allowExternalModel}
                      onChange={(event) => setAllowExternalModel(event.target.checked)}
                    />
                    Send sanitized evidence excerpts to the configured external AI provider for root-cause hypotheses.
                  </label>
                ) : (
                  <p className="privacy-note">
                    External AI is not configured. {externalModelConfigurationError || "Analysis will stay local and only collect evidence."}
                  </p>
                )}
                {externalModelConfigured && (
                  <p className="privacy-note">
                    External analysis is off unless you select the consent box. RootLens redacts common secret and personal-data patterns first, but redaction cannot guarantee removal of every sensitive value.
                  </p>
                )}
                <button onClick={analyzeApprovedProject} disabled={projectAnalyzing || selectedProjectPaths.size === 0}>
                  {projectAnalyzing ? "Analyzing approved files..." : allowExternalModel ? "Analyze with external AI" : "Analyze locally"}
                </button>
              </div>
            )}
            <p className="privacy-note">
              Known sensitive paths and names (including .git, node_modules, .env, credentials, and key files) are excluded. Content is sanitized on the local API; never assume pattern-based redaction is exhaustive.
            </p>
          </div>
        )}
      </section>
      <section className="controls">
        <div className="panel">
          <h2>Investigation input</h2>
          <label htmlFor="scenario">Sample incident</label>
          <select id="scenario" value={selected} onChange={(event) => setSelected(event.target.value)}>
            {scenarios.map((scenario) => <option key={scenario} value={scenario}>{scenario}</option>)}
          </select>
          <button onClick={investigateSample} disabled={loading || !selected}>
            {loading ? "Investigating..." : "Investigate sample"}
          </button>
        </div>
        <div className="panel">
          <h2>Upload telemetry</h2>
          <label htmlFor="upload">JSON, JSONL, log or text (max 5 MB)</label>
          <input id="upload" type="file" accept=".json,.jsonl,.log,.txt" onChange={(event) => setUpload(event.target.files?.[0] || null)} />
          <button onClick={investigateUpload} disabled={loading || !upload}>Investigate upload</button>
        </div>
      </section>
      {error && <div className="alert">{error}</div>}
      {projectReport && (
        <section className="results project-results">
          <div className={`status ${projectReport.status === "hypotheses_available" ? "localized" : "inconclusive"}`}>
            {projectReport.mode === "external_llm" ? "AI hypotheses — review evidence" : "Local evidence review"}
          </div>
          <h1>{projectReport.summary}</h1>
          <p>{projectReport.what_happened}</p>
          <div className="metrics">
            <div><span>Files reviewed</span><strong>{projectReport.files_reviewed}</strong></div>
            <div><span>Log events</span><strong>{projectReport.log_events_found}</strong></div>
            <div><span>Trace frames</span><strong>{projectReport.trace_references_found}</strong></div>
          </div>
          {projectReport.where.length > 0 && <p><strong>Relevant locations:</strong> {projectReport.where.join(", ")}</p>}
          <article className="project-findings">
            <h2>Possible root causes</h2>
            {projectReport.likely_causes.map((cause) => (
              <div className="project-cause" key={cause.title}>
                <h3>{cause.title} <small>Likelihood: {cause.likelihood}</small></h3>
                <p>{cause.explanation}</p>
                <p><strong>Evidence:</strong> {cause.evidence_ids.join(", ")}</p>
                {cause.suggested_fixes.length > 0 && (
                  <>
                    <strong>Suggested checks or fixes</strong>
                    <ul>{cause.suggested_fixes.map((suggestion) => <li key={suggestion}>{suggestion}</li>)}</ul>
                  </>
                )}
              </div>
            ))}
            {projectReport.likely_causes.length === 0 && <p>No root-cause hypothesis was produced. Review the evidence and missing information.</p>}
          </article>
          <article className="project-findings">
            <h2>Sanitized evidence ({projectReport.evidence.length})</h2>
            <ul className="project-evidence-list">
              {projectReport.evidence.map((item) => (
                <li key={item.evidence_id}>
                  <code>{item.evidence_id}</code>
                  <span>{item.path}{item.line ? `:${item.line}` : ""} · {item.kind}</span>
                  <pre>{item.excerpt}</pre>
                </li>
              ))}
            </ul>
          </article>
          {Object.keys(projectReport.redaction_counts).length > 0 && (
            <p className="privacy-note">Redacted patterns: {Object.entries(projectReport.redaction_counts).map(([name, count]) => `${name} (${count})`).join(", ")}</p>
          )}
          {projectReport.missing_evidence.length > 0 && (
            <article className="project-findings">
              <h2>Missing evidence</h2>
              <ul>{projectReport.missing_evidence.map((item) => <li key={item}>{item}</li>)}</ul>
            </article>
          )}
          <article className="project-findings">
            <h2>Limitations</h2>
            <ul>{projectReport.limitations.map((item) => <li key={item}>{item}</li>)}</ul>
          </article>
        </section>
      )}
      {report && (
        <section className="results">
          <div className={`status ${report.status}`}>{report.status === "localized" ? "Candidate localized" : "Inconclusive"}</div>
          <h1>{report.incident_summary}</h1>
          <div className="metrics">
            <div><span>Processed</span><strong>{report.processed_event_count}</strong></div>
            <div><span>Relevant</span><strong>{report.relevant_event_count}</strong></div>
            <div><span>Affected</span><strong>{report.affected_services.join(", ") || "None"}</strong></div>
          </div>
          <div className="columns">
            <article>
              <h2>Ranked candidates</h2>
              {report.ranked_candidates.map((candidate, index) => (
                <details key={candidate.candidate_id} open={index === 0}>
                  <summary>
                    <span>{index + 1}. {candidate.root_cause}</span>
                    <strong>{candidate.score.toFixed(3)}</strong>
                  </summary>
                  <p>{candidate.explanation}</p>
                  <div className="scores">
                    {Object.entries(candidate.factors).map(([name, value]) => (
                      <span key={name}>{name}: {value.toFixed(2)}</span>
                    ))}
                  </div>
                  <ul>{candidate.evidence.map((item) => <li key={item.event_template}>{item.service_name}: {item.event_template} ({item.count} events)</li>)}</ul>
                </details>
              ))}
              {report.ranked_candidates.length === 0 && <p>No candidates could be supported by evidence.</p>}
            </article>
            <article>
              <h2>Evidence timeline</h2>
              <div className="timeline">
                {report.evidence_timeline.slice(0, 40).map((event, index) => (
                  <div key={`${event.timestamp}-${index}`}><time>{event.timestamp}</time><b>{event.severity}</b><span>{event.service}: {event.message}</span></div>
                ))}
              </div>
              {report.evidence_timeline.length === 0 && <p>No warning or error events in the evidence timeline.</p>}
            </article>
          </div>
          <article className="next">
            <h2>Suggested next steps</h2>
            <ul>{report.suggested_steps.map((step) => <li key={step}>{step}</li>)}</ul>
            <h2>Limitations</h2>
            <ul>{report.limitations.map((item) => <li key={item}>{item}</li>)}</ul>
            {report.validation_issues.length > 0 && <p>{report.validation_issues.length} validation issue(s) were found.</p>}
          </article>
        </section>
      )}
    </main>
  );
}
