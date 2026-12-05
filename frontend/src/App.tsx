import { useEffect, useState } from "react";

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

export default function App() {
  const [scenarios, setScenarios] = useState<string[]>([]);
  const [selected, setSelected] = useState("");
  const [upload, setUpload] = useState<File | null>(null);
  const [report, setReport] = useState<Report | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    fetch("/api/v1/scenarios")
      .then((response) => response.json())
      .then((data) => {
        setScenarios(data.scenarios || []);
        setSelected(data.scenarios?.[0] || "");
      })
      .catch(() => setError("Unable to reach the API at /api/v1."));
  }, []);

  async function investigateSample() {
    setLoading(true);
    setError("");
    setReport(null);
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
        <div><span className="brand-dot" />RootLens <strong>AI</strong></div>
        <span className="environment">LOCAL MVP</span>
      </header>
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
