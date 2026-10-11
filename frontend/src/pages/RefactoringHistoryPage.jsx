import React, { useState, useEffect, useCallback } from "react";

const API = "http://127.0.0.1:8000";

function formatDate(isoStr) {
  if (!isoStr) return "—";
  try {
    return new Date(isoStr).toLocaleDateString(undefined, {
      year: "numeric", month: "short", day: "numeric",
      hour: "2-digit", minute: "2-digit",
    });
  } catch { return isoStr; }
}

function StatusBadge({ status }) {
  const s = (status || "").toUpperCase();
  const cls = s === "ACCEPTED" ? "low" : s === "REJECTED" ? "high" : "neutral";
  return <span className={`app-sidebar-badge ${cls}`} style={{ fontSize: "0.65rem" }}>{status || "—"}</span>;
}

function VerifBadge({ status }) {
  const s = (status || "").toUpperCase();
  const cls = s === "PASSED" ? "low" : s === "FAILED" ? "high" : s === "NOT RUN" ? "neutral" : "medium";
  return <span className={`app-sidebar-badge ${cls}`} style={{ fontSize: "0.65rem" }}>{status || "NOT RUN"}</span>;
}

export default function RefactoringHistoryPage() {
  const [records, setRecords] = useState([]);
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [projectFilter, setProjectFilter] = useState("");
  const [selectedRecord, setSelectedRecord] = useState(null);

  const fetchProjects = useCallback(async () => {
    try {
      const res = await fetch(`${API}/projects`);
      const data = await res.json();
      setProjects(data.projects || []);
    } catch { /* ignore */ }
  }, []);

  const fetchRecords = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams({ limit: "200" });
      if (projectFilter) params.set("project_id", projectFilter);
      const res = await fetch(`${API}/history/refactoring?${params}`);
      if (!res.ok) throw new Error(`Server error ${res.status}`);
      const data = await res.json();
      setRecords(data.refactoring_history || []);
    } catch (err) {
      setError("Could not load refactoring history. Is the backend running?");
    } finally {
      setLoading(false);
    }
  }, [projectFilter]);

  useEffect(() => { fetchProjects(); }, [fetchProjects]);
  useEffect(() => { fetchRecords(); }, [fetchRecords]);

  const toggleDetail = (id) => {
    setSelectedRecord(prev => prev?.refactoring_id === id ? null : records.find(r => r.refactoring_id === id));
  };

  return (
    <div className="page-container" id="refactoring-history-page">
      <div className="page-header-box">
        <div className="header-left">
          <div className="page-eyebrow">PHASE 7: HISTORICAL ANALYSIS</div>
          <h2 className="page-main-title">Refactoring History</h2>
          <p className="page-subtext">
            View all recorded refactoring events. Accepted/rejected status and verification
            results are shown as originally recorded — they are never retroactively changed.
          </p>
        </div>
      </div>

      <div className="history-filters-row">
        <select
          className="history-filter-select"
          value={projectFilter}
          onChange={e => setProjectFilter(e.target.value)}
          aria-label="Filter by project"
        >
          <option value="">All Projects</option>
          {projects.map(p => (
            <option key={p.project_id} value={p.project_id}>{p.project_name}</option>
          ))}
        </select>
        <button
          className="secondary-cta-btn"
          onClick={() => setProjectFilter("")}
          style={{ padding: "0.45rem 0.9rem", fontSize: "0.8rem" }}
        >
          Clear
        </button>
      </div>

      <div className="history-meta-row">
        <span className="history-record-count">
          {loading ? "Loading…" : `${records.length} record${records.length !== 1 ? "s" : ""} found`}
        </span>
      </div>

      {loading ? (
        <div className="history-loading-state">
          <div className="spinner-ring" />
          <p>Loading refactoring history…</p>
        </div>
      ) : error ? (
        <div className="scorecard-alert alert-critical" role="alert">
          <span className="alert-icon">⚠</span>
          <div className="alert-body"><p>{error}</p></div>
        </div>
      ) : records.length === 0 ? (
        <div className="empty-state-large-panel">
          <div className="empty-state-icon-large">🪄</div>
          <h2>No Refactoring Records Yet</h2>
          <p>Refactoring events are recorded when you accept or reject a refactoring candidate.</p>
        </div>
      ) : (
        <div className="history-table-wrapper">
          <table className="history-table" aria-label="Refactoring history">
            <thead>
              <tr>
                <th>Filename</th>
                <th>Project</th>
                <th>Language</th>
                <th>Date</th>
                <th>AI Provider</th>
                <th>Decision</th>
                <th>Verification</th>
                <th>Summary</th>
              </tr>
            </thead>
            <tbody>
              {records.map(r => (
                <React.Fragment key={r.refactoring_id}>
                  <tr
                    className={`history-row ${selectedRecord?.refactoring_id === r.refactoring_id ? "row-selected" : ""}`}
                    onClick={() => toggleDetail(r.refactoring_id)}
                    style={{ cursor: "pointer" }}
                  >
                    <td><code>{r.filename}</code></td>
                    <td>{r.project_name || "—"}</td>
                    <td>{r.programming_language || "—"}</td>
                    <td>{formatDate(r.refactoring_timestamp)}</td>
                    <td>
                      <span className="app-sidebar-badge neutral" style={{ fontSize: "0.65rem" }}>
                        {r.provider_used || "unknown"}
                      </span>
                    </td>
                    <td><StatusBadge status={r.accepted_or_rejected} /></td>
                    <td><VerifBadge status={r.verification_status} /></td>
                    <td style={{ maxWidth: "200px" }}>
                      {Array.isArray(r.summary_of_changes) && r.summary_of_changes.length > 0 ? (
                        <span title={r.summary_of_changes.join("; ")}>
                          {r.summary_of_changes[0].length > 50
                            ? r.summary_of_changes[0].slice(0, 50) + "…"
                            : r.summary_of_changes[0]}
                          {r.summary_of_changes.length > 1 && (
                            <span style={{ color: "var(--text-muted)", fontSize: "0.72rem" }}>
                              {" "}(+{r.summary_of_changes.length - 1} more)
                            </span>
                          )}
                        </span>
                      ) : "—"}
                    </td>
                  </tr>
                  {selectedRecord?.refactoring_id === r.refactoring_id && (
                    <tr>
                      <td colSpan={8} style={{ padding: 0 }}>
                        <div className="project-detail-panel">
                          <div style={{ padding: "1rem 1.5rem" }}>
                            <p className="field-label" style={{ marginBottom: "0.5rem" }}>
                              Summary of Changes
                            </p>
                            {Array.isArray(r.summary_of_changes) && r.summary_of_changes.length > 0 ? (
                              <ul style={{ paddingLeft: "1.5rem", lineHeight: "1.8" }}>
                                {r.summary_of_changes.map((s, i) => <li key={i}>{s}</li>)}
                              </ul>
                            ) : (
                              <p style={{ color: "var(--text-muted)" }}>No summary recorded.</p>
                            )}
                            <div style={{ marginTop: "0.75rem", display: "flex", gap: "2rem", flexWrap: "wrap" }}>
                              <div>
                                <span className="field-label">Refactoring ID</span>
                                <code style={{ display: "block", fontSize: "0.72rem" }}>{r.refactoring_id}</code>
                              </div>
                              <div>
                                <span className="field-label">Analysis ID</span>
                                <code style={{ display: "block", fontSize: "0.72rem" }}>{r.analysis_id}</code>
                              </div>
                            </div>
                            <p style={{ marginTop: "0.5rem", fontSize: "0.75rem", color: "var(--text-muted)" }}>
                              ⚠ Rejected candidates are never shown as accepted.
                              Verification status reflects the state at time of recording.
                            </p>
                          </div>
                        </div>
                      </td>
                    </tr>
                  )}
                </React.Fragment>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
