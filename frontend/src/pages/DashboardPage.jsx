import React from "react";
import { Link, useNavigate } from "../router/Router";
import { useApp } from "../context/AppContext";
import AnimatedNumber from "../components/AnimatedNumber";

export default function DashboardPage() {
  const navigate = useNavigate();
  const {
    fileName,
    language,
    analysisData,
    verificationData,
    getPrioritySummary,
  } = useApp();

  const prioritySummary = getPrioritySummary();
  const hasAnalysis = Boolean(analysisData && analysisData.metrics);
  const overallRisk = (analysisData?.hybrid_analysis?.final_risk_level || "LOW").toUpperCase();
  const riskTier = overallRisk === "HIGH" ? "high" : overallRisk === "MEDIUM" ? "medium" : "low";

  return (
    <div className="page-container dashboard-page-view" id="dashboard-page">
      {/* ================= WELCOME & HERO SECTION ================= */}
      <section className="dashboard-hero-card">
        <div className="hero-text-block">
          <div className="hero-pill-badge">
            <span className="pulse" aria-hidden="true" />
            AI-DRIVEN SOFTWARE QUALITY ASSURANCE &amp; DEFECT INTELLIGENCE
          </div>
          <h2 className="hero-title">
            AI-Driven Software Quality Assurance and Defect Intelligence Platform
          </h2>
          <p className="hero-description">
            CodeGuard AI bridges machine learning defect estimation on NASA KC1 metrics
            with rigorous static software analysis, automated AI refactoring, and multi-layer
            verification to improve code maintainability and prevent production software defects.
          </p>

          <div className="hero-cta-group">
            <button
              type="button"
              className="primary-cta-btn"
              onClick={() => navigate("/analyze")}
            >
              <span>⚡ Start Source Code Analysis</span>
            </button>
            {hasAnalysis && (
              <button
                type="button"
                className="secondary-cta-btn"
                onClick={() => navigate("/analysis")}
              >
                <span>View Current Analysis Results →</span>
              </button>
            )}
            {verificationData && (
              <button
                type="button"
                className="secondary-cta-btn highlight"
                onClick={() => navigate("/scorecard")}
              >
                <span>★ View Verified Scorecard</span>
              </button>
            )}
          </div>
        </div>

        <div className="hero-metrics-strip">
          <div className="metric-pill-item">
            <strong className="metric-val">2,109</strong>
            <span className="metric-label">KC1 Modules</span>
          </div>
          <div className="metric-pill-item">
            <strong className="metric-val">XGBoost</strong>
            <span className="metric-label">AUC-ROC Engine</span>
          </div>
          <div className="metric-pill-item">
            <strong className="metric-val">4+</strong>
            <span className="metric-label">Languages (Py, Java, C, C++)</span>
          </div>
          <div className="metric-pill-item">
            <strong className="metric-val">14+</strong>
            <span className="metric-label">Static Metrics Extracted</span>
          </div>
        </div>
      </section>

      {/* ================= ACTIVE SESSION / RECENT ANALYSIS ================= */}
      <section className="dashboard-section-block">
        <div className="section-title-row">
          <div>
            <span className="section-eyebrow">ACTIVE WORKSPACE STATUS</span>
            <h3 className="section-main-heading">Current Analysis Session</h3>
          </div>
          {hasAnalysis ? (
            <span className={`status-tag ${riskTier}`}>
              {overallRisk} RISK DETECTED
            </span>
          ) : (
            <span className="status-tag idle">NO CODE LOADED</span>
          )}
        </div>

        {hasAnalysis ? (
          <div className="session-active-card">
            <div className="session-file-header">
              <div className="file-avatar" aria-hidden="true">📄</div>
              <div className="file-meta-col">
                <h4 className="file-target-name">{fileName || analysisData.file?.name}</h4>
                <div className="file-target-sub">
                  <span>Language: <strong>{language || analysisData.file?.language}</strong></span>
                  <span className="separator">•</span>
                  <span>LOC: <strong>{analysisData.metrics?.loc} lines</strong></span>
                  <span className="separator">•</span>
                  <span>Cyclomatic Complexity: <strong>{analysisData.metrics?.cyclomatic_complexity}</strong></span>
                </div>
              </div>
              <div className="session-action-col">
                <button
                  type="button"
                  className="quick-action-btn primary"
                  onClick={() => navigate("/analysis")}
                >
                  Inspect Analysis →
                </button>
                <button
                  type="button"
                  className="quick-action-btn secondary"
                  onClick={() => navigate("/refactoring")}
                >
                  AI Refactor Studio →
                </button>
              </div>
            </div>

            <div className="session-stats-grid">
              <div className="session-kpi-card">
                <span className="kpi-label">AI Defect Chance</span>
                <strong className="kpi-value purple">
                  <AnimatedNumber
                    value={analysisData.ai_analysis?.defect_probability_percent}
                    decimals={1}
                    suffix="%"
                  />
                </strong>
                <span className="kpi-sub">
                  {analysisData.ai_analysis?.prediction === "DEFECTIVE" ? "Flagged Defective" : "Low Defect Chance"}
                </span>
              </div>

              <div className="session-kpi-card">
                <span className="kpi-label">Code Quality Risk</span>
                <strong className="kpi-value orange">
                  <AnimatedNumber
                    value={analysisData.code_quality?.risk_score_percent}
                    decimals={1}
                    suffix="%"
                  />
                </strong>
                <span className="kpi-sub">Static Structural Risk</span>
              </div>

              <div className="session-kpi-card">
                <span className="kpi-label">Hybrid Risk Level</span>
                <strong className={`kpi-value risk-${riskTier}`}>
                  {overallRisk}
                </strong>
                <span className="kpi-sub">
                  Score: {(analysisData.hybrid_analysis?.hybrid_score_percent ?? 0).toFixed(1)}%
                </span>
              </div>

              <div className="session-kpi-card">
                <span className="kpi-label">Detected Issues</span>
                <strong className="kpi-value blue">
                  {analysisData.detected_risks?.length || 0}
                </strong>
                <span className="kpi-sub">
                  {analysisData.recommended_actions?.length || 0} Recommended Actions
                </span>
              </div>
            </div>
          </div>
        ) : (
          <div className="session-empty-card">
            <div className="empty-card-inner">
              <span className="empty-icon-lg" aria-hidden="true">⚡</span>
              <h4>No Active Analysis Session</h4>
              <p>
                Upload any supported source file (Python, Java, C, or C++) to extract static software metrics,
                estimate defect probabilities with the XGBoost KC1 model, and receive targeted refactoring recommendations.
              </p>
              <button
                type="button"
                className="primary-cta-btn"
                onClick={() => navigate("/analyze")}
              >
                Upload and Analyze Source Code →
              </button>
            </div>
          </div>
        )}
      </section>

      {/* ================= NAVIGATION SHORTCUTS ================= */}
      <section className="dashboard-section-block">
        <div className="section-title-row">
          <div>
            <span className="section-eyebrow">MODULE EXPLORER</span>
            <h3 className="section-main-heading">Platform Capabilities</h3>
          </div>
        </div>

        <div className="shortcuts-grid">
          <div className="shortcut-card" onClick={() => navigate("/analyze")}>
            <div className="shortcut-header">
              <div className="shortcut-icon" aria-hidden="true">⤒</div>
              <span className="shortcut-step">Step 1</span>
            </div>
            <h4>Analyze Source Code</h4>
            <p>Upload source code in Python, Java, C, or C++ and execute the unified AST and ML pipeline.</p>
            <span className="shortcut-link">Open Uploader →</span>
          </div>

          <div className="shortcut-card" onClick={() => navigate("/analysis")}>
            <div className="shortcut-header">
              <div className="shortcut-icon purple" aria-hidden="true">✦</div>
              <span className="shortcut-step">Step 2</span>
            </div>
            <h4>AI Quality Analysis</h4>
            <p>Explore full static metrics, Halstead attributes, defect probabilities, detected smells, and actions.</p>
            <span className="shortcut-link">View Analysis →</span>
          </div>

          <div className="shortcut-card" onClick={() => navigate("/refactoring")}>
            <div className="shortcut-header">
              <div className="shortcut-icon orange" aria-hidden="true">🪄</div>
              <span className="shortcut-step">Step 3</span>
            </div>
            <h4>AI Refactoring Studio</h4>
            <p>Generate cleaner, safer code candidates using Groq LLM with side-by-side diff comparison.</p>
            <span className="shortcut-link">Open Studio →</span>
          </div>

          <div className="shortcut-card" onClick={() => navigate("/scorecard")}>
            <div className="shortcut-header">
              <div className="shortcut-icon green" aria-hidden="true">★</div>
              <span className="shortcut-step">Step 4</span>
            </div>
            <h4>Quality Scorecard</h4>
            <p>Circular progress rings, net improvement shift, and empirical before/after quality metrics.</p>
            <span className="shortcut-link">View Scorecard →</span>
          </div>

          <div className="shortcut-card" onClick={() => navigate("/reports")}>
            <div className="shortcut-header">
              <div className="shortcut-icon blue" aria-hidden="true">📄</div>
              <span className="shortcut-step">Step 5</span>
            </div>
            <h4>Audit Reports</h4>
            <p>Generate and download professional 7-page A4 PDF quality audit reports with vector graphics.</p>
            <span className="shortcut-link">Download PDF →</span>
          </div>
        </div>
      </section>

      {/* ================= HOW IT WORKS WORKFLOW ================= */}
      <section className="how-section" id="how-it-works">
        <div className="section-header centered">
          <span className="small-label">RESEARCH METHODOLOGY</span>
          <h2>Four Steps to Better Software Quality</h2>
        </div>

        <div className="steps">
          <div className="step">
            <div aria-hidden="true">01</div>
            <h3>Upload</h3>
            <p>Upload source code in Python, Java, C, or C++ for automated AST parsing.</p>
          </div>

          <div className="step">
            <div aria-hidden="true">02</div>
            <h3>Measure</h3>
            <p>Extract Cyclomatic Complexity, Halstead volume, branch counts, and code size.</p>
          </div>

          <div className="step">
            <div aria-hidden="true">03</div>
            <h3>Predict</h3>
            <p>XGBoost model trained on NASA KC1 predicts probability of defect occurrence.</p>
          </div>

          <div className="step">
            <div aria-hidden="true">04</div>
            <h3>Improve &amp; Verify</h3>
            <p>AI refactoring with Phase 5 re-analysis verification ensures zero regressions.</p>
          </div>
        </div>
      </section>

      {/* ================= AI EXPLANATION BLOCK ================= */}
      <section className="explanation">
        <div className="explanation-icon" aria-hidden="true">✦</div>
        <div>
          <span className="small-label">AI + STATIC ANALYSIS</span>
          <h3>Why can AI risk and code risk be different?</h3>
          <p>
            The AI model learns defect patterns from the empirical KC1 NASA software dataset,
            while structural analysis examines the concrete complexity, operator count, and branching
            of your uploaded source code.
          </p>
          <p>
            Combining both signals produces a reliable overall hybrid risk assessment instead of
            relying solely on heuristic static analysis or ungrounded machine learning estimates.
          </p>
        </div>
      </section>
    </div>
  );
}
