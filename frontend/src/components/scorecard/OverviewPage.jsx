import React from "react";
import CircularProgressRing from "./CircularProgressRing";

/**
 * PAGE 1 – OVERVIEW
 *
 * Displays:
 * - Original quality index circular indicator.
 * - Refactored quality index circular indicator.
 * - Overall quality improvement summary (delta, outcome status).
 * - Final risk level.
 * - Key metric highlights.
 */
export default function OverviewPage({
  origIndexData,
  refIndexData,
  indexDelta,
  overallOutcome,
  metric_comparison = {},
  syntaxFailed = false,
  hasRegressions = false,
  regressions = [],
  finalRiskIsHigh = false,
  onNavigate = null,
}) {
  const formatDelta = (val, isPercentage = false) => {
    if (val === undefined || val === null) return "0";
    const sign = val > 0 ? "+" : "";
    if (isPercentage) {
      return `${sign}${(val * 100).toFixed(1)}%`;
    }
    return `${sign}${typeof val === "number" ? val.toFixed(1) : val}`;
  };

  const outcomeBadgeClass =
    overallOutcome === "IMPROVED"
      ? "outcome-improved"
      : overallOutcome === "REGRESSED"
      ? "outcome-regressed"
      : "outcome-unchanged";

  return (
    <div className="scorecard-page page-overview animation-fade-in" id="scorecard-page-overview">
      <div className="page-header-block">
        <span className="page-step-tag">PAGE 1 OF 6</span>
        <h4 className="page-heading">Executive Overview &amp; Quality Highlights</h4>
        <p className="page-subheading">
          High-level before-and-after assessment comparing baseline source code with the AI-refactored candidate.
        </p>
      </div>

      {/* Safeguard Warnings */}
      {syntaxFailed && (
        <div className="scorecard-alert alert-critical" role="alert">
          <span className="alert-icon" aria-hidden="true">⚠</span>
          <div className="alert-body">
            <strong>Critical Compilation Warning: Syntax Validation Failed</strong>
            <p>The refactored code failed AST syntax compilation. Do not deploy or merge this candidate.</p>
          </div>
        </div>
      )}
      {hasRegressions && (
        <div className="scorecard-alert alert-warning" role="alert">
          <span className="alert-icon" aria-hidden="true">⚠</span>
          <div className="alert-body">
            <strong>Regression Warning: Metric Worsening Detected</strong>
            <p>{regressions.length} metric(s) worsened in candidate: <strong>{regressions.map(r => r.metric).join(", ")}</strong>.</p>
          </div>
        </div>
      )}
      {finalRiskIsHigh && (
        <div className="scorecard-alert alert-high-risk" role="note">
          <span className="alert-icon" aria-hidden="true">🛡</span>
          <div className="alert-body">
            <strong>High-Risk Module Warning: Risk Level Remains HIGH</strong>
            <p>Baseline complexity signals remain elevated. Manual review and unit test execution are advised.</p>
          </div>
        </div>
      )}

      {/* Overview Hero Grid */}
      <div className="overview-hero-grid">
        {/* Baseline Circular Ring */}
        <CircularProgressRing
          value={origIndexData ? origIndexData.index : 0}
          displayValue={origIndexData ? origIndexData.display : "N/A"}
          color="#6366f1"
          label="Original Baseline Index"
          sublabel="Pre-refactoring baseline score"
        />

        {/* Net Quality Shift Tile */}
        <div className="overview-shift-card">
          <span className="card-kicker">Net Quality Shift</span>
          <div className={`shift-score-delta ${indexDelta >= 0 ? "positive" : "negative"}`}>
            {indexDelta !== null ? (indexDelta > 0 ? `+${indexDelta.toFixed(1)}` : indexDelta.toFixed(1)) : "—"}
            <span className="delta-unit">pts</span>
          </div>
          <div className={`outcome-pill ${outcomeBadgeClass}`}>
            {overallOutcome === "IMPROVED" && "✓ IMPROVEMENT"}
            {overallOutcome === "REGRESSED" && "⚠ REGRESSION"}
            {overallOutcome === "UNCHANGED" && "UNCHANGED"}
          </div>
          <span className="shift-subtext">Composite multi-metric shift</span>
        </div>

        {/* Refactored Candidate Ring */}
        <CircularProgressRing
          value={refIndexData ? refIndexData.index : 0}
          displayValue={refIndexData ? refIndexData.display : "N/A"}
          color={indexDelta >= 0 ? "#10b981" : "#ef4444"}
          label="Refactored Quality Index"
          sublabel="Post-refactoring candidate score"
          deltaBadge={indexDelta !== null ? (indexDelta > 0 ? `+${indexDelta.toFixed(1)} pts` : `${indexDelta.toFixed(1)} pts`) : null}
          deltaType={indexDelta >= 0 ? "positive" : "negative"}
        />
      </div>

      {/* Key Metric Highlights Grid */}
      <div className="overview-highlights-section">
        <h5 className="section-subtitle">Key Metric Highlights</h5>
        <div className="highlights-grid">
          <div className="highlight-card">
            <span className="highlight-label">Cyclomatic Complexity</span>
            <div className="highlight-val-row">
              <span className="highlight-orig">{metric_comparison.original_complexity ?? "—"}</span>
              <span className="highlight-arrow">→</span>
              <span className="highlight-ref bold">{metric_comparison.refactored_complexity ?? "—"}</span>
            </div>
            <span className="highlight-delta positive">{formatDelta(metric_comparison.complexity_difference)}</span>
          </div>

          <div className="highlight-card">
            <span className="highlight-label">Branch Count</span>
            <div className="highlight-val-row">
              <span className="highlight-orig">{metric_comparison.original_branch_count ?? "—"}</span>
              <span className="highlight-arrow">→</span>
              <span className="highlight-ref bold">{metric_comparison.refactored_branch_count ?? "—"}</span>
            </div>
            <span className="highlight-delta positive">{formatDelta(metric_comparison.branch_count_difference)}</span>
          </div>

          <div className="highlight-card">
            <span className="highlight-label">Structural Risk</span>
            <div className="highlight-val-row">
              <span className="highlight-orig">{formatDelta(metric_comparison.original_structural_risk, true)}</span>
              <span className="highlight-arrow">→</span>
              <span className="highlight-ref bold">{formatDelta(metric_comparison.refactored_structural_risk, true)}</span>
            </div>
            <span className="highlight-delta positive">{formatDelta(metric_comparison.structural_risk_difference, true)}</span>
          </div>

          <div className="highlight-card">
            <span className="highlight-label">Final Risk Tier</span>
            <div className="highlight-val-row">
              <span className={`risk-pill-inline risk-${(metric_comparison.refactored_final_risk_level || "low").toLowerCase()}`}>
                {metric_comparison.refactored_final_risk_level || "LOW"}
              </span>
            </div>
            <span className="highlight-subtext">Composite 60/40 engine tier</span>
          </div>
        </div>
      </div>

      {/* Page Navigation Next Bar */}
      {onNavigate && (
        <div className="page-next-bar">
          <span>Detailed metric comparisons and circular indicators are on Page 2:</span>
          <button type="button" className="btn-page-link" onClick={() => onNavigate("comparison")}>
            Go to Page 2 – Quality Comparison →
          </button>
        </div>
      )}
    </div>
  );
}
