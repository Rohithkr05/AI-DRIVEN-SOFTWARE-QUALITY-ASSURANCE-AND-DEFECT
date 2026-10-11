import React, { useState, useEffect, useCallback, useRef } from "react";

const API = "http://127.0.0.1:8000";

function formatDate(isoStr) {
  if (!isoStr) return "—";
  try { return new Date(isoStr).toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" }); }
  catch { return isoStr; }
}

function MiniChart({ data, valueKey, color, label, asPercent }) {
  const canvasRef = useRef(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas || !data || data.length === 0) return;
    const ctx = canvas.getContext("2d");
    const w = canvas.width;
    const h = canvas.height;
    const values = data.map(d => parseFloat(d[valueKey]) || 0);
    const min = Math.min(...values);
    const max = Math.max(...values);
    const range = max - min || 1;

    ctx.clearRect(0, 0, w, h);

    // Draw area fill
    const gradient = ctx.createLinearGradient(0, 0, 0, h);
    gradient.addColorStop(0, color + "55");
    gradient.addColorStop(1, color + "00");

    ctx.beginPath();
    ctx.moveTo(0, h);
    values.forEach((v, i) => {
      const x = (i / (values.length - 1 || 1)) * w;
      const y = h - ((v - min) / range) * (h - 8) - 4;
      if (i === 0) ctx.lineTo(x, y);
      else ctx.lineTo(x, y);
    });
    ctx.lineTo(w, h);
    ctx.closePath();
    ctx.fillStyle = gradient;
    ctx.fill();

    // Draw line
    ctx.beginPath();
    ctx.strokeStyle = color;
    ctx.lineWidth = 2;
    ctx.lineJoin = "round";
    values.forEach((v, i) => {
      const x = (i / (values.length - 1 || 1)) * w;
      const y = h - ((v - min) / range) * (h - 8) - 4;
      if (i === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    });
    ctx.stroke();

    // Draw last point dot
    if (values.length > 0) {
      const lv = values[values.length - 1];
      const lx = w;
      const ly = h - ((lv - min) / range) * (h - 8) - 4;
      ctx.beginPath();
      ctx.arc(lx - 1, ly, 4, 0, Math.PI * 2);
      ctx.fillStyle = color;
      ctx.fill();
    }
  }, [data, valueKey, color]);

  const summary = data && data.length > 0 ? {
    first: parseFloat(data[0][valueKey]) || 0,
    latest: parseFloat(data[data.length - 1][valueKey]) || 0,
  } : null;

  const delta = summary ? summary.latest - summary.first : null;
  const pctChange = summary && summary.first !== 0
    ? ((summary.latest - summary.first) / Math.abs(summary.first) * 100)
    : null;

  return (
    <div className="trend-chart-card">
      <div className="trend-chart-header">
        <span className="trend-chart-label">{label}</span>
        {delta !== null && (
          <span className={`trend-delta ${delta > 0 ? "trend-delta-up" : delta < 0 ? "trend-delta-down" : ""}`}>
            {delta > 0 ? "▲" : delta < 0 ? "▼" : "—"} {asPercent ? (delta * 100).toFixed(1) + "%" : delta.toFixed(2)}
          </span>
        )}
      </div>
      {data && data.length > 0 ? (
        <>
          <canvas ref={canvasRef} width={240} height={80} style={{ width: "100%", height: "80px" }} aria-label={`${label} trend chart`} />
          <div className="trend-summary-row">
            <div>
              <span className="field-label">First</span>
              <strong>{summary ? (asPercent ? (summary.first * 100).toFixed(1) + "%" : summary.first.toFixed(2)) : "—"}</strong>
            </div>
            <div>
              <span className="field-label">Latest</span>
              <strong>{summary ? (asPercent ? (summary.latest * 100).toFixed(1) + "%" : summary.latest.toFixed(2)) : "—"}</strong>
            </div>
            <div>
              <span className="field-label">% Change</span>
              <strong className={pctChange !== null && pctChange > 0 ? "positive" : pctChange !== null && pctChange < 0 ? "negative" : ""}>
                {pctChange !== null ? (pctChange > 0 ? "+" : "") + pctChange.toFixed(1) + "%" : "N/A"}
              </strong>
            </div>
            <div>
              <span className="field-label">Points</span>
              <strong>{data.length}</strong>
            </div>
          </div>
        </>
      ) : (
        <div style={{ textAlign: "center", padding: "2rem 0", color: "var(--text-muted)" }}>
          No data for selected filters
        </div>
      )}
    </div>
  );
}

