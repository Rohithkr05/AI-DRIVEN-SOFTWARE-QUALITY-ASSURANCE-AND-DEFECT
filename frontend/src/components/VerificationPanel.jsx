import React from "react";

/**
 * CodeGuard AI - VerificationPanel Component (Phase 5)
 * Displays before-and-after metric comparisons, risk-level shifts,
 * independent verification check badges (PASSED, FAILED, NOT RUN, NOT AVAILABLE, NOT PROVEN),
 * improvements, regressions, and research integrity notes.
 */
export default function VerificationPanel({
  verificationData,
  loading = false,
  error = null,
  onDismiss = null,
}) {
  if (loading) {
    return (
      <div className="verification-loading-container" role="status">
        <div className="studio-loading-spinner" aria-hidden="true"></div>
        <div className="verification-loading-info">
          <strong>Running Phase 5 Re-analysis &amp; Verification Engine...</strong>
          <p>
            Re-extracting cyclomatic complexity, Halstead metrics, running XGBoost defect modeling,
            performing safe syntax/compilation validation, and compiling before/after risk comparison.
          </p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="analyzer-alert analyzer-alert-error studio-alert verification-alert" role="alert">
        <span className="alert-icon" aria-hidden="true">⚠</span>
        <div className="alert-content">
          <strong>Verification Engine Failed</strong>
          <div className="alert-message">{error}</div>
        </div>
        {onDismiss && (
          <button
            type="button"
            className="alert-dismiss"
            onClick={onDismiss}
            aria-label="Dismiss error"
          >
            ×
          </button>
        )}
      </div>
    );
  }

  if (!verificationData) {
    return null;
  }

  const {
    overall_verification_status,
    filename,
    language,
    metric_comparison = {},
    verification_checks = {},
    improvements = [],
    regressions = [],
    unchanged_metrics = [],
    unavailable_checks = [],
    explanation = "",
  } = verificationData;

  const getStatusBadgeClass = (status) => {
    switch (status) {
      case "PASSED":
        return "badge-passed";
      case "FAILED":
        return "badge-failed";
      case "NOT AVAILABLE":
        return "badge-unavailable";
      case "NOT RUN":
        return "badge-not-run";
      case "NOT PROVEN":
        return "badge-not-proven";
      default:
        return "badge-neutral";
    }
  };

  const getRiskBadgeClass = (riskLevel) => {
    switch (riskLevel) {
      case "HIGH":
        return "badge-risk-high";
      case "MEDIUM":
        return "badge-risk-medium";
      case "LOW":
        return "badge-risk-low";
      default:
        return "badge-neutral";
    }
  };

  const formatDelta = (val, isPercentage = false) => {
    if (val === undefined || val === null) return "0";
    const sign = val > 0 ? "+" : "";
    if (isPercentage) {
      return `${sign}${(val * 100).toFixed(1)}%`;
    }
    return `${sign}${val}`;
  };

  return (
    <div className="verification-results-panel" id="verification-results">
      {/* ================= PANEL HEADER ================= */}
      <div className="verification-header">
        <div className="verification-title-group">
          <div className="verification-icon-badge" aria-hidden="true">
            ✓
          </div>
          <div>
            <h4>Quality Re-analysis &amp; Verification Results</h4>
            <span className="panel-subtitle">
              Phase 5 Empirical Verification Matrix &amp; Before/After Delta
            </span>
          </div>
        </div>

        <div className="verification-header-meta">
          <span className="analysis-file-badge">{filename}</span>
          <span className="file-lang-pill">{language}</span>
          <span className={`status-pill ${getStatusBadgeClass(overall_verification_status)}`}>
            {overall_verification_status === "PASSED" && "✓ "}
            {overall_verification_status === "FAILED" && "✕ "}
            {overall_verification_status === "NOT AVAILABLE" && "⚠ "}
            STATUS: {overall_verification_status}
          </span>
        </div>
      </div>

      {/* ================= EXPLANATION BANNER ================= */}
      {explanation && (
        <div className="verification-explanation-box">
          <div className="explanation-title">
            <span className="sparkle-icon" aria-hidden="true">✦</span>
            <strong>Verification Evaluation Summary</strong>
          </div>
          <p className="explanation-text">{explanation}</p>
        </div>
      )}

      {/* ================= BEFORE / AFTER METRIC COMPARISON TABLE ================= */}
      <div className="verification-section">
        <div className="verification-section-header">
          <h5>Software Quality Metric Comparison</h5>
          <span className="section-note">Original vs. Candidate Refactored Code</span>
        </div>

        <div className="verification-table-container">
          <table className="verification-table">
            <thead>
              <tr>
                <th>Software Metric</th>
                <th>Original Baseline</th>
                <th>Refactored Version</th>
                <th>Net Delta (Δ)</th>
                <th>Classification</th>
              </tr>
            </thead>
            <tbody>
              {/* Cyclomatic Complexity */}
              <tr>
                <td>
                  <strong>Cyclomatic Complexity (CC)</strong>
                  <div className="metric-sublabel">Independent execution pathways</div>
                </td>
                <td className="metric-val-cell">{metric_comparison.original_complexity ?? "—"}</td>
                <td className="metric-val-cell bold">{metric_comparison.refactored_complexity ?? "—"}</td>
                <td className="metric-delta-cell">
                  <span
                    className={`delta-tag ${
                      metric_comparison.complexity_difference < 0
                        ? "delta-positive"
                        : metric_comparison.complexity_difference > 0
                        ? "delta-negative"
                        : "delta-neutral"
                    }`}
                  >
                    {formatDelta(metric_comparison.complexity_difference)}
                  </span>
                </td>
                <td>
                  {metric_comparison.complexity_difference < 0 && (
                    <span className="eval-tag improved">✓ Improved (Simplified)</span>
                  )}
                  {metric_comparison.complexity_difference > 0 && (
                    <span className="eval-tag regressed">⚠ Regressed (Added Branches)</span>
                  )}
                  {metric_comparison.complexity_difference === 0 && (
                    <span className="eval-tag unchanged">Unchanged</span>
                  )}
                </td>
              </tr>

              {/* Branch Count */}
              <tr>
                <td>
                  <strong>Branch Count</strong>
                  <div className="metric-sublabel">Decision points and conditional splits</div>
                </td>
                <td className="metric-val-cell">{metric_comparison.original_branch_count ?? "—"}</td>
                <td className="metric-val-cell bold">{metric_comparison.refactored_branch_count ?? "—"}</td>
                <td className="metric-delta-cell">
                  <span
                    className={`delta-tag ${
                      metric_comparison.branch_count_difference < 0
                        ? "delta-positive"
                        : metric_comparison.branch_count_difference > 0
                        ? "delta-negative"
                        : "delta-neutral"
                    }`}
                  >
                    {formatDelta(metric_comparison.branch_count_difference)}
                  </span>
                </td>
                <td>
                  {metric_comparison.branch_count_difference < 0 && (
                    <span className="eval-tag improved">✓ Improved</span>
                  )}
                  {metric_comparison.branch_count_difference > 0 && (
                    <span className="eval-tag regressed">⚠ Regressed</span>
                  )}
                  {metric_comparison.branch_count_difference === 0 && (
                    <span className="eval-tag unchanged">Unchanged</span>
                  )}
                </td>
              </tr>

              {/* Structural Code Risk Score */}
              <tr>
                <td>
                  <strong>Structural Code Risk Score</strong>
                  <div className="metric-sublabel">Rule-engine weighted complexity score</div>
                </td>
                <td className="metric-val-cell">
                  {metric_comparison.original_structural_risk !== undefined
                    ? `${(metric_comparison.original_structural_risk * 100).toFixed(1)}%`
                    : "—"}
                </td>
                <td className="metric-val-cell bold">
                  {metric_comparison.refactored_structural_risk !== undefined
                    ? `${(metric_comparison.refactored_structural_risk * 100).toFixed(1)}%`
                    : "—"}
                </td>
                <td className="metric-delta-cell">
                  <span
                    className={`delta-tag ${
                      metric_comparison.structural_risk_difference < 0
                        ? "delta-positive"
                        : metric_comparison.structural_risk_difference > 0
                        ? "delta-negative"
                        : "delta-neutral"
                    }`}
                  >
                    {formatDelta(metric_comparison.structural_risk_difference, true)}
                  </span>
                </td>
                <td>
                  {metric_comparison.structural_risk_difference < 0 && (
                    <span className="eval-tag improved">✓ Reduced Risk</span>
                  )}
                  {metric_comparison.structural_risk_difference > 0 && (
                    <span className="eval-tag regressed">⚠ Increased Risk</span>
                  )}
                  {metric_comparison.structural_risk_difference === 0 && (
                    <span className="eval-tag unchanged">Unchanged</span>
                  )}
                </td>
              </tr>

              {/* Predicted Defect Probability */}
              <tr>
                <td>
                  <strong>AI Defect Probability</strong>
                  <div className="metric-sublabel">XGBoost statistical risk estimation</div>
                </td>
                <td className="metric-val-cell">
                  {metric_comparison.original_defect_probability !== undefined
                    ? `${(metric_comparison.original_defect_probability * 100).toFixed(1)}%`
                    : "—"}
                </td>
                <td className="metric-val-cell bold">
                  {metric_comparison.refactored_defect_probability !== undefined
                    ? `${(metric_comparison.refactored_defect_probability * 100).toFixed(1)}%`
                    : "—"}
                </td>
                <td className="metric-delta-cell">
                  <span
                    className={`delta-tag ${
                      metric_comparison.defect_probability_difference < 0
                        ? "delta-positive"
                        : metric_comparison.defect_probability_difference > 0
                        ? "delta-negative"
                        : "delta-neutral"
                    }`}
                  >
                    {formatDelta(metric_comparison.defect_probability_difference, true)}
                  </span>
                </td>
                <td>
                  {metric_comparison.defect_probability_difference < 0 && (
                    <span className="eval-tag improved">✓ Statistical Shift Down</span>
                  )}
                  {metric_comparison.defect_probability_difference > 0 && (
                    <span className="eval-tag regressed">⚠ Statistical Shift Up</span>
                  )}
                  {metric_comparison.defect_probability_difference === 0 && (
                    <span className="eval-tag unchanged">Unchanged</span>
                  )}
                </td>
              </tr>

              {/* Final Hybrid Score */}
              <tr>
                <td>
                  <strong>Composite Hybrid Quality Score</strong>
                  <div className="metric-sublabel">60% AI model + 40% Structural risk</div>
                </td>
                <td className="metric-val-cell">
                  {metric_comparison.original_hybrid_score !== undefined
                    ? `${(metric_comparison.original_hybrid_score * 100).toFixed(1)}%`
                    : "—"}
                </td>
                <td className="metric-val-cell bold">
                  {metric_comparison.refactored_hybrid_score !== undefined
                    ? `${(metric_comparison.refactored_hybrid_score * 100).toFixed(1)}%`
                    : "—"}
                </td>
                <td className="metric-delta-cell">
                  <span
                    className={`delta-tag ${
                      metric_comparison.hybrid_score_difference < 0
                        ? "delta-positive"
                        : metric_comparison.hybrid_score_difference > 0
                        ? "delta-negative"
                        : "delta-neutral"
                    }`}
                  >
                    {formatDelta(metric_comparison.hybrid_score_difference, true)}
                  </span>
                </td>
                <td>
                  {metric_comparison.hybrid_score_difference < 0 && (
                    <span className="eval-tag improved">✓ Better Quality</span>
                  )}
                  {metric_comparison.hybrid_score_difference > 0 && (
                    <span className="eval-tag regressed">⚠ Higher Quality Risk</span>
                  )}
                  {metric_comparison.hybrid_score_difference === 0 && (
                    <span className="eval-tag unchanged">Unchanged</span>
                  )}
                </td>
              </tr>

              {/* Final Risk Level */}
              <tr>
                <td>
                  <strong>Final Risk Level</strong>
                  <div className="metric-sublabel">Composite severity tier</div>
                </td>
                <td className="metric-val-cell">
                  <span className={`risk-tier-pill ${getRiskBadgeClass(metric_comparison.original_final_risk_level)}`}>
                    {metric_comparison.original_final_risk_level || "LOW"}
                  </span>
                </td>
                <td className="metric-val-cell bold">
                  <span className={`risk-tier-pill ${getRiskBadgeClass(metric_comparison.refactored_final_risk_level)}`}>
                    {metric_comparison.refactored_final_risk_level || "LOW"}
                  </span>
                </td>
                <td className="metric-delta-cell">
                  {metric_comparison.original_final_risk_level !== metric_comparison.refactored_final_risk_level ? (
                    <span className="delta-tag delta-positive">
                      {metric_comparison.original_final_risk_level} → {metric_comparison.refactored_final_risk_level}
                    </span>
                  ) : (
                    <span className="delta-tag delta-neutral">Same Level</span>
                  )}
                </td>
                <td>
                  {metric_comparison.original_final_risk_level !== metric_comparison.refactored_final_risk_level ? (
                    <span className="eval-tag improved">Tier Shift</span>
                  ) : (
                    <span className="eval-tag unchanged">Consistent</span>
                  )}
                </td>
              </tr>

              {/* Lines of Code */}
              <tr>
                <td>
                  <strong>Lines of Code (LOC)</strong>
                  <div className="metric-sublabel">Physical line count</div>
                </td>
                <td className="metric-val-cell">{metric_comparison.original_loc ?? "—"}</td>
                <td className="metric-val-cell bold">{metric_comparison.refactored_loc ?? "—"}</td>
                <td className="metric-delta-cell">
                  <span className="delta-tag delta-neutral">
                    {formatDelta(metric_comparison.loc_difference)}
                  </span>
                </td>
                <td>
                  <span className="eval-tag neutral">Structural Count</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      {/* ================= INDEPENDENT VERIFICATION CHECKS ================= */}
      <div className="verification-section">
        <div className="verification-section-header">
          <h5>Independent Verification Checks</h5>
          <span className="section-note">Authoritative Multi-Layer Validation</span>
        </div>

        <div className="checks-grid">
          {/* 1. Static Metric Re-analysis */}
          <div className="check-card">
            <div className="check-card-header">
              <span className="check-name">1. Static Metric Re-analysis</span>
              <span className={`status-pill ${getStatusBadgeClass(verification_checks?.static_analysis?.status)}`}>
                {verification_checks?.static_analysis?.status || "NOT RUN"}
              </span>
            </div>
            <p className="check-desc">{verification_checks?.static_analysis?.description}</p>
            <div className="check-details">{verification_checks?.static_analysis?.details}</div>
          </div>

          {/* 2. Syntax & Compilation Validation */}
          <div className="check-card">
            <div className="check-card-header">
              <span className="check-name">2. Syntax / Compilation Validation</span>
              <span className={`status-pill ${getStatusBadgeClass(verification_checks?.syntax_compilation?.status)}`}>
                {verification_checks?.syntax_compilation?.status || "NOT AVAILABLE"}
              </span>
            </div>
            <p className="check-desc">
              Tool: <code>{verification_checks?.syntax_compilation?.tool || "Standard Parser"}</code>
              {verification_checks?.syntax_compilation?.compiler_available !== undefined && (
                <span className="compiler-avail-tag">
                  Compiler on PATH: {verification_checks.syntax_compilation.compiler_available ? "Yes" : "No"}
                </span>
              )}
            </p>
            <div className="check-details">{verification_checks?.syntax_compilation?.details}</div>
          </div>

          {/* 3. Automated Isolated Test Execution */}
          <div className="check-card">
            <div className="check-card-header">
              <span className="check-name">3. Automated Test Execution</span>
              <span className={`status-pill ${getStatusBadgeClass(verification_checks?.test_execution?.status)}`}>
                {verification_checks?.test_execution?.status || "NOT RUN"}
              </span>
            </div>
            <p className="check-desc">{verification_checks?.test_execution?.description}</p>
            <div className="check-details">{verification_checks?.test_execution?.details}</div>
          </div>

          {/* 4. Formal Behavioural Equivalence */}
          <div className="check-card">
            <div className="check-card-header">
              <span className="check-name">4. Behavioural Equivalence</span>
              <span className={`status-pill ${getStatusBadgeClass(verification_checks?.behavioral_equivalence?.status)}`}>
                {verification_checks?.behavioral_equivalence?.status || "NOT PROVEN"}
              </span>
            </div>
            <p className="check-desc">{verification_checks?.behavioral_equivalence?.description}</p>
            <div className="check-details">{verification_checks?.behavioral_equivalence?.details}</div>
          </div>
        </div>
      </div>

      {/* ================= CATEGORIZED FINDINGS (IMPROVEMENTS & REGRESSIONS) ================= */}
      <div className="verification-two-col">
        {/* IMPROVEMENTS */}
        <div className="findings-col">
          <div className="findings-col-header">
            <span className="findings-icon positive" aria-hidden="true">✓</span>
            <h6>Verified Improvements ({improvements.length})</h6>
          </div>
          {improvements.length > 0 ? (
            <ul className="findings-list">
              {improvements.map((item, idx) => (
                <li key={idx} className="finding-item finding-positive">
                  <div className="finding-metric-title">
                    <strong>{item.metric}</strong>
                    {item.delta !== undefined && (
                      <span className="finding-delta-pill positive">{formatDelta(item.delta)}</span>
                    )}
                  </div>
                  <p className="finding-desc">{item.description}</p>
                </li>
              ))}
            </ul>
          ) : (
            <div className="empty-findings-box">
              <span>No metric reductions detected. Code complexity and structure remain unchanged.</span>
            </div>
          )}
        </div>

        {/* REGRESSIONS */}
        <div className="findings-col">
          <div className="findings-col-header">
            <span className="findings-icon warning" aria-hidden="true">⚠</span>
            <h6>Detected Regressions / Warnings ({regressions.length})</h6>
          </div>
          {regressions.length > 0 ? (
            <ul className="findings-list">
              {regressions.map((item, idx) => (
                <li key={idx} className="finding-item finding-warning">
                  <div className="finding-metric-title">
                    <strong>{item.metric}</strong>
                    {item.delta !== undefined && (
                      <span className="finding-delta-pill negative">{formatDelta(item.delta)}</span>
                    )}
                  </div>
                  <p className="finding-desc">{item.description}</p>
                </li>
              ))}
            </ul>
          ) : (
            <div className="empty-findings-box positive-clean">
              <span>✓ Zero regressions detected across complexity, branching, and risk formulas.</span>
            </div>
          )}
        </div>
      </div>

      {/* ================= UNAVAILABLE CHECKS & LIMITATIONS ================= */}
      {unavailable_checks.length > 0 && (
        <div className="verification-limitations-section">
          <div className="limitations-header">
            <span className="limitations-icon" aria-hidden="true">ℹ</span>
            <h6>Verification Limitations &amp; Security Boundary Disclosures</h6>
          </div>
          <ul className="limitations-list">
            {unavailable_checks.map((item, idx) => (
              <li key={idx} className="limitation-item">
                <strong>{item.check || item.tool}:</strong> {item.reason}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* ================= RESEARCH RIGOR CAUTION ================= */}
      <div className="verification-research-note" role="note">
        <strong>Academic &amp; Research Rigor Note:</strong>
        <p>
          In accordance with empirical software engineering principles, lower predicted defect
          probabilities and cyclomatic complexity reductions indicate structural risk mitigation,
          NOT formal proof that runtime bugs or semantic defects have been eliminated. Original
          uploaded source code is strictly preserved without mutation.
        </p>
      </div>
    </div>
  );
}
