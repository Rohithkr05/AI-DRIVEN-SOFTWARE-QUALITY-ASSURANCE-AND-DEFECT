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
        <div className="panel dark-tech-panel empty-state-large-panel">
          <div className="empty-state-icon-circle blue" style={{ width: "56px", height: "56px", margin: "0 auto 1.25rem" }} aria-hidden="true">
            <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <line x1="18" y1="20" x2="18" y2="10" />
              <line x1="12" y1="20" x2="12" y2="4" />
              <line x1="6" y1="20" x2="6" y2="14" />
            </svg>
          </div>
          <h2>No Software Analysis Available</h2>
          <p>
            Please upload and analyze a source code file to view structural complexity metrics,
            XGBoost defect probabilities, detected vulnerabilities, and prioritized recommendations.
          </p>
          <button
            type="button"
            className="primary-cta-btn"
            style={{ marginTop: "1.25rem" }}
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
  const aiDefectProb = analysisData.ai_analysis?.defect_probability_percent ?? 0;
  const aiThreshold = analysisData.ai_analysis?.threshold ?? 0.6;
  const aiModel = analysisData.ai_analysis?.model || "NASA KC1 XGBoost";

  const cqRiskPercent = analysisData.code_quality?.risk_score_percent ?? 52.0;
  const cqRiskTier = cqRiskPercent >= 70
    ? "high"
    : cqRiskPercent >= 40
    ? "medium"
    : "low";

  const hybridScore = analysisData.hybrid_analysis?.hybrid_score_percent ?? 0;
  const isSevereComplexity = Boolean(analysisData.hybrid_analysis?.severe_complexity);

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
      <div className="target-info-strip dark-tech-strip">
        <div className="strip-item">
          <span className="strip-label">Target File:</span>
          <code className="strip-value target-mono-name">{fileName || analysisData.file?.name || "active_module.py"}</code>
        </div>
        <div className="strip-item">
          <span className="strip-label">Language:</span>
          <strong className="strip-value lang-chip-indicator">{language || analysisData.file?.language || "Python"}</strong>
        </div>
        <div className="strip-item">
          <span className="strip-label">Dual Engine:</span>
          <span className="engine-badge-tag">NASA KC1 XGBoost + AST Engine</span>
        </div>
        <div className="strip-item">
          <span className="strip-label">LOC:</span>
          <strong className="strip-value">{analysisData.metrics?.loc} lines</strong>
        </div>
        <div className="strip-item ml-auto">
          <span className="strip-label">Final Risk:</span>
          <span className={`strip-tag ${overallRiskTier}`}>{prioritySummary.overallRisk} RISK</span>
        </div>
      </div>

      {/* ================= MULTI-SIGNAL RISK ARCHITECTURE ================= */}
      <section className="risk-architecture-section" aria-label="Risk Architecture Analysis">
        <div className="section-header" style={{ marginBottom: 0, paddingBottom: 0 }}>
          <div>
            <h3 style={{ fontSize: "1.1rem", fontWeight: 800, margin: 0, color: "var(--text-heading)" }}>
              Multi-Signal Risk Assessment
            </h3>
            <span className="panel-subtitle" style={{ marginTop: "4px" }}>
              Calibrated Dual-Engine Defect Classification Architecture
            </span>
          </div>
          <div className="fusion-formula-chip" title="Dual-engine risk fusion formula">
            <span>⚙ Fusion: 40% ML Defect Prob + 60% AST Code Quality</span>
          </div>
        </div>

        <div className="risk-grid">
          {/* CARD 1: EMPIRICAL AI DEFECT PROBABILITY */}
          <div className={`metric-card card-ai ${aiIsDefective ? "risk-tier-high" : "risk-tier-low"}`}>
            <div className="metric-top">
              <div className="metric-title-group">
                <span className="metric-category-pill ai">EMPIRICAL ML</span>
                <span className="metric-name-title">XGBoost Defect Probability</span>
              </div>
              <div className={`metric-icon-badge ${aiIsDefective ? "danger" : "success"}`} title="Machine learning model prediction">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M12 2v4M12 18v4M4.93 4.93l2.83 2.83M16.24 16.24l2.83 2.83M2 12h4M18 12h4M4.93 19.07l2.83-2.83M16.24 7.76l2.83-2.83" />
                </svg>
              </div>
            </div>

            <div className="metric-score-row">
              <strong className="metric-score-value">
                <AnimatedNumber
                  value={aiDefectProb}
                  decimals={2}
                  suffix="%"
                  springOptions={{ bounce: 0, duration: 2000 }}
                />
              </strong>
              <span className={`risk-pill-prominent ${aiIsDefective ? "high" : "low"}`}>
                {aiIsDefective ? "DEFECTIVE" : "NON-DEFECTIVE"}
              </span>
            </div>

            <div
              className="progress"
              role="progressbar"
              aria-valuenow={aiDefectProb}
              aria-valuemin={0}
              aria-valuemax={100}
            >
              <div
                className={`progress-fill ai ${aiIsDefective ? "fill-high" : "fill-low"}`}
                style={{ width: `${Math.min(aiDefectProb, 100)}%` }}
              />
            </div>

            <div className="metric-footer">
              <div className="metric-meta-row">
                <span className="metric-meta-label">Model Engine:</span>
                <span className="metric-meta-value">{aiModel}</span>
              </div>
              <div className="metric-meta-row">
                <span className="metric-meta-label">Decision Threshold:</span>
                <span className="metric-meta-value">p &gt;= {aiThreshold}</span>
              </div>
              <div className="metric-meta-note">
                {aiIsDefective
                  ? "Module exhibits statistical signature of defective NASA KC1 components."
                  : "Empirical pattern indicates low historical defect probability."}
              </div>
            </div>
          </div>

          {/* CARD 2: DETERMINISTIC CODE QUALITY RISK */}
          <div className={`metric-card card-cq risk-tier-${cqRiskTier}`}>
            <div className="metric-top">
              <div className="metric-title-group">
                <span className="metric-category-pill cq">DETERMINISTIC AST</span>
                <span className="metric-name-title">Code Quality Risk</span>
              </div>
              <div className={`metric-icon-badge ${cqRiskTier}`} title="Static AST maintainability risk">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <polyline points="16 18 22 12 16 6" />
                  <polyline points="8 6 2 12 8 18" />
                </svg>
              </div>
            </div>

            <div className="metric-score-row">
              <strong className="metric-score-value">
                <AnimatedNumber
                  value={cqRiskPercent}
                  decimals={2}
                  suffix="%"
                  springOptions={{ bounce: 0, duration: 2000 }}
                />
              </strong>
              <span className={`risk-pill-prominent ${cqRiskTier}`}>
                {cqRiskTier.toUpperCase()} RISK
              </span>
            </div>

            <div
              className="progress"
              role="progressbar"
              aria-valuenow={cqRiskPercent}
              aria-valuemin={0}
              aria-valuemax={100}
            >
              <div
                className={`progress-fill code fill-${cqRiskTier}`}
                style={{ width: `${Math.min(cqRiskPercent, 100)}%` }}
              />
            </div>

            <div className="metric-footer">
              <div className="metric-meta-row">
                <span className="metric-meta-label">AST Determinants:</span>
                <span className="metric-meta-value">LOC, CC, Halstead, Branch</span>
              </div>
              <div className="metric-meta-row">
                <span className="metric-meta-label">Structural Health:</span>
                <span className={`metric-meta-value ${cqRiskTier}`}>
                  {cqRiskTier === "high" ? "High Debt" : cqRiskTier === "medium" ? "Moderate Debt" : "Clean Architecture"}
                </span>
              </div>
              <div className="metric-meta-note">
                Derived directly from Cyclomatic Complexity ({analysisData.metrics?.cyclomatic_complexity}) and Halstead Volume ({analysisData.metrics?.halstead_volume?.toFixed?.(1) || analysisData.metrics?.halstead_volume}).
              </div>
            </div>
          </div>

          {/* CARD 3: CALIBRATED FINAL HYBRID SCORE */}
          <div className={`metric-card final-card risk-${overallRiskTier}`}>
            <div className="metric-top">
              <div className="metric-title-group">
                <span className="metric-category-pill hybrid">CALIBRATED FUSION</span>
                <span className="metric-name-title">Overall Hybrid Risk</span>
              </div>
              <div className={`metric-icon-badge risk-icon-${overallRiskTier}`} title="Overall blended decision score">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
                </svg>
              </div>
            </div>

            <div className="metric-score-row">
              <strong className="metric-score-value">
                <AnimatedNumber
                  value={hybridScore}
                  decimals={2}
                  suffix="%"
                  springOptions={{ bounce: 0, duration: 2000 }}
                />
              </strong>
              <span className={`risk-pill-prominent ${overallRiskTier}`}>
                {prioritySummary.overallRisk} RISK
              </span>
            </div>

            <div
              className="progress"
              role="progressbar"
              aria-valuenow={hybridScore}
              aria-valuemin={0}
              aria-valuemax={100}
            >
              <div
                className={`progress-fill final risk-${overallRiskTier}`}
                style={{ width: `${Math.min(hybridScore, 100)}%` }}
              />
            </div>

            <div className="metric-footer">
              <div className="metric-meta-row">
                <span className="metric-meta-label">Complexity Gate:</span>
                <span className={`metric-meta-value ${isSevereComplexity ? "high" : "low"}`}>
                  {isSevereComplexity ? "Severe Gating Triggered" : "Nominal"}
                </span>
              </div>
              <div className="metric-meta-row">
                <span className="metric-meta-label">Recommended SLA:</span>
                <span className="metric-meta-value">
                  {overallRiskTier === "high" ? "Immediate Refactoring" : overallRiskTier === "medium" ? "Review In Sprint" : "Passes CI Quality Gate"}
                </span>
              </div>
              <div className="metric-meta-note">
                Blended consensus score guiding priority triage and CI/CD quality gate enforcement.
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* ================= RISK PRIORITY SUMMARY ================= */}
      <div className="panel dark-tech-panel risk-priority-panel">
        <div className="panel-title">
          <div>
            <h3>Executive Risk Priority Summary</h3>
            <span className="panel-subtitle">Actionable Decision Guidance &amp; Triage Plan</span>
          </div>
          <span className={`priority-overall-badge ${overallRiskTier}`}>
            {prioritySummary.overallRisk} PRIORITY TIER
          </span>
        </div>

        <div className="priority-grid">
          <div className="priority-card">
            <span className="priority-label">Overall Risk Status</span>
            <strong className={`risk-text-${overallRiskTier}`} style={{ fontSize: "1.15rem", display: "flex", alignItems: "center" }}>
              <span className={`risk-dot ${overallRiskTier}`} aria-hidden="true" />
              {prioritySummary.overallRisk} RISK
            </strong>
            <p className="priority-desc">
              Calibrated multi-engine decision across AI defect probability and static code health.
            </p>
          </div>

          <div className="priority-card">
            <span className="priority-label">Primary Concern</span>
            <strong className="priority-concern-value">
              {prioritySummary.primaryConcern}
            </strong>
            <p className="priority-desc">
              Primary complexity driver requiring immediate architectural attention.
            </p>
          </div>

          <div className="priority-card">
            <span className="priority-label">Recommended Response</span>
            <strong className="priority-response-value">
              {prioritySummary.recommendedResponse}
            </strong>
            <p className="priority-desc">
              Prescribed remediation pathway to reduce cyclomatic risk without breaking logic.
            </p>
          </div>
        </div>
      </div>

      {/* ================= ANALYSIS GRID (STRUCTURED KC1 METRICS & DETECTED RISKS) ================= */}
      <div className="analysis-grid">
        {/* PANEL: STRUCTURED SOFTWARE COMPLEXITY METRICS */}
        <div className="panel dark-tech-panel">
          <div className="panel-title">
            <div>
              <h3>Extracted Software Metrics</h3>
              <span className="panel-subtitle">NASA KC1 &amp; McCabe/Halstead Complexity Science</span>
            </div>
            <span className="analysis-file-badge">
              {fileName || analysisData.file?.name}
            </span>
          </div>

          <div className="metrics-category-container">
            {/* Category 1: Size & Control Flow */}
            <div className="metrics-group-block">
              <span className="group-heading">Size &amp; Control Flow</span>
              <div className="health-list compact">
                <div className="health-item">
                  <div className="metric-item-head">
                    <span>LOC (Size)</span>
                    <span className="metric-tag-pill cyan">LOC</span>
                  </div>
                  <strong>
                    <AnimatedNumber value={analysisData.metrics?.loc} decimals={0} suffix="" />
                  </strong>
                  <span className="metric-sub-unit">lines of code</span>
                </div>

                <div className="health-item">
                  <div className="metric-item-head">
                    <span>Cyclomatic CC</span>
                    <span className={`metric-tag-pill ${(analysisData.metrics?.cyclomatic_complexity || 0) > 10 ? "high" : "low"}`}>v(G)</span>
                  </div>
                  <strong>
                    <AnimatedNumber value={analysisData.metrics?.cyclomatic_complexity} decimals={0} />
                  </strong>
                  <span className="metric-sub-unit">linearly independent paths</span>
                </div>

                <div className="health-item">
                  <div className="metric-item-head">
                    <span>Branch Count</span>
                    <span className="metric-tag-pill">DEC</span>
                  </div>
                  <strong>
                    <AnimatedNumber value={analysisData.metrics?.branch_count} decimals={0} />
                  </strong>
                  <span className="metric-sub-unit">decision branches</span>
                </div>
              </div>
            </div>

            {/* Category 2: Halstead Complexity Science */}
            <div className="metrics-group-block">
              <span className="group-heading">Halstead Complexity Science</span>
              <div className="health-list compact">
                <div className="health-item">
                  <div className="metric-item-head">
                    <span>Halstead Volume</span>
                    <span className="metric-tag-pill cyan">V</span>
                  </div>
                  <strong>
                    <AnimatedNumber value={analysisData.metrics?.halstead_volume} decimals={2} />
                  </strong>
                  <span className="metric-sub-unit">information bits</span>
                </div>

                <div className="health-item">
                  <div className="metric-item-head">
                    <span>Total Operators</span>
                    <span className="metric-tag-pill">N1</span>
                  </div>
                  <strong>
                    <AnimatedNumber value={analysisData.metrics?.total_operators ?? 0} decimals={0} />
                  </strong>
                  <span className="metric-sub-unit">operator tokens</span>
                </div>

                <div className="health-item">
                  <div className="metric-item-head">
                    <span>Total Operands</span>
                    <span className="metric-tag-pill">N2</span>
                  </div>
                  <strong>
                    <AnimatedNumber value={analysisData.metrics?.total_operands ?? 0} decimals={0} />
                  </strong>
                  <span className="metric-sub-unit">operand tokens</span>
                </div>

                <div className="health-item">
                  <div className="metric-item-head">
                    <span>Unique Operators</span>
                    <span className="metric-tag-pill">n1</span>
                  </div>
                  <strong>
                    <AnimatedNumber value={analysisData.metrics?.unique_operators ?? 0} decimals={0} />
                  </strong>
                  <span className="metric-sub-unit">distinct symbols</span>
                </div>

                <div className="health-item">
                  <div className="metric-item-head">
                    <span>Unique Operands</span>
                    <span className="metric-tag-pill">n2</span>
                  </div>
                  <strong>
                    <AnimatedNumber value={analysisData.metrics?.unique_operands ?? 0} decimals={0} />
                  </strong>
                  <span className="metric-sub-unit">distinct variables</span>
                </div>
              </div>
            </div>

            {/* Category 3: Module Hygiene & Documentation */}
            <div className="metrics-group-block">
              <span className="group-heading">Module Hygiene &amp; Comments</span>
              <div className="health-list compact">
                <div className="health-item">
                  <div className="metric-item-head">
                    <span>Comments</span>
                    <span className="metric-tag-pill green">DOC</span>
                  </div>
                  <strong>
                    <AnimatedNumber value={analysisData.metrics?.comments ?? 0} decimals={0} />
                  </strong>
                  <span className="metric-sub-unit">comment lines</span>
                </div>

                <div className="health-item">
                  <div className="metric-item-head">
                    <span>Blank Lines</span>
                    <span className="metric-tag-pill">GAP</span>
                  </div>
                  <strong>
                    <AnimatedNumber value={analysisData.metrics?.blank_lines ?? 0} decimals={0} />
                  </strong>
                  <span className="metric-sub-unit">spacing lines</span>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* PANEL: DETECTED STRUCTURAL RISKS */}
        <div className="panel dark-tech-panel">
          <div className="panel-title">
            <div>
              <h3>Detected Structural Issues</h3>
              <span className="panel-subtitle">Architectural Vulnerabilities &amp; Code Smells</span>
            </div>

            <span className={`issue-count-pill ${(analysisData.detected_risks?.length || 0) > 0 ? "has-issues" : "no-issues"}`}>
              {analysisData.detected_risks?.length || 0} issues detected
            </span>
          </div>

          <div className="issue-list">
            {analysisData.detected_risks && analysisData.detected_risks.length > 0 ? (
              analysisData.detected_risks.map((item, index) => {
                const sev = (item.severity || "medium").toLowerCase();
                return (
                  <div key={index} className={`issue-card ${sev}`}>
                    <div className="issue-card-header">
                      <span className={`severity-tag ${sev}`}>
                        {item.severity || "MEDIUM"}
                      </span>
                      <strong className="issue-title-text">{item.risk}</strong>
                    </div>

                    <div className="issue-body">
                      {item.why && (
                        <p className="issue-why-text">
                          <span className="label-prefix">Risk Factor:</span>
                          {item.why}
                        </p>
                      )}
                      {item.solution && (
                        <div className="issue-remediation-box">
                          <span className="remediation-label">Remediation:</span>
                          <span className="remediation-text">{item.solution}</span>
                        </div>
                      )}
                      {!item.why && !item.solution && (
                        <p className="issue-why-text">Detected structural anti-pattern in AST analysis.</p>
                      )}
                    </div>
                  </div>
                );
              })
            ) : (
              <div className="dark-tech-empty-state">
                <div className="empty-state-icon-circle green">
                  <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                    <polyline points="20 6 9 17 4 12" />
                  </svg>
                </div>
                <h4>Zero Structural Defects Detected</h4>
                <p>No critical cyclomatic spikes, deep nestings, or volume anomalies identified in this module.</p>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* ================= PRIORITIZED REFACTORING RECOMMENDATIONS ================= */}
      <div className="panel dark-tech-panel recommendations-panel" style={{ marginTop: "1.25rem" }}>
        <div className="panel-title">
          <div>
            <h3>Targeted Refactoring Recommendations</h3>
            <span className="panel-subtitle">Actionable Steps to Eliminate Structural Risk</span>
          </div>

          <span className="rec-count-pill">
            {analysisData.recommended_actions?.length || 0} recommendations
          </span>
        </div>

        <div className="recommendations-scannable-grid">
          {analysisData.recommended_actions && analysisData.recommended_actions.length > 0 ? (
            analysisData.recommended_actions.map((item, index) => {
              const sev = (item.severity || "medium").toLowerCase();
              return (
                <div key={index} className="recommendation-action-card">
                  <div className="rec-header-row">
                    <span className={`rec-priority-badge ${sev}`}>
                      P{item.priority || index + 1}
                    </span>
                    <span className={`severity-tag ${sev}`}>
                      {item.severity || "RECOMMENDED"}
                    </span>
                  </div>

                  <strong className="rec-action-title">{item.action}</strong>
                  <p className="rec-description-text">{item.description}</p>

                  <div className="rec-card-footer">
                    <button
                      type="button"
                      className="rec-quick-refactor-btn"
                      onClick={() => navigate("/refactoring")}
                    >
                      <span>Refactor in Studio →</span>
                    </button>
                  </div>
                </div>
              );
            })
          ) : (
            <div className="dark-tech-empty-state" style={{ gridColumn: "1 / -1" }}>
              <div className="empty-state-icon-circle blue">✦</div>
              <h4>No Immediate Refactoring Needed</h4>
              <p>This module satisfies optimal complexity thresholds. Proceed to testing and audit verification.</p>
            </div>
          )}
        </div>
      </div>

      {/* ================= BOTTOM WORKFLOW ACTION BAR ================= */}
      <div className="page-workflow-bar dark-tech-workflow-bar">
        <div className="workflow-icon-wrap" aria-hidden="true">
          <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <polyline points="16 18 22 12 16 6" />
            <polyline points="8 6 2 12 8 18" />
          </svg>
        </div>
        <div className="workflow-text">
          <strong>Ready to reduce complexity and remediate detected defects?</strong>
          <span>Launch the AI Refactoring Studio to automatically apply AST-safe transformations while preserving functionality.</span>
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
