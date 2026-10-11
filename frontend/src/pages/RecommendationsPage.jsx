import React, { useState, useEffect, useMemo, useCallback } from "react";
import { useApp } from "../context/AppContext";
import { Link } from "../router/Router";

const API = "http://127.0.0.1:8000";

// Simplify technical or repetitive titles into plain everyday English
function simplifyRecommendationTitle(rawTitle = "", source = "") {
  if (!rawTitle) return "Quality Recommendation";

  // Strip multiple or repeated prefixes
  let cleaned = rawTitle
    .replace(/(?:Persistent Quality Pattern:\s*)+/gi, "")
    .replace(/(?:Resolve Chronic Recurring Pattern:\s*)+/gi, "")
    .replace(/(?:Resolve:\s*)+/gi, "")
    .replace(/(?:Refactor:\s*)+/gi, "")
    .replace(/(?:Recommendation:\s*)+/gi, "")
    .replace(/(?:Issue:\s*)+/gi, "")
    .trim();

  const isHistorical =
    source === "HISTORICAL_PATTERN" ||
    rawTitle.toLowerCase().includes("persistent") ||
    rawTitle.toLowerCase().includes("recurring") ||
    rawTitle.toLowerCase().includes("appeared before");

  const lower = cleaned.toLowerCase();

  if (isHistorical) {
    if (lower.includes("problem has appeared before") || lower.includes("appeared before")) {
      return cleaned;
    }
    if (lower.includes("branching") || lower.includes("structural complexity") || lower.includes("too complicated")) {
      return "This problem has appeared before: parts of your code are too complicated.";
    }
    if (lower.includes("halstead") || lower.includes("volume") || lower.includes("complex operations")) {
      return "This problem has appeared before: your code contains many complex operations.";
    }
    if (lower.includes("monolithic") || lower.includes("loc") || lower.includes("large file") || lower.includes("file length")) {
      return "This problem has appeared before: your file has grown very large.";
    }
    if (lower.includes("defect") || lower.includes("risk") || lower.includes("bugs")) {
      return "This problem has appeared before: patterns that often cause bugs.";
    }
    if (cleaned.includes(":")) {
      const parts = cleaned.split(":");
      return `This problem has appeared before: ${parts[parts.length - 1].trim().toLowerCase()}`;
    }
    return `This problem has appeared before: ${cleaned.toLowerCase()}`;
  }

  // Exact plain-English conversions for technical phrases
  if (lower.includes("structural complexity") && (lower.includes("branching") || lower.includes("execution paths"))) {
    return "Some parts of your code are too complicated.";
  }
  if (lower.includes("reduce cyclomatic complexity")) {
    return "Make complicated code easier to understand.";
  }
  if (lower.includes("reduce excessive branching")) {
    return "Simplify the many choices your code makes.";
  }
  if (lower.includes("validate input boundaries")) {
    return "Check that users enter valid information.";
  }
  if (lower.includes("increase test coverage")) {
    return "Test more parts of your program.";
  }
  if (lower.includes("enforce static analysis in ci") || lower.includes("static analysis")) {
    return "Automatically check your code whenever you update it.";
  }
  if (lower.includes("moderate halstead") || lower.includes("excessive halstead") || (lower.includes("halstead") && lower.includes("volume"))) {
    return "Your code contains a lot of complex operations.";
  }
  if (lower.includes("high cyclomatic complexity") || lower.includes("cyclomatic complexity")) {
    return "Make complicated code easier to understand.";
  }
  if (lower.includes("monolithic module") || (lower.includes("monolithic") && lower.includes("loc"))) {
    return "Break down this large file into smaller pieces.";
  }
  if (lower.includes("growing module size")) {
    return "Your file is growing large.";
  }
  if (lower.includes("high ai defect") || lower.includes("moderate ai defect") || lower.includes("ai defect likelihood")) {
    return "Our AI spotted patterns similar to common bugs.";
  }
  if (lower.includes("hybrid risk") || lower.includes("composite risk")) {
    return "Some parts of your code are too complicated.";
  }
  if (lower.includes("missing module documentation") || lower.includes("documentation hygiene")) {
    return "Add helpful explanations to your code.";
  }

  return cleaned;
}

// Explain numerical metrics in simple, beginner-friendly language
function explainMetricInPlainEnglish(key, val) {
  const num = typeof val === "number" ? val : parseFloat(val);
  const formattedVal = isNaN(num) ? val : (num % 1 !== 0 ? num.toFixed(2) : num);

  switch (key.toLowerCase()) {
    case "cyclomatic_complexity":
    case "v(g)":
      return `Your code has many different paths it can follow: ${formattedVal}.`;
    case "branch_count":
    case "branchcount":
      return `Your code makes ${formattedVal} decisions through its conditions.`;
    case "loc":
    case "lines_of_code":
      return `Total lines of code written: ${formattedVal}.`;
    case "halstead_volume":
    case "v":
      return `Total code operations and calculations: ${Math.round(num)}.`;
    case "ai_defect_probability":
    case "defect_probability":
      return `Pattern similarity to common bugs: ${(num * 100).toFixed(0)}%.`;
    case "hybrid_score":
      return `Combined code complexity score: ${(num * 100).toFixed(0)} out of 100.`;
    case "nesting_depth":
      return `Conditions nested inside each other: ${formattedVal} levels deep.`;
    case "occurrences":
      return `We found this same problem in ${formattedVal} previous analyses.`;
    default:
      return `${key.replace(/_/g, " ")}: ${formattedVal}`;
  }
}