function RiskTimeline({ data }) {
  if (!data || data.length === 0) return (
    <div className="trend-chart-card">
      <div className="trend-chart-header"><span className="trend-chart-label">Final Risk Level Over Time</span></div>
      <div style={{ textAlign: "center", padding: "2rem 0", color: "var(--text-muted)" }}>No data</div>
    </div>
  );

  const riskMap = { LOW: 1, MEDIUM: 2, HIGH: 3 };
  const colorMap = { HIGH: "#ef4444", MEDIUM: "#f59e0b", LOW: "#22c55e" };

  return (
    <div className="trend-chart-card">
      <div className="trend-chart-header"><span className="trend-chart-label">Final Risk Level Over Time</span></div>
      <div style={{ display: "flex", gap: "0.35rem", flexWrap: "wrap", padding: "0.75rem 0" }}>
        {data.map((d, i) => (
          <div key={i} style={{ textAlign: "center", minWidth: "48px" }}>
            <div style={{
              width: "14px", height: "14px", borderRadius: "50%",
              background: colorMap[d.final_risk_level?.toUpperCase()] || "#888",
              margin: "0 auto 2px",
            }} title={d.final_risk_level} />
            <span style={{ fontSize: "0.55rem", color: "var(--text-muted)" }}>
              {formatDate(d.analysis_timestamp)}
            </span>
          </div>
        ))}
      </div>
      <div style={{ display: "flex", gap: "1rem", fontSize: "0.72rem", color: "var(--text-muted)" }}>
        {[["HIGH", "#ef4444"], ["MEDIUM", "#f59e0b"], ["LOW", "#22c55e"]].map(([label, color]) => (
          <span key={label} style={{ display: "flex", alignItems: "center", gap: "0.3rem" }}>
            <span style={{ width: "8px", height: "8px", borderRadius: "50%", background: color, display: "inline-block" }} />
            {label}
          </span>
        ))}
      </div>
    </div>
  );
}

