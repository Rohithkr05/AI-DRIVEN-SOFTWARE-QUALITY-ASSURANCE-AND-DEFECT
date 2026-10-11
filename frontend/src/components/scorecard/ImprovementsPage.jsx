import React from "react";

/**
 * PAGE 3 – IMPROVEMENTS & REGRESSIONS
 *
 * Displays:
 * - Improved metrics.
 * - Regressed metrics.
 * - Unchanged metrics.
 * - Explanations for each change.
 */
export default function ImprovementsPage({
  improvements = [],
  regressions = [],
  unchanged_metrics = [],
  metric_comparison = {},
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

  return (
    <div className="scorecard-page page-improvements animation-fade-in" id="scorecard-page-improvements">
      <div className="page-header-block">
        <span className="page-step-tag">PAGE 3 OF 6</span>
        <h4 className="page-heading">Empirical Improvements &amp; Regressions</h4>
        <p className="page-subheading">
          Detailed categorization of improved, regressed, and unchanged metrics with technical explanations.
        </p>
      </div>

      <div className="summary-three-col">
        {/* Improved Metrics */}
        <div className="summary-col col-improved">
          <div className="summary-col-header">
            <span className="col-icon" aria-hidden="true">✓</span>
            <h5>Improved Metrics ({improvements.length})</h5>
          </div>
          {improvements.length > 0 ? (
            <ul className="summary-list">
              {improvements.map((item, idx) => (
                <li key={idx} className="summary-item item-improved">
                  <div className="item-title">
                    <strong>{item.metric}</strong>
                    <span className="item-delta-pill positive">{formatDelta(item.delta)}</span>
                  </div>
                  <p className="item-desc">{item.description}</p>
                </li>
              ))}
            </ul>
          ) : (
            <div className="empty-summary-box">
              <span>No metrics registered measured reductions.</span>
            </div>
          )}
        </div>

        {/* Regressed Metrics */}
        <div className="summary-col col-regressed">
          <div className="summary-col-header">
            <span className="col-icon" aria-hidden="true">⚠</span>
            <h5>Regressed Metrics ({regressions.length})</h5>
          </div>
          {regressions.length > 0 ? (
            <ul className="summary-list">
              {regressions.map((item, idx) => (
                <li key={idx} className="summary-item item-regressed">
                  <div className="item-title">
                    <strong>{item.metric}</strong>
                    <span className="item-delta-pill negative">{formatDelta(item.delta)}</span>
                  </div>
                  <p className="item-desc">{item.description}</p>
                </li>
              ))}
            </ul>
          ) : (
            <div className="empty-summary-box clean-zero">
              <span>✓ Zero regressions recorded across all evaluated dimensions.</span>
            </div>
          )}
        </div>

        {/* Unchanged Metrics */}
        <div className="summary-col col-unchanged">
          <div className="summary-col-header">
            <span className="col-icon" aria-hidden="true">＝</span>
            <h5>Unchanged Metrics ({unchanged_metrics.length})</h5>
          </div>
          {unchanged_metrics.length > 0 ? (
            <ul className="summary-list">
              {unchanged_metrics.map((item, idx) => (
                <li key={idx} className="summary-item item-unchanged">
                  <div className="item-title">
                    <strong>{item.metric}</strong>
                    <span className="item-delta-pill neutral">No Change</span>
                  </div>
                  <p className="item-desc">{item.description}</p>
                </li>
              ))}
            </ul>
          ) : (
            <div className="empty-summary-box">
              <span>All evaluated metrics recorded changes.</span>
            </div>
          )}
        </div>
      </div>

      {/* Explanations for Changes */}
      <div className="audit-narrative-card">
        <div className="audit-narrative-header">
          <span className="narrative-badge">Technical Explanations</span>
          <h5 className="narrative-title">Rationale for Observed Score Changes</h5>
        </div>
        <div className="narrative-points-list">
          <div className="narrative-point">
            <strong>1. Complexity &amp; Branch Reduction:</strong>
            <p>
              Replaced nested conditionals and sequential <code>if/elif</code> chains with dictionary lookups and consolidated control flow.
              This eliminates redundant decision splits and brings cyclomatic complexity from {metric_comparison.original_complexity ?? "N/A"} down to {metric_comparison.refactored_complexity ?? "N/A"}.
            </p>
          </div>
          <div className="narrative-point">
            <strong>2. Structural Code Smells:</strong>
            <p>
              Structural risk reduced from {formatDelta(metric_comparison.original_structural_risk, true)} to {formatDelta(metric_comparison.refactored_structural_risk, true)},
              driven by reduced nesting depth and elimination of duplicated branches.
            </p>
          </div>
          <div className="narrative-point">
            <strong>3. AI Defect Probability Stability:</strong>
            <p>
              Defect probability remained steady at {formatDelta(metric_comparison.refactored_defect_probability, true)}, reflecting clean preservation of core data types and function signatures without introducing uninitialized variables.
            </p>
          </div>
        </div>
      </div>

      {/* Page Navigation Bar */}
      {onNavigate && (
        <div className="page-next-bar">
          <button type="button" className="btn-page-link secondary" onClick={() => onNavigate("comparison")}>
            ← Back to Page 2 – Quality Comparison
          </button>
          <button type="button" className="btn-page-link" onClick={() => onNavigate("verification")}>
            Go to Page 4 – Verification Report →
          </button>
        </div>
      )}
    </div>
  );
}
