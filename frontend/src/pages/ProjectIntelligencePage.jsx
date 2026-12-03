import React, { useState, useEffect, useCallback, useMemo } from "react";

const API = "http://127.0.0.1:8000";

function formatDate(isoStr) {
  if (!isoStr) return "—";
  try { return new Date(isoStr).toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" }); }
  catch { return isoStr; }
}

function downsampleData(data, maxPoints = 72) {
  if (!data || data.length <= maxPoints) return data || [];
  const sampled = [];
  const step = (data.length - 1) / (maxPoints - 1);
  for (let i = 0; i < maxPoints; i++) {
    const idx = Math.min(Math.round(i * step), data.length - 1);
    sampled.push(data[idx]);
  }
  return sampled;
}

function buildSmoothSvgPath(points) {
  if (points.length === 0) return "";
  if (points.length === 1) return `M ${points[0].x} ${points[0].y}`;
  let d = `M ${points[0].x.toFixed(2)} ${points[0].y.toFixed(2)}`;
  for (let i = 0; i < points.length - 1; i++) {
    const p0 = points[i];
    const p1 = points[i + 1];
    const midX = (p0.x + p1.x) / 2;
    d += ` C ${midX.toFixed(2)} ${p0.y.toFixed(2)}, ${midX.toFixed(2)} ${p1.y.toFixed(2)}, ${p1.x.toFixed(2)} ${p1.y.toFixed(2)}`;
  }
  return d;
}

function formatMetricVal(val, asPercent) {
  if (val === null || val === undefined || Number.isNaN(val)) return "—";
  return asPercent ? `${(val * 100).toFixed(1)}%` : val.toFixed(2);
}

function MiniChart({ data, valueKey, color, label, asPercent }) {
  const [hoverIdx, setHoverIdx] = useState(null);
  const gradId = useMemo(
    () => `grad-${valueKey.replace(/[^a-z0-9]/gi, "")}`,
    [valueKey]
  );

  const sampled = useMemo(() => downsampleData(data, 72), [data]);

  const chartModel = useMemo(() => {
    if (!sampled || sampled.length === 0) return null;
    const W = 360;
    const H = 128;
    const padX = 8;
    const padTop = 12;
    const padBottom = 14;
    const plotH = H - padTop - padBottom;
    const plotW = W - padX * 2;

    const values = sampled.map((d) => parseFloat(d[valueKey]) || 0);
    const min = Math.min(...values);
    const max = Math.max(...values);
    const range = max - min || 1;

    const points = values.map((v, i) => {
      const x =
        sampled.length === 1
          ? padX + plotW / 2
          : padX + (i / (sampled.length - 1)) * plotW;
      const y = padTop + plotH - ((v - min) / range) * plotH;
      return { x, y, v, raw: sampled[i] };
    });

    const linePath = buildSmoothSvgPath(points);
    const areaPath = `${linePath} L ${points[points.length - 1].x.toFixed(2)} ${(H - padBottom).toFixed(2)} L ${points[0].x.toFixed(2)} ${(H - padBottom).toFixed(2)} Z`;

    return { W, H, padX, padTop, padBottom, plotH, min, max, points, linePath, areaPath };
  }, [sampled, valueKey]);

  const summary = data && data.length > 0 ? {
    first: parseFloat(data[0][valueKey]) || 0,
    latest: parseFloat(data[data.length - 1][valueKey]) || 0,
  } : null;

  const delta = summary ? summary.latest - summary.first : null;
  const pctChange = summary && summary.first !== 0
    ? ((summary.latest - summary.first) / Math.abs(summary.first) * 100)
    : null;

  const activePoint =
    chartModel && hoverIdx !== null && chartModel.points[hoverIdx]
      ? chartModel.points[hoverIdx]
      : null;

  const handleMouseMove = (e) => {
    if (!chartModel || chartModel.points.length === 0) return;
    const rect = e.currentTarget.getBoundingClientRect();
    const relX = Math.max(0, Math.min(1, (e.clientX - rect.left) / Math.max(rect.width, 1)));
    const idx = Math.round(relX * (chartModel.points.length - 1));
    setHoverIdx(idx);
  };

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
      {chartModel ? (
        <>
          <div
            className="trend-chart-svg-wrap"
            onMouseMove={handleMouseMove}
            onMouseLeave={() => setHoverIdx(null)}
          >
            <div className="trend-y-labels" aria-hidden="true">
              <span>{formatMetricVal(chartModel.max, asPercent)}</span>
              <span>{formatMetricVal((chartModel.max + chartModel.min) / 2, asPercent)}</span>
              <span>{formatMetricVal(chartModel.min, asPercent)}</span>
            </div>

            <svg
              viewBox={`0 0 ${chartModel.W} ${chartModel.H}`}
              className="trend-chart-svg"
              role="img"
              aria-label={`${label} trend chart`}
            >
              <defs>
                <linearGradient id={gradId} x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor={color} stopOpacity="0.34" />
                  <stop offset="75%" stopColor={color} stopOpacity="0.06" />
                  <stop offset="100%" stopColor={color} stopOpacity="0" />
                </linearGradient>
              </defs>

              {[0, 0.5, 1].map((frac) => {
                const gy = chartModel.padTop + chartModel.plotH * frac;
                return (
                  <line
                    key={frac}
                    x1={chartModel.padX}
                    y1={gy}
                    x2={chartModel.W - chartModel.padX}
                    y2={gy}
                    className="trend-grid-line"
                  />
                );
              })}

              <path d={chartModel.areaPath} fill={`url(#${gradId})`} />
              <path
                d={chartModel.linePath}
                fill="none"
                stroke={color}
                strokeWidth="2.25"
                strokeLinecap="round"
                strokeLinejoin="round"
              />

              {activePoint ? (
                <>
                  <line
                    x1={activePoint.x}
                    y1={chartModel.padTop}
                    x2={activePoint.x}
                    y2={chartModel.H - chartModel.padBottom}
                    className="trend-crosshair"
                  />
                  <circle cx={activePoint.x} cy={activePoint.y} r="7" fill={color} fillOpacity="0.22" />
                  <circle cx={activePoint.x} cy={activePoint.y} r="4" fill={color} stroke="#ffffff" strokeWidth="1.5" />
                </>
              ) : (
                (() => {
                  const last = chartModel.points[chartModel.points.length - 1];
                  return (
                    <>
                      <circle cx={last.x} cy={last.y} r="6.5" fill={color} fillOpacity="0.22" />
                      <circle cx={last.x} cy={last.y} r="3.5" fill={color} stroke="#ffffff" strokeWidth="1.5" />
                    </>
                  );
                })()
              )}
            </svg>

            {activePoint && (
              <div
                className="trend-tooltip"
                style={{
                  left: `${Math.min(82, Math.max(18, (activePoint.x / chartModel.W) * 100))}%`,
                }}
              >
                <div className="trend-tooltip-val" style={{ color }}>
                  {formatMetricVal(activePoint.v, asPercent)}
                </div>
                <div className="trend-tooltip-meta">
                  {activePoint.raw?.filename ? `${activePoint.raw.filename} · ` : ""}
                  {formatDate(activePoint.raw?.analysis_timestamp)}
                </div>
              </div>
            )}
          </div>

          <div className="trend-summary-row">
            <div>
              <span className="field-label">First</span>
              <strong>{summary ? formatMetricVal(summary.first, asPercent) : "—"}</strong>
            </div>
            <div>
              <span className="field-label">Latest</span>
              <strong>{summary ? formatMetricVal(summary.latest, asPercent) : "—"}</strong>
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
  const [hoveredBar, setHoveredBar] = useState(null);

  if (!data || data.length === 0) return (
    <div className="trend-chart-card">
      <div className="trend-chart-header"><span className="trend-chart-label">Final Risk Level Over Time</span></div>
      <div style={{ textAlign: "center", padding: "2rem 0", color: "var(--text-muted)" }}>No data</div>
    </div>
  );

  const colorMap = { HIGH: "#ef4444", MEDIUM: "#f59e0b", LOW: "#22c55e" };
  const heightMap = { HIGH: "100%", MEDIUM: "64%", LOW: "34%" };

  const counts = data.reduce(
    (acc, d) => {
      const lvl = (d.final_risk_level || "LOW").toUpperCase();
      if (lvl === "HIGH") acc.HIGH += 1;
      else if (lvl === "MEDIUM") acc.MEDIUM += 1;
      else acc.LOW += 1;
      return acc;
    },
    { HIGH: 0, MEDIUM: 0, LOW: 0 }
  );

  const total = data.length;
  const highPct = ((counts.HIGH / total) * 100).toFixed(1);
  const medPct = ((counts.MEDIUM / total) * 100).toFixed(1);
  const lowPct = ((counts.LOW / total) * 100).toFixed(1);
  const recentSample = downsampleData(data, 44);

  return (
    <div className="trend-chart-card">
      <div className="trend-chart-header">
        <span className="trend-chart-label">Final Risk Level Over Time</span>
        <span className="trend-delta" style={{ color: "var(--text-secondary)", background: "rgba(148,163,184,0.12)" }}>
          {total} runs
        </span>
      </div>

      {/* Proportional Risk Distribution Bar */}
      <div className="risk-dist-stack" aria-label="Risk distribution">
        {counts.HIGH > 0 && <div style={{ width: `${highPct}%`, background: "#ef4444" }} title={`HIGH: ${counts.HIGH} (${highPct}%)`} />}
        {counts.MEDIUM > 0 && <div style={{ width: `${medPct}%`, background: "#f59e0b" }} title={`MEDIUM: ${counts.MEDIUM} (${medPct}%)`} />}
        {counts.LOW > 0 && <div style={{ width: `${lowPct}%`, background: "#22c55e" }} title={`LOW: ${counts.LOW} (${lowPct}%)`} />}
      </div>

      {/* Interactive Sampled Timeline Strip */}
      <div className="risk-timeline-strip-wrap">
        <div className="risk-timeline-bars">
          {recentSample.map((d, i) => {
            const lvl = (d.final_risk_level || "LOW").toUpperCase();
            const bg = colorMap[lvl] || "#64748b";
            return (
              <div
                key={i}
                className={`risk-bar-item ${hoveredBar === i ? "is-active" : ""}`}
                style={{ height: heightMap[lvl] || "34%", background: bg }}
                onMouseEnter={() => setHoveredBar(i)}
                onMouseLeave={() => setHoveredBar(null)}
                aria-label={`${lvl} on ${formatDate(d.analysis_timestamp)}`}
              />
            );
          })}
        </div>

        {hoveredBar !== null && recentSample[hoveredBar] && (
          <div className="trend-tooltip" style={{ left: "50%" }}>
            <div
              className="trend-tooltip-val"
              style={{ color: colorMap[(recentSample[hoveredBar].final_risk_level || "LOW").toUpperCase()] || "#94a3b8" }}
            >
              {(recentSample[hoveredBar].final_risk_level || "LOW").toUpperCase()} RISK
            </div>
            <div className="trend-tooltip-meta">
              {recentSample[hoveredBar].filename ? `${recentSample[hoveredBar].filename} · ` : ""}
              {formatDate(recentSample[hoveredBar].analysis_timestamp)}
            </div>
          </div>
        )}
      </div>

      <div className="trend-summary-row">
        <div>
          <span className="field-label" style={{ color: "#ef4444" }}>High</span>
          <strong>{counts.HIGH} ({highPct}%)</strong>
        </div>
        <div>
          <span className="field-label" style={{ color: "#f59e0b" }}>Medium</span>
          <strong>{counts.MEDIUM} ({medPct}%)</strong>
        </div>
        <div>
          <span className="field-label" style={{ color: "#22c55e" }}>Low</span>
          <strong>{counts.LOW} ({lowPct}%)</strong>
        </div>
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
