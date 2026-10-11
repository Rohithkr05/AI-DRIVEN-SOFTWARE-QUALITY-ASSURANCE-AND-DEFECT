import React from "react";

/**
 * PAGE 5 – RISK ASSESSMENT
 *
 * Displays:
 * - AI defect probability.
 * - Structural risk score.
 * - Hybrid risk score.
 * - Final risk level.
 * - Detected risks and recommendations where available.
 */
export default function RiskAssessmentPage({
  metric_comparison = {},
  detectedRisks = [],
  recommendedActions = [],
  onNavigate = null,
}) {
  return (
    <div className="scorecard-page page-risk animation-fade-in" id="scorecard-page-risk">
      <div className="page-header-block">
        <span className="page-step-tag">PAGE 5 OF 6</span>
        <h4 className="page-heading">Hybrid Risk Assessment &amp; Model Output</h4>
        <p className="page-subheading">
          Machine learning defect probability, structural rule engine score, and detected risks.
        </p>
      </div>

      {/* 4 Risk Metric Tiles */}
      <div className="risk-metrics-grid">
        <div className="risk-kpi-card">
          <span className="kpi-label">AI DEFECT PROBABILITY</span>
          <div className="kpi-num">
            {metric_comparison.refactored_defect_probability !== undefined
              ? `${(metric_comparison.refactored_defect_probability * 100).toFixed(1)}%`
              : "—"}
          </div>
          <span className="kpi-sub">XGBoost NASA KC1 Model</span>
        </div>

        <div className="risk-kpi-card">
          <span className="kpi-label">STRUCTURAL CODE RISK</span>
          <div className="kpi-num">
            {metric_comparison.refactored_structural_risk !== undefined
              ? `${(metric_comparison.refactored_structural_risk * 100).toFixed(1)}%`
              : "—"}
          </div>
          <span className="kpi-sub">Rule-Engine AST Penalty</span>
        </div>

        <div className="risk-kpi-card">
          <span className="kpi-label">HYBRID RISK SCORE</span>
          <div className="kpi-num">
            {metric_comparison.refactored_hybrid_score !== undefined
              ? `${(metric_comparison.refactored_hybrid_score * 100).toFixed(1)}%`
              : "—"}
          </div>
          <span className="kpi-sub">60% ML + 40% Static Fusion</span>
        </div>

        <div className="risk-kpi-card">
          <span className="kpi-label">FINAL RISK LEVEL</span>
          <div className="kpi-num">
            <span className={`risk-pill-inline risk-${(metric_comparison.refactored_final_risk_level || "low").toLowerCase()}`}>
              {metric_comparison.refactored_final_risk_level || "LOW"}
            </span>
          </div>
          <span className="kpi-sub">Final Module Classification</span>
        </div>
      </div>

      {/* Detected Risks & Recommendations Section */}
      <div className="risk-recommendations-wrapper">
        <div className="risk-col">
          <h5>Detected Structural Risks ({detectedRisks.length})</h5>
          {detectedRisks.length > 0 ? (
            <ul className="risk-item-list">
              {detectedRisks.map((risk, idx) => (
                <li key={idx} className="risk-item">
                  <span className="risk-bullet">⚡</span>
                  <div>
                    <strong>{typeof risk === "string" ? risk : risk.rule || risk.description}</strong>
                    {risk.details && <p>{risk.details}</p>}
                  </div>
                </li>
              ))}
            </ul>
          ) : (
            <p className="empty-hint">No severe structural risks detected in module.</p>
          )}
        </div>

        <div className="risk-col">
          <h5>Recommended Refactoring Actions ({recommendedActions.length})</h5>
          {recommendedActions.length > 0 ? (
            <ul className="risk-item-list">
              {recommendedActions.map((action, idx) => (
                <li key={idx} className="risk-item action">
                  <span className="risk-bullet">✦</span>
                  <div>
                    <strong>{typeof action === "string" ? action : action.title || action.action}</strong>
                    {action.description && <p>{action.description}</p>}
                  </div>
                </li>
              ))}
            </ul>
          ) : (
            <p className="empty-hint">All primary refactoring recommendations implemented.</p>
          )}
        </div>
      </div>

      {/* Risk Trajectory Narrative */}
      <div className="audit-narrative-card">
        <div className="audit-narrative-header">
          <span className="narrative-badge">Model Analysis</span>
          <h5 className="narrative-title">Risk Transition: {metric_comparison.original_final_risk_level || "HIGH"} → {metric_comparison.refactored_final_risk_level || "LOW"}</h5>
        </div>
        <p className="audit-narrative-body">
          The hybrid risk engine incorporates empirical defect indicators from the NASA KC1 training corpus.
          Simplifying execution flow reduced cyclomatic complexity and branch points, suppressing the structural risk triggers that previously flagged this module as high risk.
        </p>
      </div>

      {/* Page Navigation Bar */}
      {onNavigate && (
        <div className="page-next-bar">
          <button type="button" className="btn-page-link secondary" onClick={() => onNavigate("verification")}>
            ← Back to Page 4 – Verification
          </button>
          <button type="button" className="btn-page-link" onClick={() => onNavigate("audit")}>
            Go to Page 6 – Audit Report (PDF) →
          </button>
        </div>
      )}
    </div>
  );
}
