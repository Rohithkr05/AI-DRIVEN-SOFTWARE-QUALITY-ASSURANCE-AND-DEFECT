import React from "react";
import { useNavigate } from "../router/Router";
import { useApp } from "../context/AppContext";
import AnimatedNumber from "../components/AnimatedNumber";

export default function AnalysisPage() {
  const navigate = useNavigate();
  const {
    analysisData,
    fileName,
    language,
    getPrioritySummary,
  } = useApp();

  if (!analysisData || !analysisData.metrics) {
    return (
      <div className="page-container empty-page-view" id="analysis-page">
        <div className="empty-state-large-panel">
          <div className="empty-state-icon-large" aria-hidden="true">📊</div>
          <h2>No Software Analysis Available</h2>
          <p>
            Please upload and analyze a source code file to view structural complexity metrics,
            XGBoost defect probabilities, detected vulnerabilities, and prioritized recommendations.
          </p>
          <button
            type="button"
            className="primary-cta-btn"
            onClick={() => navigate("/analyze")}
          >
            <span>Upload Source Code in Analyze Page →</span>
          </button>
        </div>
      </div>
    );
  }

  const prioritySummary = getPrioritySummary();
  const overallRiskTier = prioritySummary.overallRisk === "HIGH"
    ? "high"
    : prioritySummary.overallRisk === "MEDIUM"
    ? "medium"
    : "low";

  const aiIsDefective = analysisData.ai_analysis?.prediction === "DEFECTIVE";
  const cqRiskPercent = analysisData.code_quality?.risk_score_percent ?? 52.0;
  const cqRiskTier = cqRiskPercent >= 70
    ? "high"
    : cqRiskPercent >= 40
    ? "medium"
    : "low";

  return (
    <div className="page-container analysis-page-view" id="analysis-page">
      {/* ================= PAGE HEADER ================= */}
      <div className="page-header-box">
        <div className="header-left">
          <div className="page-eyebrow">STAGE 2: QUALITY ASSURANCE &amp; DEFECT INTELLIGENCE</div>
          <h2 className="page-main-title">AI Quality Analysis</h2>
          <p className="page-subtext">
            Multi-signal assessment combining XGBoost machine learning defect probabilities
            with concrete AST structural complexity metrics.
          </p>
        </div>

        <div className="header-right-actions">
          <button
            type="button"
            className="header-action-btn primary"
            onClick={() => navigate("/refactoring")}
          >
            <span>AI Refactoring Studio →</span>
          </button>
        </div>
      </div>

      {/* Target File Info Bar */}
      <div className="target-info-strip">
        <div className="strip-item">
          <span className="strip-label">Target File:</span>
          <code className="strip-value">{fileName || analysisData.file?.name}</code>
        </div>
        <div className="strip-item">
          <span className="strip-label">Language:</span>
          <strong className="strip-value">{language || analysisData.file?.language}</strong>
        </div>
        <div className="strip-item">
          <span className="strip-label">Final Risk:</span>
          <span className={`strip-tag ${overallRiskTier}`}>{prioritySummary.overallRisk} RISK</span>
        </div>
        <div className="strip-item">
          <span className="strip-label">LOC:</span>
          <strong className="strip-value">{analysisData.metrics?.loc} lines</strong>
        </div>
      </div>

      {/* ================= RISK CARDS ================= */}
      <div className="risk-grid">
        {/* CARD 1: AI DEFECT CHANCE */}
        <div className={`metric-card card-ai ${aiIsDefective ? "risk-tier-high" : "risk-tier-low"}`}>
          <div className="metric-top">
            <span>AI DEFECT CHANCE</span>
            <span className="metric-icon purple">AI</span>
          </div>

          <strong>
            <AnimatedNumber
              value={analysisData.ai_analysis?.defect_probability_percent ?? 0}
              decimals={2}
              suffix="%"
            />
          </strong>

          <div
            className="progress"
            role="progressbar"
            aria-valuenow={analysisData.ai_analysis?.defect_probability_percent ?? 0}
            aria-valuemin={0}
            aria-valuemax={100}
          >
            <div
              className={`progress-fill ai ${aiIsDefective ? "fill-high" : "fill-low"}`}
              style={{
                width: `${Math.min(analysisData.ai_analysis?.defect_probability_percent || 0, 100)}%`,
              }}
            />
          </div>

          <div className="metric-footer">
            <div className="metric-status-line">
              <span className={`risk-pill ${aiIsDefective ? "high" : "low"}`}>
                {aiIsDefective ? "DEFECTIVE" : "NON-DEFECTIVE"}
              </span>
              <span className="metric-sublabel">
                {aiIsDefective ? "High defect likelihood" : "Low defect likelihood"}
              </span>
            </div>
            <span className="metric-threshold">
              XGBoost Threshold: {analysisData?.ai_analysis?.threshold ?? 0.6}
            </span>
          </div>
        </div>

        {/* CARD 2: CODE QUALITY RISK */}
        <div className={`metric-card card-cq risk-tier-${cqRiskTier}`}>
          <div className="metric-top">
            <span>CODE QUALITY RISK</span>
            <span className="metric-icon orange">CQ</span>
          </div>

          <strong>
            <AnimatedNumber
              value={analysisData.code_quality?.risk_score_percent ?? 0}
              decimals={2}
              suffix="%"
            />
          </strong>

          <div
            className="progress"
            role="progressbar"
            aria-valuenow={analysisData.code_quality?.risk_score_percent ?? 0}
            aria-valuemin={0}
            aria-valuemax={100}
          >
            <div
              className={`progress-fill code fill-${cqRiskTier}`}
              style={{
                width: `${Math.min(analysisData.code_quality?.risk_score_percent || 0, 100)}%`,
              }}
            />
          </div>

          <div className="metric-footer">
            <div className="metric-status-line">
              <span className={`risk-pill ${cqRiskTier}`}>
                {cqRiskTier.toUpperCase()} RISK
              </span>
              <span className="metric-sublabel">
                {cqRiskTier === "high"
                  ? "High structural complexity"
                  : cqRiskTier === "medium"
                  ? "Moderate structural complexity"
                  : "Healthy structural metrics"}
              </span>
            </div>
            <span className="metric-threshold">
              Based on LOC, CC, Halstead &amp; Branches
            </span>
          </div>
        </div>

        {/* CARD 3: OVERALL RISK */}
        <div className={`metric-card final-card risk-${overallRiskTier}`}>
          <div className="metric-top">
            <span>OVERALL RISK</span>
            <span className={`metric-icon risk-icon-${overallRiskTier}`}>!</span>
          </div>

          <strong>
            <AnimatedNumber
              value={analysisData.hybrid_analysis?.hybrid_score_percent ?? 0}
              decimals={2}
              suffix="%"
            />
          </strong>

          <div
            className="progress"
            role="progressbar"
            aria-valuenow={analysisData.hybrid_analysis?.hybrid_score_percent ?? 0}
            aria-valuemin={0}
            aria-valuemax={100}
          >
            <div
              className={`progress-fill final risk-${overallRiskTier}`}
              style={{
                width: `${Math.min(analysisData.hybrid_analysis?.hybrid_score_percent || 0, 100)}%`,
              }}
            />
          </div>

          <div className="metric-footer">
            <div className="metric-status-line">
              <span className={`risk-pill ${overallRiskTier}`}>
                {prioritySummary.overallRisk} RISK
              </span>
              <span className="metric-sublabel">
                {overallRiskTier === "high"
                  ? "Action strongly recommended"
                  : overallRiskTier === "medium"
                  ? "Review & test recommended"
                  : "Clean code structure"}
              </span>
            </div>
            <span className="metric-threshold">
              Severe Complexity: {analysisData?.hybrid_analysis?.severe_complexity ? "Flagged (Critical)" : "Normal"}
            </span>
          </div>
        </div>
      </div>

      {/* ================= RISK PRIORITY SUMMARY ================= */}
      <div className="panel risk-priority-panel">
        <div className="panel-title">
          <div>
            <h3>Risk Priority Summary</h3>
            <span className="panel-subtitle">Executive Action Overview</span>
          </div>
          <span className={`priority-overall-badge ${overallRiskTier}`}>
            {prioritySummary.overallRisk} RISK
          </span>
        </div>

        <div className="priority-grid">
          <div className="health-item priority-card">
            <span className="priority-label">Overall Risk</span>
            <strong className={`risk-text-${overallRiskTier}`}>
              <span className={`risk-dot ${overallRiskTier}`} aria-hidden="true" />
              {prioritySummary.overallRisk} RISK
            </strong>
          </div>

          <div className="health-item priority-card">
            <span className="priority-label">Primary Concern</span>
            <strong className="priority-concern-value">
              {prioritySummary.primaryConcern}
            </strong>
          </div>

          <div className="health-item priority-card">
            <span className="priority-label">Recommended Response</span>
            <strong className="priority-response-value">
              {prioritySummary.recommendedResponse}
            </strong>
          </div>
        </div>
      </div>

      {/* ================= ANALYSIS GRID (HEALTH + DETECTED ISSUES) ================= */}
      <div className="analysis-grid">
        {/* PANEL: EXTRACTED SOFTWARE METRICS */}
        <div className="panel">
          <div className="panel-title">
            <div>
              <h3>Code Health Overview</h3>
              <span className="panel-subtitle">Extracted Software Metrics</span>
            </div>
            <span className="analysis-file-badge">
              {fileName || analysisData.file?.name}
            </span>
          </div>

          <div className="health-list">
            <div className="health-item">
              <span>LOC (Code Size)</span>
              <strong>
                <AnimatedNumber value={analysisData.metrics?.loc} decimals={0} suffix=" lines" />
              </strong>
            </div>

            <div className="health-item">
              <span>Cyclomatic Complexity</span>
              <strong>
                <AnimatedNumber value={analysisData.metrics?.cyclomatic_complexity} decimals={0} />
              </strong>
            </div>

            <div className="health-item">
              <span>Branch Count</span>
              <strong>
                <AnimatedNumber value={analysisData.metrics?.branch_count} decimals={0} />
              </strong>
            </div>

            <div className="health-item">
              <span>Halstead Volume</span>
              <strong>
                <AnimatedNumber value={analysisData.metrics?.halstead_volume} decimals={2} />
              </strong>
            </div>

            <div className="health-item">
              <span>Total Operators</span>
              <strong>
                <AnimatedNumber value={analysisData.metrics?.total_operators ?? 0} decimals={0} />
              </strong>
            </div>

            <div className="health-item">
              <span>Total Operands</span>
              <strong>
                <AnimatedNumber value={analysisData.metrics?.total_operands ?? 0} decimals={0} />
              </strong>
            </div>

            <div className="health-item">
              <span>Unique Operators</span>
              <strong>
                <AnimatedNumber value={analysisData.metrics?.unique_operators ?? 0} decimals={0} />
              </strong>
            </div>

            <div className="health-item">
              <span>Unique Operands</span>
              <strong>
                <AnimatedNumber value={analysisData.metrics?.unique_operands ?? 0} decimals={0} />
              </strong>
            </div>

            <div className="health-item">
              <span>Comments</span>
              <strong>
                <AnimatedNumber value={analysisData.metrics?.comments ?? 0} decimals={0} />
              </strong>
            </div>

            <div className="health-item">
              <span>Blank Lines</span>
              <strong>
                <AnimatedNumber value={analysisData.metrics?.blank_lines ?? 0} decimals={0} />
              </strong>
            </div>
          </div>
        </div>

        {/* PANEL: DETECTED RISKS */}
        <div className="panel">
          <div className="panel-title">
            <div>
              <h3>Detected Issues</h3>
              <span className="panel-subtitle">Structural Vulnerabilities &amp; Smells</span>
            </div>

            <span className={`issue-count-pill ${(analysisData.detected_risks?.length || 0) > 0 ? "has-issues" : "no-issues"}`}>
              {analysisData.detected_risks?.length || 0} issues
            </span>
          </div>

          <div className="issue-list">
            {analysisData.detected_risks && analysisData.detected_risks.length > 0 ? (
              analysisData.detected_risks.map((item, index) => {
                const sev = (item.severity || "medium").toLowerCase();
                const icon = sev === "high" ? "!" : sev === "medium" ? "▲" : "ℹ";
                return (
                  <div key={index} className={`issue ${sev}`}>
                    <span className={`issue-icon ${sev}`} aria-hidden="true">
                      {icon}
                    </span>
                    <div className="issue-content">
                      <div className="issue-header-row">
                        <strong>{item.risk}</strong>
                        <span className={`severity-tag ${sev}`}>
                          {item.severity || "MEDIUM"}
                        </span>
                      </div>
                      <p>{item.why || item.solution || "Detected structural risk"}</p>
                      {item.solution && item.why && (
                        <p className="issue-remediation">
                          <span className="remediation-label">Remediation:</span> {item.solution}
                        </p>
                      )}
                    </div>
                  </div>
                );
              })
            ) : (
              <div className="empty-state">
                <span className="empty-state-icon">✓</span>
                <p>No significant structural risks detected in this module.</p>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* ================= RECOMMENDATIONS PANEL ================= */}
      <div className="panel recommendations-panel">
        <div className="panel-title">
          <div>
            <h3>Recommendations</h3>
            <span className="panel-subtitle">Targeted Refactoring Suggestions</span>
          </div>

          <span className="rec-count-pill">
            {analysisData.recommended_actions?.length || 0} recommendations
          </span>
        </div>

        <div className="issue-list">
          {analysisData.recommended_actions && analysisData.recommended_actions.length > 0 ? (
            analysisData.recommended_actions.map((item, index) => {
              const sev = (item.severity || "medium").toLowerCase();
              return (
                <div key={index} className={`issue rec-item ${sev}`}>
                  <span className={`rec-priority-badge ${sev}`}>
                    P{item.priority || index + 1}
                  </span>
                  <div className="issue-content">
                    <div className="issue-header-row">
                      <strong>{item.action}</strong>
                      <span className={`severity-tag ${sev}`}>
                        {item.severity || "RECOMMENDED"}
                      </span>
                    </div>
                    <p>{item.description}</p>
                  </div>
                </div>
              );
            })
          ) : (
            <div className="empty-state">
              <span className="empty-state-icon">✦</span>
              <p>No immediate actions required for this module.</p>
            </div>
          )}
        </div>
      </div>

      {/* ================= BOTTOM WORKFLOW ACTION BAR ================= */}
      <div className="page-workflow-bar">
        <div className="workflow-text">
          <strong>Ready to optimize this code?</strong>
          <span>Launch AI Refactoring Studio to automatically reduce complexity while preserving logic.</span>
        </div>
        <button
          type="button"
          className="primary-cta-btn"
          onClick={() => navigate("/refactoring")}
        >
          <span>Open AI Refactoring Studio →</span>
        </button>
      </div>
    </div>
  );
}
