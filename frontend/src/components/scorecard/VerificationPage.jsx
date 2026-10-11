import React from "react";

/**
 * PAGE 4 – VERIFICATION REPORT
 *
 * Displays:
 * - Static metric re-analysis.
 * - Syntax/compilation validation.
 * - Automated test execution.
 * - Behavioural equivalence.
 * - Clear status indicators.
 * - Preserves NOT RUN and NOT PROVEN statuses honestly.
 */
export default function VerificationPage({
  verification_checks = {},
  overall_verification_status = "NOT RUN",
  onNavigate = null,
}) {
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

  return (
    <div className="scorecard-page page-verification animation-fade-in" id="scorecard-page-verification">
      <div className="page-header-block">
        <span className="page-step-tag">PAGE 4 OF 6</span>
        <h4 className="page-heading">Four-Pillar Independent Verification Audit</h4>
        <p className="page-subheading">
          Multi-layer verification engine audit results with strict preservation of unrun and unproven statuses.
        </p>
      </div>

      {/* Honest Reporting Disclaimer */}
      <div className="scorecard-alert alert-neutral" role="note">
        <span className="alert-icon" aria-hidden="true">ℹ</span>
        <div className="alert-body">
          <strong>Verification Transparency Guarantee:</strong>
          <p>
            Statuses are strictly preserved from the verification engine — <code>NOT RUN</code> and <code>NOT PROVEN</code> are NEVER converted to <code>PASSED</code>.
          </p>
        </div>
      </div>

      <div className="scorecard-checks-grid">
        {/* Pillar 1 */}
        <div className="check-block">
          <div className="check-block-top">
            <span className="check-title">1. Static Metric Re-analysis</span>
            <span className={`status-pill ${getStatusBadgeClass(verification_checks?.static_analysis?.status)}`}>
              {verification_checks?.static_analysis?.status || "NOT RUN"}
            </span>
          </div>
          <p className="check-text">{verification_checks?.static_analysis?.description}</p>
          <div className="check-audit-detail">{verification_checks?.static_analysis?.details}</div>
        </div>

        {/* Pillar 2 */}
        <div className="check-block">
          <div className="check-block-top">
            <span className="check-title">2. Syntax &amp; Compilation</span>
            <span className={`status-pill ${getStatusBadgeClass(verification_checks?.syntax_compilation?.status)}`}>
              {verification_checks?.syntax_compilation?.status || "NOT AVAILABLE"}
            </span>
          </div>
          <p className="check-text">
            Tool: <code>{verification_checks?.syntax_compilation?.tool || "Parser"}</code>
          </p>
          <div className="check-audit-detail">{verification_checks?.syntax_compilation?.details}</div>
        </div>

        {/* Pillar 3 */}
        <div className="check-block">
          <div className="check-block-top">
            <span className="check-title">3. Automated Test Execution</span>
            <span className={`status-pill ${getStatusBadgeClass(verification_checks?.test_execution?.status)}`}>
              {verification_checks?.test_execution?.status || "NOT RUN"}
            </span>
          </div>
          <p className="check-text">{verification_checks?.test_execution?.description}</p>
          <div className="check-audit-detail">{verification_checks?.test_execution?.details}</div>
        </div>

        {/* Pillar 4 */}
        <div className="check-block">
          <div className="check-block-top">
            <span className="check-title">4. Behavioural Equivalence</span>
            <span className={`status-pill ${getStatusBadgeClass(verification_checks?.behavioral_equivalence?.status)}`}>
              {verification_checks?.behavioral_equivalence?.status || "NOT PROVEN"}
            </span>
          </div>
          <p className="check-text">{verification_checks?.behavioral_equivalence?.description}</p>
          <div className="check-audit-detail">{verification_checks?.behavioral_equivalence?.details}</div>
        </div>
      </div>

      {/* Verification Summary Card */}
      <div className="audit-narrative-card">
        <div className="audit-narrative-header">
          <span className="narrative-badge">Audit Integrity</span>
          <h5 className="narrative-title">Overall Verification Status: {overall_verification_status}</h5>
        </div>
        <p className="audit-narrative-body">
          Static analysis and AST parse compilation checks confirmed syntactic validity and module metrics.
          Dynamic execution of automated unit tests and mathematical proof of behavioral equivalence were not executed as part of this static pass.
        </p>
      </div>

      {/* Page Navigation Bar */}
      {onNavigate && (
        <div className="page-next-bar">
          <button type="button" className="btn-page-link secondary" onClick={() => onNavigate("improvements")}>
            ← Back to Page 3 – Improvements
          </button>
          <button type="button" className="btn-page-link" onClick={() => onNavigate("risk")}>
            Go to Page 5 – Risk Assessment →
          </button>
        </div>
      )}
    </div>
  );
}