export default function ProjectIntelligencePage() {
  const [projects, setProjects] = useState([]);
  const [files, setFiles] = useState([]);
  const [selectedProject, setSelectedProject] = useState("default-project");
  const [selectedFile, setSelectedFile] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [trendData, setTrendData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const fetchProjects = useCallback(async () => {
    try {
      const res = await fetch(`${API}/projects`);
      const data = await res.json();
      setProjects(data.projects || []);
    } catch { /* ignore */ }
  }, []);

  const fetchAnalyses = useCallback(async () => {
    if (!selectedProject) return;
    try {
      const res = await fetch(`${API}/history/analyses?project_id=${selectedProject}&limit=500`);
      const data = await res.json();
      const unique = [...new Set((data.analyses || []).map(a => a.filename))];
      setFiles(unique);
    } catch { /* ignore */ }
  }, [selectedProject]);

  const fetchTrends = useCallback(async () => {
    if (!selectedProject) return;
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams();
      if (selectedFile) params.set("filename", selectedFile);
      if (dateFrom) params.set("date_from", dateFrom);
      if (dateTo) params.set("date_to", dateTo);
      const res = await fetch(`${API}/history/trends/${selectedProject}?${params}`);
      if (!res.ok) throw new Error(`Server error ${res.status}`);
      const data = await res.json();
      setTrendData(data);
    } catch (err) {
      setError("Could not load trend data.");
    } finally {
      setLoading(false);
    }
  }, [selectedProject, selectedFile, dateFrom, dateTo]);

  useEffect(() => { fetchProjects(); }, [fetchProjects]);

  useEffect(() => {
    setSelectedFile("");
    fetchAnalyses();
  }, [selectedProject, fetchAnalyses]);

  useEffect(() => { fetchTrends(); }, [fetchTrends]);

  const dp = trendData?.data_points || [];
  const summary = trendData?.summary || null;

  const charts = [
    { key: "ai_defect_probability", label: "AI Defect Probability", color: "#ef4444", asPercent: true },
    { key: "structural_risk", label: "Structural Risk", color: "#f59e0b", asPercent: true },
    { key: "hybrid_risk", label: "Hybrid Risk Score", color: "#8b5cf6", asPercent: true },
    { key: "cyclomatic_complexity", label: "Cyclomatic Complexity", color: "#3b82f6", asPercent: false },
    { key: "branch_count", label: "Branch Count", color: "#06b6d4", asPercent: false },
  ];

  return (
    <div className="page-container" id="project-intelligence-page">
      <div className="page-header-box">
        <div className="header-left">
          <div className="page-eyebrow">PHASE 7: HISTORICAL ANALYSIS</div>
          <h2 className="page-main-title">Project Intelligence</h2>
          <p className="page-subtext">
            Interactive quality trend charts built from recorded analysis history.
            Only real recorded data is displayed — no interpolation or fabrication.
          </p>
        </div>
      </div>

      {/* FILTERS */}
      <div className="history-filters-row">
        <select
          className="history-filter-select"
          value={selectedProject}
          onChange={e => setSelectedProject(e.target.value)}
          aria-label="Select project"
        >
          {projects.map(p => (
            <option key={p.project_id} value={p.project_id}>{p.project_name}</option>
          ))}
        </select>
        <select
          className="history-filter-select"
          value={selectedFile}
          onChange={e => setSelectedFile(e.target.value)}
          aria-label="Filter by file"
        >
          <option value="">All Files</option>
          {files.map(f => <option key={f} value={f}>{f}</option>)}
        </select>
        <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
          <label className="field-label" style={{ margin: 0 }}>From:</label>
          <input
            type="date"
            className="history-filter-select"
            value={dateFrom}
            onChange={e => setDateFrom(e.target.value)}
            aria-label="Date from"
          />
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
          <label className="field-label" style={{ margin: 0 }}>To:</label>
          <input
            type="date"
            className="history-filter-select"
            value={dateTo}
            onChange={e => setDateTo(e.target.value)}
            aria-label="Date to"
          />
        </div>
        <button
          className="secondary-cta-btn"
          onClick={() => { setSelectedFile(""); setDateFrom(""); setDateTo(""); }}
          style={{ padding: "0.45rem 0.9rem", fontSize: "0.8rem" }}
        >
          Clear
        </button>
      </div>

      {loading ? (
        <div className="history-loading-state">
          <div className="spinner-ring" />
          <p>Loading trends…</p>
        </div>
      ) : error ? (
        <div className="scorecard-alert alert-critical" role="alert">
          <span className="alert-icon">⚠</span>
          <div className="alert-body"><p>{error}</p></div>
        </div>
      ) : dp.length === 0 ? (
        <div className="empty-state-large-panel">
          <div className="empty-state-icon-large">📈</div>
          <h2>No Trend Data Available</h2>
          <p>
            Run analyses and save them to this project to see quality trends over time.
            <br />Trend data is built entirely from real recorded analysis history.
          </p>
        </div>
      ) : (
        <>
          <div className="history-meta-row">
            <span className="history-record-count">{dp.length} recorded data point{dp.length !== 1 ? "s" : ""}</span>
            <span style={{ color: "var(--text-muted)", fontSize: "0.78rem" }}>
              {formatDate(dp[0]?.analysis_timestamp)} → {formatDate(dp[dp.length - 1]?.analysis_timestamp)}
            </span>
          </div>

          {/* TREND CHARTS GRID */}
          <div className="trend-charts-grid">
            {charts.map(c => (
              <MiniChart
                key={c.key}
                data={dp}
                valueKey={c.key}
                color={c.color}
                label={c.label}
                asPercent={c.asPercent}
              />
            ))}
            <RiskTimeline data={dp} />
          </div>

          {/* SUMMARY TABLE */}
          {summary && (
            <div className="panel" style={{ marginTop: "1.5rem" }}>
              <div className="panel-title"><h3>Metric Summary</h3></div>
              <div style={{ overflowX: "auto" }}>
                <table className="history-table">
                  <thead>
                    <tr>
                      <th>Metric</th>
                      <th>First Recorded</th>
                      <th>Latest Recorded</th>
                      <th>Absolute Change</th>
                      <th>% Change</th>
                      <th>Data Points</th>
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(summary).map(([key, s]) => (
                      <tr key={key} className="history-row">
                        <td><strong>{key.replace(/_/g, " ")}</strong></td>
                        <td>{typeof s.first === "number" ? s.first.toFixed(4) : "—"}</td>
                        <td>{typeof s.latest === "number" ? s.latest.toFixed(4) : "—"}</td>
                        <td className={s.delta > 0 ? "positive" : s.delta < 0 ? "negative" : ""}>
                          {s.delta !== null ? (s.delta > 0 ? "+" : "") + s.delta : "—"}
                        </td>
                        <td className={s.pct_change > 0 ? "positive" : s.pct_change < 0 ? "negative" : ""}>
                          {s.pct_change !== null ? (s.pct_change > 0 ? "+" : "") + s.pct_change + "%" : "N/A"}
                        </td>
                        <td>{s.count}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