// Clean concise description without technical title repetition
function formatCleanDescription(rec) {
  const occurrences = getHistoricalOccurrences(rec);
  let desc = rec.problem || rec.description || "";
  if (!desc) return "Follow the suggested action to make your code safer and easier to maintain.";

  if (occurrences && occurrences > 1) {
    return `We found this same problem in ${occurrences} previous analyses. ${desc}`.replace(/\s+/g, " ").trim();
  }

  // Clean redundant title echoes inside quotes or prefixes
  desc = desc
    .replace(/(?:Persistent Quality Pattern:\s*)+/gi, "")
    .replace(/(?:Resolve Chronic Recurring Pattern:\s*)+/gi, "")
    .replace(/(?:Recommendation:\s*)+/gi, "")
    .replace(/(?:Issue:\s*)+/gi, "")
    .replace(/^The issue ['"].*?['"] has recurred \d+ times across historical analyses.*?\.\s*/i, "")
    .trim();

  return desc;
}

// Extract concise plain-English metric evidence summary
function getEvidenceSummary(rec) {
  const parts = [];
  const metrics = rec.evidence?.metric_values || {};
  if (metrics.cyclomatic_complexity !== undefined) parts.push(`Paths: ${metrics.cyclomatic_complexity}`);
  if (metrics.branch_count !== undefined) parts.push(`Conditions: ${metrics.branch_count}`);
  if (metrics.loc !== undefined) parts.push(`${metrics.loc} lines`);
  if (metrics.halstead_volume !== undefined) parts.push(`Operations: ${Math.round(metrics.halstead_volume)}`);
  if (metrics.defect_probability !== undefined) parts.push(`Bug pattern match: ${(metrics.defect_probability * 100).toFixed(0)}%`);

  if (parts.length === 0 && rec.evidence) {
    if (rec.evidence.cyclomatic_complexity) parts.push(`Paths: ${rec.evidence.cyclomatic_complexity}`);
    if (rec.evidence.branch_count) parts.push(`Conditions: ${rec.evidence.branch_count}`);
    if (rec.evidence.loc) parts.push(`${rec.evidence.loc} lines`);
  }

  return parts.slice(0, 3).join(" • ");
}

// Extract historical occurrence count
function getHistoricalOccurrences(rec) {
  if (rec.evidence?.metric_values?.occurrences) {
    return rec.evidence.metric_values.occurrences;
  }
  if (rec.evidence?.occurrences) {
    return rec.evidence.occurrences;
  }
  const text = `${rec.problem || ""} ${rec.description || ""} ${rec.detected_issue || ""}`;
  const match = text.match(/recurred\s+(\d+)\s+times/i) || text.match(/(\d+)x\s+recurring/i);
  if (match) {
    return parseInt(match[1], 10);
  }
  return null;
}

export default function RecommendationsPage() {
  const { analysisData, fileName, language } = useApp();

  // Mode: "current" (from AppContext analysisData) or "project" (from SQLite history)
  const [sourceMode, setSourceMode] = useState("current");
  const [projects, setProjects] = useState([]);
  const [selectedProjectId, setSelectedProjectId] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [successMessage, setSuccessMessage] = useState(null);

  // Recommendations state
  const [recommendations, setRecommendations] = useState([]);
  const [optimizationPlan, setOptimizationPlan] = useState(null);
  const [historicalInsights, setHistoricalInsights] = useState(null);

  // Filter state
  const [priorityFilter, setPriorityFilter] = useState("ALL");
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [searchQuery, setSearchQuery] = useState("");
  const [expandedCardIds, setExpandedCardIds] = useState(new Set());
  const [copiedHintId, setCopiedHintId] = useState(null);

  // ---------------------------------------------------------------------------
  // Load Project List
  // ---------------------------------------------------------------------------
  useEffect(() => {
    fetch(`${API}/projects`)
      .then((res) => (res.ok ? res.json() : Promise.reject("Failed to fetch projects")))
      .then((data) => {
        const list = data.projects || [];
        setProjects(list);
        if (list.length > 0 && !selectedProjectId) {
          setSelectedProjectId(list[0].project_id);
        }
      })
      .catch((err) => {
        console.warn("Could not load projects:", err);
      });
  }, []);

  // ---------------------------------------------------------------------------
  // Generate recommendations from current active analysis in AppContext
  // ---------------------------------------------------------------------------
  const generateFromCurrentAnalysis = useCallback(async () => {
    if (!analysisData) {
      setRecommendations([]);
      setOptimizationPlan(null);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const payload = {
        analysis_data: analysisData,
        project_id: selectedProjectId || "default-project",
        save_to_db: Boolean(selectedProjectId),
      };
      const res = await fetch(`${API}/recommendations/generate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!res.ok) {
        throw new Error(`Failed to generate recommendations: ${res.statusText}`);
      }
      const data = await res.json();
      setRecommendations(data.recommendations || []);
      setOptimizationPlan(data.optimization_plan || null);
      setSuccessMessage("Recommendations synthesized from active code analysis.");
      setTimeout(() => setSuccessMessage(null), 4000);
    } catch (err) {
      setError(err.message || "Failed to generate recommendations");
    } finally {
      setLoading(false);
    }
  }, [analysisData, selectedProjectId]);

  // ---------------------------------------------------------------------------
  // Load saved recommendations from selected project
  // ---------------------------------------------------------------------------
  const loadProjectRecommendations = useCallback(async (projId) => {
    if (!projId) return;
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API}/recommendations/project/${projId}`);
      if (!res.ok) {
        throw new Error(`Failed to fetch project recommendations: ${res.statusText}`);
      }
      const data = await res.json();
      setRecommendations(data.recommendations || []);
      setHistoricalInsights(data.historical_insights || null);
      setOptimizationPlan(data.optimization_plan || null);
    } catch (err) {
      setError(err.message || "Failed to load project recommendations");
    } finally {
      setLoading(false);
    }
  }, []);

  // Sync mode changes
  useEffect(() => {
    if (sourceMode === "current") {
      generateFromCurrentAnalysis();
    } else if (sourceMode === "project" && selectedProjectId) {
      loadProjectRecommendations(selectedProjectId);
    }
  }, [sourceMode, selectedProjectId, generateFromCurrentAnalysis, loadProjectRecommendations]);

  // ---------------------------------------------------------------------------
  // Status update handler
  // ---------------------------------------------------------------------------
  const handleUpdateStatus = async (recId, newStatus) => {
    try {
      const res = await fetch(`${API}/recommendations/${recId}/status`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status: newStatus }),
      });
      if (!res.ok) {
        throw new Error("Status update failed");
      }
      const data = await res.json();
      // Update locally
      setRecommendations((prev) =>
        prev.map((r) => (r.recommendation_id === recId ? { ...r, status: newStatus } : r))
      );
      setSuccessMessage(`Recommendation marked as ${newStatus}`);
      setTimeout(() => setSuccessMessage(null), 3000);
    } catch (err) {
      setError(err.message || "Status update error");
    }
  };

  // Toggle card expansion (cards start in clean medium-sized summary layout by default)
  const toggleExpand = (recId) => {
    setExpandedCardIds((prev) => {
      const next = new Set(prev);
      if (next.has(recId)) next.delete(recId);
      else next.add(recId);
      return next;
    });
  };

  const handleToggleExpandAll = () => {
    if (expandedCardIds.size === filteredRecommendations.length && filteredRecommendations.length > 0) {
      setExpandedCardIds(new Set());
    } else {
      setExpandedCardIds(new Set(filteredRecommendations.map((r) => r.recommendation_id)));
    }
  };

  // Copy refactoring snippet to clipboard
  const handleCopyHint = (recId, hintText) => {
    if (!navigator.clipboard) return;
    navigator.clipboard.writeText(hintText);
    setCopiedHintId(recId);
    setTimeout(() => setCopiedHintId(null), 2500);
  };

  // ---------------------------------------------------------------------------
  // Computed Distributions & Filtering
  // ---------------------------------------------------------------------------
  const counts = useMemo(() => {
    const res = {
      total: recommendations.length,
      critical: 0,
      high: 0,
      medium: 0,
      low: 0,
      pending: 0,
      in_progress: 0,
      completed: 0,
      dismissed: 0,
    };
    recommendations.forEach((r) => {
      const p = (r.priority || "LOW").toLowerCase();
      if (res[p] !== undefined) res[p]++;
      const s = (r.status || "PENDING").toLowerCase();
      if (res[s] !== undefined) res[s]++;
    });
    return res;
  }, [recommendations]);

  const filteredRecommendations = useMemo(() => {
    return recommendations.filter((r) => {
      if (priorityFilter !== "ALL" && r.priority !== priorityFilter) return false;
      if (statusFilter !== "ALL" && r.status !== statusFilter) return false;
      if (searchQuery.trim()) {
        const q = searchQuery.toLowerCase();
        const titleMatch = (r.title || "").toLowerCase().includes(q);
        const descMatch = (r.description || "").toLowerCase().includes(q);
        const issueMatch = (r.detected_issue || "").toLowerCase().includes(q);
        const actionMatch = (r.suggested_action || "").toLowerCase().includes(q);
        if (!titleMatch && !descMatch && !issueMatch && !actionMatch) return false;
      }
      return true;
    });
  }, [recommendations, priorityFilter, statusFilter, searchQuery]);

  return (
    <div className="recommendations-page">
      {/* ── HEADER ── */}
      <div className="page-header">
        <div className="page-header-title-row">
          <div>
            <div className="page-title-badge-wrap">
              <h1 className="page-title">
                <span className="accent-icon">💡</span> Intelligent Quality Recommendations
              </h1>
              {recommendations.length > 0 && (
                <span className="page-total-rec-badge">
                  {recommendations.length} {recommendations.length === 1 ? "Actionable Recommendation" : "Actionable Recommendations"}
                </span>
              )}
            </div>
            <p className="page-subtitle">
              Evidence-based remediation strategies, statistical defect pattern mitigation,
              and structured optimization roadmap.
            </p>
          </div>
          <div className="header-actions">
            <button
              className="btn btn-secondary"
              onClick={() => {
                if (sourceMode === "current") generateFromCurrentAnalysis();
                else loadProjectRecommendations(selectedProjectId);
              }}
              disabled={loading}
              title="Refresh recommendations"
            >
              🔄 Refresh
            </button>
            <Link to="/refactoring" className="btn btn-primary" title="Launch Refactoring Studio">
              🪄 Refactoring Studio
            </Link>
          </div>
        </div>

        {/* Source Mode Toggle & Project Selection */}
        <div className="rec-source-bar">
          <div className="rec-mode-toggle">
            <button
              className={`mode-btn ${sourceMode === "current" ? "active" : ""}`}
              onClick={() => setSourceMode("current")}
            >
              <span>⚡ Active File Analysis</span>
              {fileName && <span className="mode-file-badge">{fileName}</span>}
            </button>
            <button
              className={`mode-btn ${sourceMode === "project" ? "active" : ""}`}
              onClick={() => setSourceMode("project")}
            >
              <span>📁 Project Repository</span>
            </button>
          </div>

          {sourceMode === "project" && (
            <div className="project-select-group">
              <label htmlFor="project-picker">Select Project:</label>
              <select
                id="project-picker"
                className="form-select"
                value={selectedProjectId}
                onChange={(e) => setSelectedProjectId(e.target.value)}
              >
                {projects.map((p) => (
                  <option key={p.project_id} value={p.project_id}>
                    {p.project_name} ({p.project_id.slice(0, 8)})
                  </option>
                ))}
              </select>
            </div>
          )}
        </div>
      </div>

      {/* ── NOTIFICATIONS ── */}
      {error && (
        <div className="alert-banner alert-danger">
          <span>⚠️ {error}</span>
          <button className="banner-close" onClick={() => setError(null)}>✕</button>
        </div>
      )}
      {successMessage && (
        <div className="alert-banner alert-success">
          <span>✓ {successMessage}</span>
        </div>
      )}

      {/* ── ACTIVE FILE NOTICE (When no analysis is present) ── */}
      {sourceMode === "current" && !analysisData && (
        <div className="empty-state-card">
          <div className="empty-state-icon">🔬</div>
          <h3>No Active Code Analysis Available</h3>
          <p>
            Upload and analyze a source file to synthesize automated recommendations,
            or switch to <strong>Project Repository</strong> to inspect persisted historical records.
          </p>
          <Link to="/analyze" className="btn btn-primary">
            Upload Code & Analyze
          </Link>
        </div>
      )}

      {/* ── CLEAN CODE BANNER (When analysis is present but 0 recommendations found) ── */}
      {sourceMode === "current" && analysisData && recommendations.length === 0 && !loading && (
        <div className="clean-code-banner">
          <div className="clean-code-icon">✨</div>
          <div className="clean-code-content">
            <h3>Clean Code Detected — No Actionable Issues Found</h3>
            <p>
              No actionable recommendation was found from the available analysis.
              All software metrics, language-specific static analysis checks, and AI risk models
              indicate that the uploaded code satisfies healthy quality and complexity thresholds.
            </p>
            <div className="clean-code-badges">
              <span className="clean-badge">✓ Low Cyclomatic Complexity</span>
              <span className="clean-badge">✓ Clean Control Flow</span>
              <span className="clean-badge">✓ Low AI Defect Probability</span>
              <span className="clean-badge">✓ Language Best Practices Satisfied</span>
            </div>
          </div>
        </div>
      )}

      {/* ── SECTION A: SUMMARY METRIC CARDS ── */}
      {recommendations.length > 0 && (
        <>
          <div className="rec-summary-grid">
            <div className="rec-stat-card total">
              <div className="rec-stat-label">Total Quality Actions</div>
              <div className="rec-stat-value">{counts.total}</div>
              <div className="rec-stat-sub">Across all priority tiers</div>
            </div>

            <div className="rec-stat-card critical">
              <div className="rec-stat-label">Critical Tier</div>
              <div className="rec-stat-value">{counts.critical}</div>
              <div className="rec-stat-sub">Immediate architecture & defects</div>
            </div>

            <div className="rec-stat-card high">
              <div className="rec-stat-label">High Priority</div>
              <div className="rec-stat-value">{counts.high}</div>
              <div className="rec-stat-sub">Complexity & branch sprawl</div>
            </div>

            <div className="rec-stat-card medium">
              <div className="rec-stat-label">Medium Priority</div>
              <div className="rec-stat-value">{counts.medium}</div>
              <div className="rec-stat-sub">Refactoring & volume</div>
            </div>

            <div className="rec-stat-card low">
              <div className="rec-stat-label">Low / Hygiene</div>
              <div className="rec-stat-value">{counts.low}</div>
              <div className="rec-stat-sub">Docs & maintenance</div>
            </div>
          </div>

          {/* Pure CSS Distribution Bar */}
          <div className="rec-distribution-card">
            <div className="dist-header">
              <span>Risk & Priority Distribution</span>
              <span className="dist-legend">
                <span className="legend-dot dot-critical"></span> Critical ({counts.critical})
                <span className="legend-dot dot-high"></span> High ({counts.high})
                <span className="legend-dot dot-medium"></span> Medium ({counts.medium})
                <span className="legend-dot dot-low"></span> Low ({counts.low})
              </span>
            </div>
            <div className="dist-bar-track">
              {counts.total > 0 && (
                <>
                  <div
                    className="dist-seg seg-critical"
                    style={{ width: `${(counts.critical / counts.total) * 100}%` }}
                    title={`Critical: ${counts.critical}`}
                  />
                  <div
                    className="dist-seg seg-high"
                    style={{ width: `${(counts.high / counts.total) * 100}%` }}
                    title={`High: ${counts.high}`}
                  />
                  <div
                    className="dist-seg seg-medium"
                    style={{ width: `${(counts.medium / counts.total) * 100}%` }}
                    title={`Medium: ${counts.medium}`}
                  />
                  <div
                    className="dist-seg seg-low"
                    style={{ width: `${(counts.low / counts.total) * 100}%` }}
                    title={`Low: ${counts.low}`}
                  />
                </>
              )}
            </div>
          </div>

          {/* ── SECTION D: HISTORICAL INSIGHTS (When available) ── */}
          {historicalInsights && (
            <div className="historical-insights-panel">
              <div className="insights-header">
                <div>
                  <h3>📈 Historical Project Intelligence & Recurrence</h3>
                  <p className="insights-subtitle">
                    Aggregated across past analyses. Completion rate:{" "}
                    <strong>{historicalInsights.completion_rate_pct}%</strong> ({historicalInsights.completed}/{historicalInsights.total_recommendations} resolved)
                  </p>
                </div>
                <div className="completion-badge">
                  {historicalInsights.completion_rate_pct}% Resolved
                </div>
              </div>

              {/* Progress bar */}
              <div className="completion-track">
                <div
                  className="completion-fill"
                  style={{ width: `${historicalInsights.completion_rate_pct}%` }}
                />
              </div>

              {/* Recurring Issues list */}
              {historicalInsights.recurring_issues && historicalInsights.recurring_issues.length > 0 && (
                <div className="recurring-issues-box">
                  <h4>⚠️ Persistent Recurring Technical Debt Patterns</h4>
                  <div className="recurring-tags">
                    {historicalInsights.recurring_issues.map((issue, idx) => (
                      <span key={idx} className="recurring-tag">
                        <strong>{simplifyRecommendationTitle(issue.title, "HISTORICAL_PATTERN")}</strong>
                        <span className="recur-count">{issue.occurrences}x recurring</span>
                      </span>
                    ))}
                  </div>
                </div>
              )}

              <div className="insights-disclaimer">
                ℹ️ <em>{historicalInsights.note}</em>
              </div>
            </div>
          )}

          {/* ── SECTION B: FILTER CONTROLS ── */}
          <div className="rec-filters-bar">
            <div className="filter-pill-group">
              <span className="filter-label">Priority:</span>
              {["ALL", "CRITICAL", "HIGH", "MEDIUM", "LOW"].map((p) => (
                <button
                  key={p}
                  className={`pill-btn ${priorityFilter === p ? "active" : ""} pill-${p.toLowerCase()}`}
                  onClick={() => setPriorityFilter(p)}
                >
                  {p}
                  {p !== "ALL" && (
                    <span className="pill-count">
                      {p === "CRITICAL"
                        ? counts.critical
                        : p === "HIGH"
                        ? counts.high
                        : p === "MEDIUM"
                        ? counts.medium
                        : counts.low}
                    </span>
                  )}
                </button>
              ))}
            </div>

            <div className="filter-pill-group">
              <span className="filter-label">Status:</span>
              {["ALL", "PENDING", "IN_PROGRESS", "COMPLETED", "DISMISSED"].map((s) => (
                <button
                  key={s}
                  className={`pill-btn ${statusFilter === s ? "active" : ""}`}
                  onClick={() => setStatusFilter(s)}
                >
                  {s.replace("_", " ")}
                </button>
              ))}
            </div>

            <div className="rec-search-box">
              <input
                type="text"
                placeholder="Search recommendations..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="search-input"
              />
              {searchQuery && (
                <button className="search-clear" onClick={() => setSearchQuery("")}>✕</button>
              )}
            </div>

            {filteredRecommendations.length > 0 && (
              <div className="filter-pill-group filter-actions-group">
                <button
                  type="button"
                  className="pill-btn expand-all-pill"
                  onClick={handleToggleExpandAll}
                  title={expandedCardIds.size === filteredRecommendations.length ? "Collapse all recommendation details" : "Expand all recommendation details"}
                >
                  {expandedCardIds.size === filteredRecommendations.length ? "▲ Collapse Details" : "▼ Expand All Details"}
                </button>
              </div>
            )}
          </div>

          {/* ── SECTION C: RECOMMENDATION CARDS LIST ── */}
          <div className="recommendations-list">
            {filteredRecommendations.length === 0 ? (
              <div className="empty-filter-state">
                <p>No recommendations match the selected filters.</p>
                <button
                  className="btn btn-secondary"
                  onClick={() => {
                    setPriorityFilter("ALL");
                    setStatusFilter("ALL");
                    setSearchQuery("");
                  }}
                >
                  Reset Filters
                </button>
              </div>
            ) : (
              filteredRecommendations.map((rec, index) => {
                const isExpanded = expandedCardIds.has(rec.recommendation_id);
                const priorityClass = `priority-${(rec.priority || "LOW").toLowerCase()}`;
                const refactorHint = rec.evidence?.refactoring_hint;

                const problem = rec.problem || rec.evidence?.problem || rec.detected_issue;
                const whyItMatters = rec.why_it_matters || rec.evidence?.why_it_matters || rec.description;
                const whatToDo = rec.what_to_do || rec.evidence?.what_to_do || rec.suggested_action;
                const expectedBenefit = rec.expected_benefit || rec.evidence?.expected_benefit;
                const howToVerify = rec.verification_method || rec.how_to_verify || rec.evidence?.how_to_verify;

                const techDetails = rec.evidence?.technical_details || {};
                const techLanguage = techDetails.language || rec.evidence?.language || language || "General";
                const techLocation = techDetails.location || rec.evidence?.location || "File-level";
                const techRule = techDetails.rule || rec.source_of_recommendation;
                const techDetectedIssue = techDetails.detected_issue || rec.detected_issue;
                const techStatic = techDetails.static_analysis || rec.evidence?.static_analysis;

                const rawMetricValues = techDetails.metric_values || {};
                const metricEntries = Object.entries(
                  Object.keys(rawMetricValues).length > 0
                    ? rawMetricValues
                    : Object.fromEntries(
                        Object.entries(rec.evidence || {}).filter(
                          ([k]) =>
                            ![
                              "problem",
                              "why_it_matters",
                              "what_to_do",
                              "expected_benefit",
                              "how_to_verify",
                              "refactoring_hint",
                              "technical_details",
                              "language",
                              "location",
                              "static_analysis",
                              "rule",
                            ].includes(k)
                        )
                      )
                );

                const priorityUpper = (rec.priority || "LOW").toUpperCase();
                const simplifiedTitle = simplifyRecommendationTitle(rec.title, rec.source_of_recommendation || rec.source);
                const cleanDesc = formatCleanDescription(rec);
                const evidenceSnippet = getEvidenceSummary(rec);
                const isHistorical =
                  rec.source_of_recommendation === "HISTORICAL_PATTERN" ||
                  rec.source === "HISTORICAL_PATTERN" ||
                  (rec.title || "").toLowerCase().includes("historical") ||
                  (rec.title || "").toLowerCase().includes("persistent");
                const occurrences = getHistoricalOccurrences(rec);

                return (
                  <div
                    key={rec.recommendation_id}
                    className={`rec-card ${isExpanded ? "is-expanded" : ""} ${rec.status === "COMPLETED" ? "is-completed" : ""} ${rec.status === "DISMISSED" ? "is-dismissed" : ""}`}
                  >
                    {/* Card Header (Minimal, Clean, Professional) */}
                    <div
                      className="rec-card-header"
                      onClick={() => toggleExpand(rec.recommendation_id)}
                      role="button"
                      tabIndex={0}
                      onKeyDown={(e) => {
                        if (e.key === "Enter" || e.key === " ") {
                          e.preventDefault();
                          toggleExpand(rec.recommendation_id);
                        }
                      }}
                      aria-expanded={isExpanded}
                    >
                      {/* Main Row: Title with subtle P-id on left, Single Priority Badge & Details on right */}
                      <div className="rec-card-main-row">
                        <div className="rec-title-group">
                          <span className="rec-p-index">P{index + 1}</span>
                          <h2 className="rec-card-title" title={rec.title}>{simplifiedTitle}</h2>
                        </div>

                        <div className="rec-header-actions">
                          <span className={`priority-badge priority-${priorityUpper.toLowerCase()}`}>
                            {priorityUpper}
                          </span>
                          <button
                            type="button"
                            className="rec-details-btn"
                            aria-label={isExpanded ? "Collapse details" : "Expand details"}
                            onClick={(e) => {
                              e.stopPropagation();
                              toggleExpand(rec.recommendation_id);
                            }}
                          >
                            {isExpanded ? "▲ Less" : "▼ Details"}
                          </button>
                        </div>
                      </div>

                      {/* Secondary Metadata Row: Language, Source, Status, Evidence */}
                      <div className="rec-secondary-row">
                        {techLanguage && (
                          <span className="rec-meta-item">
                            <span className="rec-meta-label">Language:</span> {techLanguage}
                          </span>
                        )}
                        <span className="rec-meta-item">
                          <span className="rec-meta-dot">•</span>
                          {isHistorical ? (
                            <span className="rec-meta-historical">
                              Historical pattern{occurrences ? ` (${occurrences} occurrences)` : ""}
                            </span>
                          ) : rec.source_of_recommendation === "ML_SIGNAL" ? (
                            "ML signal"
                          ) : (
                            "Rule-based"
                          )}
                        </span>
                        {rec.status && (
                          <span className="rec-meta-item">
                            <span className="rec-meta-dot">•</span>
                            <span className="rec-meta-status">{rec.status.replace("_", " ").toLowerCase()}</span>
                          </span>
                        )}
                        {evidenceSnippet && (
                          <span className="rec-meta-item rec-meta-evidence">
                            <span className="rec-meta-dot">•</span> {evidenceSnippet}
                          </span>
                        )}
                      </div>

                      {/* Short Description (2-3 readable lines, no title duplication) */}
                      <p className="rec-card-desc">{cleanDesc}</p>
                    </div>

                    {/* Card Body (Expandable Details) */}
                    {isExpanded && (
                      <div className="rec-card-body">
                        {/* 5 Distinct Sections with Generous Spacing */}
                        <div className="beginner-guide-grid">
                          <div className="guide-item guide-problem">
                            <div className="guide-header">
                              <span className="guide-icon">❓</span>
                              <strong>What is the problem?</strong>
                            </div>
                            <p className="guide-text">{problem}</p>
                          </div>

                          <div className="guide-item guide-why">
                            <div className="guide-header">
                              <span className="guide-icon">⚠️</span>
                              <strong>Why should you fix it?</strong>
                            </div>
                            <p className="guide-text">{whyItMatters}</p>
                          </div>

                          <div className="guide-item guide-action">
                            <div className="guide-header">
                              <span className="guide-icon">🛠️</span>
                              <strong>What should you do?</strong>
                            </div>
                            <p className="guide-text">{whatToDo}</p>
                          </div>

                          <div className="guide-item guide-benefit">
                            <div className="guide-header">
                              <span className="guide-icon">🎯</span>
                              <strong>Expected benefit</strong>
                            </div>
                            <p className="guide-text">{expectedBenefit}</p>
                          </div>

                          <div className="guide-item guide-verify">
                            <div className="guide-header">
                              <span className="guide-icon">🧪</span>
                              <strong>How to verify the improvement</strong>
                            </div>
                            <p className="guide-text">{howToVerify}</p>
                          </div>
                        </div>

                        {/* Collapsible Language-Aware Technical Details */}
                        <details className="technical-details-accordion">
                          <summary className="technical-details-summary">
                            <div className="summary-title">
                              <span className="gear-icon">⚙️</span>
                              <span className="summary-title-text">Technical Details & Metrics</span>
                              {techLanguage && <span className="summary-lang-pill">{techLanguage}</span>}
                            </div>
                            <span className="summary-hint">Click to inspect code location, rule & metrics ▼</span>
                          </summary>
                          <div className="technical-details-body">
                            <div className="tech-details-grid">
                              <div className="tech-item">
                                <span className="tech-label">Programming Language</span>
                                <span className="tech-value tech-badge-lang">{techLanguage}</span>
                              </div>
                              <div className="tech-item">
                                <span className="tech-label">Code Location</span>
                                <span className="tech-value code-font">{techLocation}</span>
                              </div>
                              <div className="tech-item">
                                <span className="tech-label">Detection Rule / Check</span>
                                <span className="tech-value">{techRule}</span>
                              </div>
                              <div className="tech-item tech-item-full">
                                <span className="tech-label">Detected Issue</span>
                                <span className="tech-value">{techDetectedIssue}</span>
                              </div>
                              {techStatic && (
                                <div className="tech-item tech-item-full">
                                  <span className="tech-label">Static Analysis Output</span>
                                  <pre className="tech-static-code">{techStatic}</pre>
                                </div>
                              )}
                            </div>

                            {/* Raw metric values if present */}
                            {metricEntries.length > 0 && (
                              <div className="tech-metrics-section">
                                <span className="tech-metrics-heading">Actual Metric Values</span>
                                <div className="tech-metrics-chips">
                                  {metricEntries.map(([key, val]) => (
                                    <span key={key} className="tech-metric-chip">
                                      <span className="tech-metric-key">{key.replace(/_/g, " ")}:</span>
                                      <span className="tech-metric-val">
                                        {typeof val === "number" ? (val % 1 !== 0 ? val.toFixed(2) : val) : String(val)}
                                      </span>
                                    </span>
                                  ))}
                                </div>
                              </div>
                            )}
                          </div>
                        </details>

                        {/* Inline Refactoring Hint Preview Box */}
                        {refactorHint && (
                          <div className="refactoring-preview-box">
                            <div className="refactoring-preview-header">
                              <span className="preview-tag">🪄 Inline Refactoring Hint Preview</span>
                              <div className="preview-actions">
                                <button
                                  type="button"
                                  className="hint-copy-btn"
                                  onClick={() => handleCopyHint(rec.recommendation_id, refactorHint)}
                                >
                                  {copiedHintId === rec.recommendation_id ? "✓ Copied!" : "📋 Copy Snippet"}
                                </button>
                              </div>
                            </div>
                            <pre className="refactoring-code-block">
                              <code>{refactorHint}</code>
                            </pre>
                          </div>
                        )}

                        {/* Card Footer: Status Action Buttons */}
                        <div className="rec-card-footer">
                          <div className="status-button-group">
                            <span className="footer-label">Action Status:</span>
                            <button
                              type="button"
                              className={`status-btn ${rec.status === "PENDING" ? "active" : ""}`}
                              onClick={() => handleUpdateStatus(rec.recommendation_id, "PENDING")}
                            >
                              ⏳ Pending
                            </button>
                            <button
                              type="button"
                              className={`status-btn ${rec.status === "IN_PROGRESS" ? "active" : ""}`}
                              onClick={() => handleUpdateStatus(rec.recommendation_id, "IN_PROGRESS")}
                            >
                              🔨 In Progress
                            </button>
                            <button
                              type="button"
                              className={`status-btn ${rec.status === "COMPLETED" ? "active" : ""}`}
                              onClick={() => handleUpdateStatus(rec.recommendation_id, "COMPLETED")}
                            >
                              ✓ Completed
                            </button>
                            <button
                              type="button"
                              className={`status-btn ${rec.status === "DISMISSED" ? "active" : ""}`}
                              onClick={() => handleUpdateStatus(rec.recommendation_id, "DISMISSED")}
                            >
                              ✕ Dismiss
                            </button>
                          </div>

                          <div className="rec-timestamp">
                            Created: {new Date(rec.created_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                );
              })
            )}
          </div>

          {/* ── SECTION E: PHASED OPTIMIZATION ROADMAP ── */}
          {optimizationPlan && optimizationPlan.phases && optimizationPlan.phases.length > 0 && (
            <div className="optimization-roadmap-section">
              <div className="roadmap-header">
                <h2>🗺️ Phased Quality Optimization Roadmap</h2>
                <p className="roadmap-sub">
                  Structured sequential phases to systematically eliminate code debt and mitigate defect probability.
                </p>
              </div>

              <div className="roadmap-phases-grid">
                {optimizationPlan.phases.map((phase) => (
                  <div key={phase.phase_number} className={`roadmap-phase-card phase-${phase.priority_target.toLowerCase()}`}>
                    <div className="phase-card-header">
                      <div className="phase-badge">Phase {phase.phase_number}</div>
                      <span className={`phase-priority-tag tag-${phase.priority_target.toLowerCase()}`}>
                        {phase.priority_target}
                      </span>
                    </div>

                    <h4 className="phase-card-title">{phase.phase_name}</h4>
                    <p className="phase-impact">
                      <strong>Impact:</strong> {phase.estimated_impact}
                    </p>

                    <div className="phase-action-list">
                      <div className="phase-list-title">Action Items ({phase.action_items?.length || 0}):</div>
                      <ul>
                        {phase.action_items?.map((act, i) => (
                          <li key={i} className="phase-action-item">
                            <span className="bullet">▸</span>
                            <div>
                              <strong>{act.title}:</strong> {act.suggested_action}
                            </div>
                          </li>
                        ))}
                      </ul>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
