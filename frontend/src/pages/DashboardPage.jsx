import React from "react";
import { Link, useNavigate } from "../router/Router";
import { useApp } from "../context/AppContext";
import AnimatedNumber from "../components/AnimatedNumber";
import { InView } from "../components/InView";
import { AnimatedBackground } from "../components/AnimatedBackground";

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
      {/* ================= WELCOME & SPLIT HERO SECTION ================= */}
      <section className="dashboard-hero-card split-hero-layout">
        {/* Left: Headline, Value Prop, Actions, and Compact Metrics */}
        <div className="hero-text-block">
          <div className="hero-pill-badge">
            <span className="badge-glow-dot" aria-hidden="true" />
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
              <circle cx="12" cy="11" r="3" />
            </svg>
            <span>AUTONOMOUS DEFECT INTELLIGENCE • NASA KC1</span>
          </div>

          <h2 className="hero-title">
            Predict software defects before deployment{" "}
            <span className="cyan-gradient-text">with empirical ML.</span>
          </h2>

          <p className="hero-description">
            CodeGuard AI unifies empirical machine learning on NASA KC1 metrics with static AST analysis,
            automated refactoring, and zero-regression verification.
          </p>

          <div className="hero-cta-group">
            <button
              type="button"
              className="primary-cta-btn"
              onClick={() => navigate("/analyze")}
              aria-label="Start Source Code Analysis"
            >
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                <path d="M13 2 3 14h9l-1 8 10-12h-9l1-8z" />
              </svg>
              <span>Start Source Code Analysis</span>
            </button>

            {hasAnalysis ? (
              <button
                type="button"
                className="secondary-cta-btn"
                onClick={() => navigate("/analysis")}
                aria-label="View Current Analysis Results"
              >
                <span>View Current Analysis</span>
                <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                  <path d="M5 12h14" />
                  <path d="m12 5 7 7-7 7" />
                </svg>
              </button>
            ) : (
              <button
                type="button"
                className="secondary-cta-btn"
                onClick={() => {
                  const el = document.getElementById("how-it-works");
                  if (el) el.scrollIntoView({ behavior: "smooth" });
                }}
                aria-label="Explore Research Methodology"
              >
                <span>Explore Methodology</span>
                <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                  <path d="M5 12h14" />
                  <path d="m12 5 7 7-7 7" />
                </svg>
              </button>
            )}

            {verificationData && (
              <button
                type="button"
                className="secondary-cta-btn highlight"
                onClick={() => navigate("/scorecard")}
                aria-label="View Verified Scorecard"
              >
                <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                  <circle cx="12" cy="8" r="6" />
                  <path d="M15.477 12.89 17 22l-5-3-5 3 1.523-9.11" />
                </svg>
                <span>Verified Scorecard</span>
              </button>
            )}
          </div>

          <div className="hero-metrics-strip compact">
            <div className="metric-pill-item">
              <div className="metric-pill-icon" aria-hidden="true">
                <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round">
                  <ellipse cx="12" cy="5" rx="9" ry="3" />
                  <path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3" />
                  <path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5" />
                </svg>
              </div>
              <div>
                <strong className="metric-val">2,109</strong>
                <span className="metric-label">KC1 Modules</span>
              </div>
            </div>

            <div className="metric-pill-item">
              <div className="metric-pill-icon" aria-hidden="true">
                <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round">
                  <rect width="18" height="18" x="3" y="3" rx="2" />
                  <path d="m9 9 6 6" />
                  <path d="m15 9-6 6" />
                </svg>
              </div>
              <div>
                <strong className="metric-val">XGBoost</strong>
                <span className="metric-label">AUC 0.842 Engine</span>
              </div>
            </div>

            <div className="metric-pill-item">
              <div className="metric-pill-icon" aria-hidden="true">
                <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round">
                  <polyline points="16 18 22 12 16 6" />
                  <polyline points="8 6 2 12 8 18" />
                </svg>
              </div>
              <div>
                <strong className="metric-val">4 Langs</strong>
                <span className="metric-label">Py, Java, C, C++</span>
              </div>
            </div>

            <div className="metric-pill-item">
              <div className="metric-pill-icon" aria-hidden="true">
                <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z" />
                  <polyline points="3.27 6.96 12 12.01 20.73 6.96" />
                </svg>
              </div>
              <div>
                <strong className="metric-val">14+</strong>
                <span className="metric-label">AST Features</span>
              </div>
            </div>
          </div>
        </div>

        {/* Right: Software Quality Telemetry Matrix Visualization */}
        <div className="hero-visualization-card" aria-label="Software Quality Intelligence Telemetry Matrix">
          <div className="telemetry-terminal-header">
            <div className="terminal-dots" aria-hidden="true">
              <span className="dot red" />
              <span className="dot yellow" />
              <span className="dot green" />
            </div>
            <div className="terminal-title">codeguard.ai // quality-matrix.live</div>
            <div className="terminal-status-pill">
              <span className="terminal-pulse" aria-hidden="true" />
              <span>ACTIVE SCANNER</span>
            </div>
          </div>

          <div className="telemetry-terminal-body">
            {/* Visual Radar & Complexity Vector */}
            <div className="telemetry-radar-stage">
              <div className="radar-grid-rings" aria-hidden="true">
                <svg className="radar-svg" viewBox="0 0 180 180">
                  <circle cx="90" cy="90" r="78" fill="none" stroke="rgba(6, 182, 212, 0.15)" strokeWidth="1" strokeDasharray="3 3" />
                  <circle cx="90" cy="90" r="54" fill="none" stroke="rgba(6, 182, 212, 0.22)" strokeWidth="1" />
                  <circle cx="90" cy="90" r="30" fill="none" stroke="rgba(6, 182, 212, 0.32)" strokeWidth="1" strokeDasharray="2 3" />
                  <line x1="12" y1="90" x2="168" y2="90" stroke="rgba(6, 182, 212, 0.18)" strokeWidth="1" />
                  <line x1="90" y1="12" x2="90" y2="168" stroke="rgba(6, 182, 212, 0.18)" strokeWidth="1" />
                  {/* Dynamic AST vector polygon */}
                  <polygon
                    points="90,36 132,74 122,132 58,126 48,70"
                    fill="rgba(6, 182, 212, 0.12)"
                    stroke="rgba(34, 211, 238, 0.85)"
                    strokeWidth="1.75"
                  />
                  <circle cx="90" cy="36" r="3" fill="#22d3ee" />
                  <circle cx="132" cy="74" r="3" fill="#38bdf8" />
                  <circle cx="122" cy="132" r="3" fill="#06b6d4" />
                  <circle cx="58" cy="126" r="3" fill="#22d3ee" />
                  <circle cx="48" cy="70" r="3" fill="#38bdf8" />
                  <circle cx="90" cy="90" r="2.5" fill="#ffffff" />
                </svg>
              </div>

              <div className="telemetry-readouts">
                <div className="readout-row">
                  <span className="readout-label">AST Vector</span>
                  <span className="readout-val cyan">14 Metrics</span>
                </div>
                <div className="readout-row">
                  <span className="readout-label">ML Benchmark</span>
                  <span className="readout-val">KC1 NASA Modules</span>
                </div>
                <div className="readout-row">
                  <span className="readout-label">Model Engine</span>
                  <span className="readout-val">XGBoost AUC 0.84</span>
                </div>
                <div className="readout-row">
                  <span className="readout-label">Verification</span>
                  <span className="readout-val green">Regressions: 0</span>
                </div>
              </div>
            </div>

            {/* Language Parsers Engine Strip */}
            <div className="telemetry-parsers-strip">
              <span className="parser-pill active">
                <span className="pill-indicator" aria-hidden="true" /> Python (AST)
              </span>
              <span className="parser-pill active">
                <span className="pill-indicator" aria-hidden="true" /> Java (AST)
              </span>
              <span className="parser-pill active">
                <span className="pill-indicator" aria-hidden="true" /> C (Clang)
              </span>
              <span className="parser-pill active">
                <span className="pill-indicator" aria-hidden="true" /> C++ (Clang)
              </span>
            </div>

            {/* Session Live Status Tag */}
            <div className="telemetry-footer-status">
              {hasAnalysis ? (
                <div className="active-target-telemetry">
                  <span className="target-pulse-label">INGESTED TARGET:</span>
                  <span className="target-mono-tag">{fileName || analysisData.file?.name}</span>
                  <span className={`target-risk-chip ${riskTier}`}>
                    {overallRisk} RISK ({(analysisData.hybrid_analysis?.hybrid_score_percent ?? 0).toFixed(1)}%)
                  </span>
                </div>
              ) : (
                <div className="idle-target-telemetry">
                  <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
                    <circle cx="12" cy="12" r="10" />
                    <line x1="12" y1="16" x2="12" y2="12" />
                    <line x1="12" y1="8" x2="12.01" y2="8" />
                  </svg>
                  <span>Empirical engine standing by • Ingest code on /analyze</span>
                </div>
              )}
            </div>
          </div>
        </div>
      </section>

      {/* ================= ACTIVE SESSION / RECENT ANALYSIS ================= */}
      <InView
        variants={{
          hidden: { opacity: 0, y: 40, filter: "blur(4px)" },
          visible: { opacity: 1, y: 0, filter: "blur(0px)" },
        }}
        viewOptions={{ margin: "0px 0px -60px 0px" }}
        transition={{ duration: 0.35, ease: "easeInOut" }}
      >
        <section className="dashboard-section-block">
        <div className="section-title-row">
          <div>
            <span className="section-eyebrow">ACTIVE WORKSPACE STATUS</span>
            <h3 className="section-main-heading">Current Analysis Session</h3>
          </div>
          {hasAnalysis ? (
            <span className={`status-tag ${riskTier}`}>
              <span className="status-tag-indicator" aria-hidden="true" />
              {overallRisk} RISK DETECTED
            </span>
          ) : (
            <span className="status-tag idle">
              <span className="status-tag-indicator" aria-hidden="true" />
              NO CODE LOADED
            </span>
          )}
        </div>

        {hasAnalysis ? (
          <div className="session-active-card">
            <div className="session-file-header">
              <div className="file-avatar" aria-hidden="true">
                <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                  <polyline points="14 2 14 8 20 8" />
                  <line x1="16" y1="13" x2="8" y2="13" />
                  <line x1="16" y1="17" x2="8" y2="17" />
                </svg>
              </div>

              <div className="file-meta-col">
                <h4 className="file-target-name">{fileName || analysisData.file?.name}</h4>
                <div className="file-target-sub">
                  <span className="meta-badge-item">
                    Language: <strong>{language || analysisData.file?.language}</strong>
                  </span>
                  <span className="separator">•</span>
                  <span className="meta-badge-item">
                    LOC: <strong>{analysisData.metrics?.loc} lines</strong>
                  </span>
                  <span className="separator">•</span>
                  <span className="meta-badge-item">
                    Complexity: <strong>v(G) {analysisData.metrics?.cyclomatic_complexity}</strong>
                  </span>
                </div>
              </div>

              <div className="session-action-col">
                <button
                  type="button"
                  className="quick-action-btn primary"
                  onClick={() => navigate("/analysis")}
                >
                  <span>Inspect Analysis</span>
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                    <path d="M5 12h14" />
                    <path d="m12 5 7 7-7 7" />
                  </svg>
                </button>
                <button
                  type="button"
                  className="quick-action-btn secondary"
                  onClick={() => navigate("/refactoring")}
                >
                  <span>AI Studio</span>
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                    <path d="m18 15-6-6-6 6" />
                    <path d="M4 4v5h5" />
                    <path d="M20 20v-5h-5" />
                  </svg>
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
                  {analysisData.ai_analysis?.prediction === "DEFECTIVE" ? (
                    <span className="kpi-tag-sub danger">Flagged Defective</span>
                  ) : (
                    <span className="kpi-tag-sub success">Low Defect Chance</span>
                  )}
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
                  {analysisData.recommended_actions?.length || 0} Actions Planned
                </span>
              </div>
            </div>
          </div>
        ) : (
          <div className="session-empty-card">
            <div className="empty-card-inner">
              <div className="empty-state-visual-circle" aria-hidden="true">
                <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                  <polyline points="17 8 12 3 7 8" />
                  <line x1="12" y1="3" x2="12" y2="15" />
                </svg>
              </div>
              <h4>No Active Analysis Session</h4>
              <p>
                Upload any supported source file (Python, Java, C, or C++) to extract static software metrics,
                estimate defect probabilities with the XGBoost KC1 model, and receive targeted refactoring recommendations.
              </p>
              <button
                type="button"
                className="primary-cta-btn"
                onClick={() => navigate("/analyze")}
                aria-label="Upload and Analyze Source Code"
              >
                <span>Upload and Analyze Source Code</span>
                <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                  <path d="M5 12h14" />
                  <path d="m12 5 7 7-7 7" />
                </svg>
              </button>
            </div>
          </div>
        )}
        </section>
      </InView>

      {/* ================= NAVIGATION SHORTCUTS ================= */}
      <InView
        variants={{
          hidden: { opacity: 0, y: 40, filter: "blur(4px)" },
          visible: { opacity: 1, y: 0, filter: "blur(0px)" },
        }}
        viewOptions={{ margin: "0px 0px -60px 0px" }}
        transition={{ duration: 0.35, ease: "easeInOut" }}
      >
        <section className="dashboard-section-block">
          <div className="section-title-row">
            <div>
              <span className="section-eyebrow">MODULE EXPLORER</span>
              <h3 className="section-main-heading">Platform Capabilities</h3>
            </div>
          </div>

          <AnimatedBackground
            containerClassName="shortcuts-grid"
            className="cg-land-bento-glow"
            enableHover
          >
          <div className="shortcut-card" onClick={() => navigate("/analyze")} role="button" tabIndex={0} onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") navigate("/analyze"); }}>
            <div className="shortcut-header">
              <div className="shortcut-icon" aria-hidden="true">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                  <polyline points="17 8 12 3 7 8" />
                  <line x1="12" y1="3" x2="12" y2="15" />
                </svg>
              </div>
              <span className="shortcut-step">Step 01</span>
            </div>
            <h4>Analyze Source Code</h4>
            <p>Upload source code in Python, Java, C, or C++ and execute the unified AST and ML pipeline.</p>
            <span className="shortcut-link">
              Open Uploader
              <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                <path d="M5 12h14" />
                <path d="m12 5 7 7-7 7" />
              </svg>
            </span>
          </div>

          <div className="shortcut-card" onClick={() => navigate("/analysis")} role="button" tabIndex={0} onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") navigate("/analysis"); }}>
            <div className="shortcut-header">
              <div className="shortcut-icon purple" aria-hidden="true">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
                  <path d="m9 12 2 2 4-4" />
                </svg>
              </div>
              <span className="shortcut-step">Step 02</span>
            </div>
            <h4>AI Quality Analysis</h4>
            <p>Explore full static metrics, Halstead attributes, defect probabilities, and detected code smells.</p>
            <span className="shortcut-link">
              View Analysis
              <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                <path d="M5 12h14" />
                <path d="m12 5 7 7-7 7" />
              </svg>
            </span>
          </div>

          <div className="shortcut-card" onClick={() => navigate("/refactoring")} role="button" tabIndex={0} onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") navigate("/refactoring"); }}>
            <div className="shortcut-header">
              <div className="shortcut-icon orange" aria-hidden="true">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round">
                  <path d="m18 15-6-6-6 6" />
                  <path d="M4 4v5h5" />
                  <path d="M20 20v-5h-5" />
                  <path d="m4 9 5-5" />
                  <path d="m20 15-5 5" />
                </svg>
              </div>
              <span className="shortcut-step">Step 03</span>
            </div>
            <h4>AI Refactoring Studio</h4>
            <p>Generate cleaner, safer code candidates using Groq LLM with side-by-side diff comparison.</p>
            <span className="shortcut-link">
              Open Studio
              <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                <path d="M5 12h14" />
                <path d="m12 5 7 7-7 7" />
              </svg>
            </span>
          </div>

          <div className="shortcut-card" onClick={() => navigate("/scorecard")} role="button" tabIndex={0} onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") navigate("/scorecard"); }}>
            <div className="shortcut-header">
              <div className="shortcut-icon green" aria-hidden="true">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round">
                  <circle cx="12" cy="8" r="6" />
                  <path d="M15.477 12.89 17 22l-5-3-5 3 1.523-9.11" />
                </svg>
              </div>
              <span className="shortcut-step">Step 04</span>
            </div>
            <h4>Quality Scorecard</h4>
            <p>Progress rings, net improvement shift, and empirical before/after software verification.</p>
            <span className="shortcut-link">
              View Scorecard
              <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                <path d="M5 12h14" />
                <path d="m12 5 7 7-7 7" />
              </svg>
            </span>
          </div>

          <div className="shortcut-card" onClick={() => navigate("/reports")} role="button" tabIndex={0} onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") navigate("/reports"); }}>
            <div className="shortcut-header">
              <div className="shortcut-icon blue" aria-hidden="true">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                  <polyline points="14 2 14 8 20 8" />
                  <line x1="16" y1="13" x2="8" y2="13" />
                  <line x1="16" y1="17" x2="8" y2="17" />
                </svg>
              </div>
              <span className="shortcut-step">Step 05</span>
            </div>
            <h4>Audit Reports</h4>
            <p>Generate and download professional 7-page A4 PDF quality audit reports with vector charts.</p>
            <span className="shortcut-link">
              Download PDF
              <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                <path d="M5 12h14" />
                <path d="m12 5 7 7-7 7" />
              </svg>
            </span>
          </div>
          </AnimatedBackground>
        </section>
      </InView>

      {/* ================= HOW IT WORKS WORKFLOW ================= */}
      <InView
        variants={{
          hidden: { opacity: 0, y: 40, filter: "blur(4px)" },
          visible: { opacity: 1, y: 0, filter: "blur(0px)" },
        }}
        viewOptions={{ margin: "0px 0px -60px 0px" }}
        transition={{ duration: 0.35, ease: "easeInOut" }}
      >
        <section className="how-section" id="how-it-works">
        <div className="section-header centered">
          <span className="small-label">RESEARCH METHODOLOGY</span>
          <h2>Four Steps to Defect Prevention</h2>
        </div>

        <div className="steps">
          <div className="step">
            <div className="step-badge" aria-hidden="true">01</div>
            <h3>Ingest &amp; Parse</h3>
            <p>Upload source code in Python, Java, C, or C++ for automated AST grammar parsing.</p>
          </div>

          <div className="step">
            <div className="step-badge" aria-hidden="true">02</div>
            <h3>Measure Metrics</h3>
            <p>Extract Cyclomatic Complexity, Halstead volume, branch counts, and code size.</p>
          </div>

          <div className="step">
            <div className="step-badge" aria-hidden="true">03</div>
            <h3>Predict Defect Risk</h3>
            <p>XGBoost model trained on NASA KC1 predicts probability of defect occurrence.</p>
          </div>

          <div className="step">
            <div className="step-badge" aria-hidden="true">04</div>
            <h3>Refactor &amp; Verify</h3>
            <p>AI refactoring with re-analysis verification ensures zero quality regressions.</p>
          </div>
        </div>
        </section>
      </InView>

      {/* ================= AI EXPLANATION BLOCK ================= */}
      <InView
        variants={{
          hidden: { opacity: 0, y: 40, filter: "blur(4px)" },
          visible: { opacity: 1, y: 0, filter: "blur(0px)" },
        }}
        viewOptions={{ margin: "0px 0px -60px 0px" }}
        transition={{ duration: 0.35, ease: "easeInOut" }}
      >
        <section className="explanation">
        <div className="explanation-icon" aria-hidden="true">
          <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round">
            <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
            <path d="m9 12 2 2 4-4" />
          </svg>
        </div>
        <div>
          <span className="small-label">HYBRID DUAL-ENGINE ASSURANCE</span>
          <h3>Why can AI risk and code risk be different?</h3>
          <p>
            The machine learning engine estimates defect probabilities based on historical fault patterns
            observed in the NASA KC1 software repository, while structural AST analysis computes deterministic
            metrics such as cyclomatic complexity, Halstead effort, and branching depth.
          </p>
          <p>
            Combining both signals produces a calibrated hybrid risk assessment instead of
            relying solely on rule-based heuristics or opaque statistical estimates.
          </p>
        </div>
        </section>
      </InView>
    </div>
  );
}

