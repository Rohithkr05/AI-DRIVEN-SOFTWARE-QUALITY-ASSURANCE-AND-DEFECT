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

function RiskBadge({ level }) {
  if (!level) return <span>—</span>;
  const cls = level.toUpperCase() === "HIGH" ? "high" : level.toUpperCase() === "MEDIUM" ? "medium" : "low";
  return <span className={`risk-badge risk-${cls}`}>{level}</span>;
}

export default function AnalysisHistoryPage() {
  const [records, setRecords] = useState([]);
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Filters
  const [filenameSearch, setFilenameSearch] = useState("");
  const [projectFilter, setProjectFilter] = useState("");
  const [languageFilter, setLanguageFilter] = useState("");
  const [riskFilter, setRiskFilter] = useState("");

  // Compare mode
  const [compareMode, setCompareMode] = useState(false);
  const [compareIds, setCompareIds] = useState([]);
  const [compareResult, setCompareResult] = useState(null);
  const [compareLoading, setCompareLoading] = useState(false);

  // Detail view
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
      const params = new URLSearchParams();
      if (projectFilter) params.set("project_id", projectFilter);
      if (languageFilter) params.set("language", languageFilter);
      if (riskFilter) params.set("risk_level", riskFilter);
      if (filenameSearch) params.set("filename", filenameSearch);
      params.set("limit", "200");
      const res = await fetch(`${API}/history/analyses?${params}`);
      if (!res.ok) throw new Error(`Server error ${res.status}`);
      const data = await res.json();
      setRecords(data.analyses || []);
    } catch (err) {
      setError("Could not load analysis history. Is the backend running?");
    } finally {
      setLoading(false);
    }
  }, [projectFilter, languageFilter, riskFilter, filenameSearch]);

  useEffect(() => {
    fetchProjects();
  }, [fetchProjects]);

  useEffect(() => {
    const timer = setTimeout(() => fetchRecords(), 300);
    return () => clearTimeout(timer);
  }, [fetchRecords]);

  const toggleCompare = (id) => {
    setCompareIds(prev => {
      if (prev.includes(id)) return prev.filter(x => x !== id);
      if (prev.length >= 2) return [prev[1], id];
      return [...prev, id];
    });
    setCompareResult(null);
  };

  const runCompare = async () => {
    if (compareIds.length !== 2) return;
    setCompareLoading(true);
    setCompareResult(null);
    try {
      const res = await fetch(`${API}/history/compare?first_id=${compareIds[0]}&second_id=${compareIds[1]}`);
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Compare failed");
      setCompareResult(data);
    } catch (err) {
      setCompareResult({ error: err.message });
    } finally {
      setCompareLoading(false);
    }
  };

  const loadDetail = async (analysisId) => {
    if (selectedRecord?.analysis_id === analysisId) { setSelectedRecord(null); return; }
    try {
      const res = await fetch(`${API}/history/analyses/${analysisId}`);
      const data = await res.json();
      setSelectedRecord(data);
    } catch { /* ignore */ }
  };

  const deltaCls = (delta) => {
    if (delta === null || delta === undefined) return "";
    return delta > 0 ? "positive" : delta < 0 ? "negative" : "";
  };

  return (
    <div className="page-container" id="analysis-history-page">
      <div className="page-header-box">
        <div className="header-left">
          <div className="page-eyebrow">PHASE 7: HISTORICAL ANALYSIS</div>
          <h2 className="page-main-title">Analysis History</h2>
          <p className="page-subtext">
            Browse all historical analysis results. Values shown are exactly as recorded —
            they are never recalculated from current engine state.
          </p>
        </div>
        <div className="header-right-actions">
          <button
            type="button"
            className={`secondary-cta-btn ${compareMode ? "highlight" : ""}`}
            onClick={() => { setCompareMode(!compareMode); setCompareIds([]); setCompareResult(null); }}
          >
            {compareMode ? "Exit Compare Mode" : "⇄ Compare Analyses"}
          </button>
        </div>
      </div>

      {/* FILTERS */}
      <div className="history-filters-row">
        <input
          className="history-search-input"
          placeholder="Search by filename…"
          value={filenameSearch}
          onChange={e => setFilenameSearch(e.target.value)}
          aria-label="Search by filename"
        />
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
        <select
          className="history-filter-select"
          value={languageFilter}
          onChange={e => setLanguageFilter(e.target.value)}
          aria-label="Filter by language"
        >
          <option value="">All Languages</option>
          <option value="Python">Python</option>
          <option value="Java">Java</option>
          <option value="C">C</option>
          <option value="C++">C++</option>
        </select>
        <select
          className="history-filter-select"
          value={riskFilter}
          onChange={e => setRiskFilter(e.target.value)}
          aria-label="Filter by risk"
        >
          <option value="">All Risk Levels</option>
          <option value="HIGH">High Risk</option>
          <option value="MEDIUM">Medium Risk</option>
          <option value="LOW">Low Risk</option>
        </select>
        <button
          className="secondary-cta-btn"
          onClick={() => { setFilenameSearch(""); setProjectFilter(""); setLanguageFilter(""); setRiskFilter(""); }}
          style={{ padding: "0.45rem 0.9rem", fontSize: "0.8rem" }}
        >
          Clear
        </button>
      </div>

      {/* COMPARE PANEL */}
      {compareMode && (
        <div className="compare-banner">
          <span>
            {compareIds.length === 0 ? "Select 2 analyses to compare" :
             compareIds.length === 1 ? "Select 1 more analysis" :
             "2 analyses selected — ready to compare"}
          </span>
          {compareIds.length === 2 && (
            <button className="primary-cta-btn" onClick={runCompare} disabled={compareLoading}>
              {compareLoading ? "Comparing…" : "⇄ Compare Now"}
            </button>
          )}
        </div>
      )}

      {/* COMPARE RESULT */}
      {compareResult && !compareResult.error && (
        <div className="compare-result-panel panel">
          <div className="panel-title">
            <h3>⇄ Side-by-Side Comparison</h3>
            <button className="secondary-cta-btn" style={{ padding: "0.3rem 0.7rem", fontSize: "0.75rem" }}
              onClick={() => setCompareResult(null)}>Close</button>
          </div>
          <div style={{ overflowX: "auto" }}>
            <table className="history-table">
              <thead>
                <tr>
                  <th>Metric</th>
                  <th>First: <code>{compareResult.first?.filename}</code></th>
                  <th>Second: <code>{compareResult.second?.filename}</code></th>
                  <th>Δ Delta</th>
                  <th>% Change</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(compareResult.comparison || {}).map(([key, val]) => (
                  <tr key={key} className="history-row">
                    <td><strong>{key.replace(/_/g, " ")}</strong></td>
                    <td>{typeof val.first === "number" ? val.first.toFixed(4) : "—"}</td>
                    <td>{typeof val.second === "number" ? val.second.toFixed(4) : "—"}</td>
                    <td className={deltaCls(val.delta)}>
                      {val.delta !== null ? (val.delta > 0 ? "+" : "") + val.delta : "—"}
                    </td>
                    <td className={deltaCls(val.pct_change)}>
                      {val.pct_change !== null ? (val.pct_change > 0 ? "+" : "") + val.pct_change + "%" : "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div style={{ display: "flex", gap: "2rem", marginTop: "1rem", padding: "0 0.5rem" }}>
            <div>
              <span className="field-label">First recorded</span>
              <strong style={{ display: "block" }}>{formatDate(compareResult.first?.analysis_timestamp)}</strong>
              <span style={{ color: "var(--text-muted)" }}>{compareResult.first?.project_name}</span>
            </div>
            <div>
              <span className="field-label">Second recorded</span>
              <strong style={{ display: "block" }}>{formatDate(compareResult.second?.analysis_timestamp)}</strong>
              <span style={{ color: "var(--text-muted)" }}>{compareResult.second?.project_name}</span>
            </div>
          </div>
        </div>
      )}
      {compareResult?.error && (
        <div className="scorecard-alert alert-critical" role="alert">
          <span className="alert-icon">⚠</span>
          <div className="alert-body"><p>{compareResult.error}</p></div>
        </div>
      )}

      {/* RESULTS TABLE */}
      <div className="history-meta-row">
        <span className="history-record-count">
          {loading ? "Loading…" : `${records.length} record${records.length !== 1 ? "s" : ""} found`}
        </span>
        <span style={{ color: "var(--text-muted)", fontSize: "0.78rem" }}>
          Historical values — not recalculated
        </span>
      </div>

      {loading ? (
        <div className="history-loading-state">
          <div className="spinner-ring" />
          <p>Loading history…</p>
        </div>
      ) : error ? (
        <div className="scorecard-alert alert-critical" role="alert">
          <span className="alert-icon">⚠</span>
          <div className="alert-body"><p>{error}</p></div>
        </div>
      ) : records.length === 0 ? (
        <div className="empty-state-large-panel">
          <div className="empty-state-icon-large">📋</div>
          <h2>No Analysis Records Found</h2>
          <p>Run an analysis and save it to a project to see history here.</p>
        </div>
      ) : (
        <div className="history-table-wrapper">
          <table className="history-table" aria-label="Analysis history">
            <thead>
              <tr>
                {compareMode && <th>Select</th>}
                <th>Filename</th>
                <th>Project</th>
                <th>Language</th>
                <th>Date</th>
                <th>AI Prob</th>
                <th>Hybrid Risk</th>
                <th>Risk Level</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {records.map(r => (
                <React.Fragment key={r.analysis_id}>
                  <tr
                    className={`history-row ${selectedRecord?.analysis_id === r.analysis_id ? "row-selected" : ""} ${compareMode && compareIds.includes(r.analysis_id) ? "row-compare-selected" : ""}`}
                    onClick={() => !compareMode && loadDetail(r.analysis_id)}
                    style={{ cursor: compareMode ? "default" : "pointer" }}
                  >
                    {compareMode && (
                      <td onClick={e => e.stopPropagation()}>
                        <input
                          type="checkbox"
                          checked={compareIds.includes(r.analysis_id)}
                          onChange={() => toggleCompare(r.analysis_id)}
                          aria-label={`Select ${r.filename} for comparison`}
                        />
                      </td>
                    )}
                    <td><code>{r.filename}</code></td>
                    <td>{r.project_name || "—"}</td>
                    <td>{r.programming_language}</td>
                    <td>{formatDate(r.analysis_timestamp)}</td>
                    <td>{(r.ai_defect_probability * 100).toFixed(1)}%</td>
                    <td>{(r.hybrid_risk * 100).toFixed(1)}%</td>
                    <td><RiskBadge level={r.final_risk_level} /></td>
                    <td>
                      <span className="app-sidebar-badge neutral" style={{ fontSize: "0.65rem" }}>
                        {r.analysis_status}
                      </span>
                    </td>
                  </tr>
                  {!compareMode && selectedRecord?.analysis_id === r.analysis_id && (
                    <tr>
                      <td colSpan={8} style={{ padding: 0 }}>
                        <div className="project-detail-panel">
                          <div style={{ padding: "1rem 1.5rem" }}>
                            <div className="audit-executive-grid" style={{ gridTemplateColumns: "repeat(4, 1fr)", gap: "0.75rem" }}>
                              <div className="executive-card">
                                <span className="executive-label">LOC</span>
                                <strong className="executive-value">{selectedRecord.loc ?? "—"}</strong>
                              </div>
                              <div className="executive-card">
                                <span className="executive-label">Cyclomatic Complexity</span>
                                <strong className="executive-value">{selectedRecord.cyclomatic_complexity ?? "—"}</strong>
                              </div>
                              <div className="executive-card">
                                <span className="executive-label">Branch Count</span>
                                <strong className="executive-value">{selectedRecord.branch_count ?? "—"}</strong>
                              </div>
                              <div className="executive-card">
                                <span className="executive-label">Structural Risk</span>
                                <strong className="executive-value">{(selectedRecord.structural_risk * 100).toFixed(1)}%</strong>
                              </div>
                            </div>
                            <p style={{ marginTop: "0.5rem", fontSize: "0.75rem", color: "var(--text-muted)" }}>
                              Analysis ID: <code>{selectedRecord.analysis_id}</code> •
                              Model version: {selectedRecord.model_version} •
                              File hash: <code>{selectedRecord.file_hash || "not recorded"}</code>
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
