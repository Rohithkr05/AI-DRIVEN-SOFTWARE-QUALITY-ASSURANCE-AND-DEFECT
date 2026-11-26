import React, { useState } from "react";
import { useApp } from "../context/AppContext";
import "./LandingPage.css";

const PIPELINE_STEPS = [
  {
    num: "01",
    title: "Upload & Extract 21 KC1 Metrics",
    desc: "Stream Python, Java, C, C++, JavaScript, HTML, or CSS files up to 2 MB. Extracts McCabe cyclomatic complexity, Halstead volume, and branch density in milliseconds.",
  },
  {
    num: "02",
    title: "Hybrid ML + Structural Risk Scoring",
    desc: "Combines XGBoost defect probability (0.60 threshold) with deterministic structural risk rules to isolate exact complexity hotspots and prioritized remediations.",
  },
  {
    num: "03",
    title: "Groq AI Refactor & AST Verification",
    desc: "Restructures deeply nested functions via Llama 3.3 70B with automatic circuit-breaker fallback, AST/syntax verification, and 7-page PDF audit export.",
  },
];

const CAPABILITIES = [
  {
    tag: "HYBRID ENGINE",
    title: "XGBoost + Deterministic Risk",
    desc: "Trained on NASA KC1 defect telemetry and calibrated with structural complexity thresholds so high-risk branches never slip through.",
    span: "wide",
  },
  {
    tag: "7 LANGUAGES",
    title: "Multi-Language Extractors",
    desc: "Python, Java, C, C++, JavaScript, HTML, and CSS parsed with language-native AST and token analyzers.",
    span: "normal",
  },
  {
    tag: "ZERO-TRUST",
    title: "Hardened Multi-Tenant Security",
    desc: "In-memory JWT access tokens, HttpOnly refresh cookies, CSRF protection, and strict per-user SQLite isolation.",
    span: "normal",
  },
  {
    tag: "INTELLIGENCE",
    title: "Trend Tracking & 7-Page PDFs",
    desc: "Compare historical snapshots, monitor project quality velocity, and download executive audit reports.",
    span: "wide",
  },
];

const FAQS = [
  {
    q: "Is my uploaded source code stored or shared?",
    a: "Uploaded files are streamed with UUID prefixes, validated against binary signatures, analyzed in isolation, and immediately deleted from temporary storage.",
  },
  {
    q: "What happens if the external Groq AI service is unavailable?",
    a: "A built-in circuit breaker fails fast after repeated transient errors and engages a deterministic local fallback that preserves your source code safely.",
  },
  {
    q: "Which programming languages are supported?",
    a: "CodeGuard AI analyzes Python (.py), Java (.java), C (.c), C++ (.cpp, .cc, .cxx), JavaScript (.js, .jsx, .mjs, .cjs), HTML, and CSS.",
  },
  {
    q: "How does authentication protect my workspace?",
    a: "Access tokens live strictly in React memory (never localStorage), backed by HttpOnly SameSite refresh cookies, server-side revocation on logout, and per-user data isolation.",
  },
];

export default function LandingPage({ onEnterWorkspace }) {
  const { theme, toggleTheme } = useApp();
  const [previewMode, setPreviewMode] = useState("before");
  const [openFaq, setOpenFaq] = useState(0);

  const handleLaunch = () => {
    if (onEnterWorkspace) {
      onEnterWorkspace();
    }
  };

  const scrollToSection = (id) => {
    const el = document.getElementById(id);
    if (el) {
      el.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  };

  return (
    <div className={`cg-landing ${theme === "light" ? "cg-landing-light" : "cg-landing-dark"}`} data-theme={theme}>
      {/* TOP NAVIGATION */}
      <header className="cg-land-nav">
        <div className="cg-land-nav-inner">
          <div className="cg-land-brand">
            <div className="cg-land-logo" aria-hidden="true">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="m12 2 8 4.5v7c0 5-3.5 9-8 10.5-4.5-1.5-8-5.5-8-10.5v-7Z" />
                <path d="m9 12 2 2 4-4" />
              </svg>
            </div>
            <span className="cg-land-brand-name">CodeGuard AI</span>
          </div>

          <nav className="cg-land-links" aria-label="Landing Navigation">
            <button type="button" className="cg-land-link" onClick={() => scrollToSection("pipeline")}>
              Pipeline
            </button>
            <button type="button" className="cg-land-link" onClick={() => scrollToSection("capabilities")}>
              Capabilities
            </button>
            <button type="button" className="cg-land-link" onClick={() => scrollToSection("faq")}>
              FAQ
            </button>
          </nav>

          <div className="cg-land-nav-actions">
            <button
              type="button"
              className="cg-land-theme-btn"
              onClick={toggleTheme}
              aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
              title="Toggle theme"
            >
              {theme === "dark" ? (
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <circle cx="12" cy="12" r="4" />
                  <path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41" />
                </svg>
              ) : (
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z" />
                </svg>
              )}
            </button>
            <button
              type="button"
              className="cg-land-cta-sm"
              onClick={handleLaunch}
            >
              Launch Workspace
            </button>
          </div>
        </div>
      </header>

      {/* HERO SECTION */}
      <section className="cg-land-hero">
        <div className="cg-land-container cg-land-hero-grid">
          <div className="cg-land-hero-copy">
            <div className="cg-land-eyebrow">
              <span className="cg-land-dot" />
              NASA KC1 + XGBOOST + GROQ LLAMA 3.3
            </div>
            <h1 className="cg-land-h1">
              Ship Zero-Defect Code{" "}
              <span className="cg-land-h1-gradient">Before It Hits Production.</span>
            </h1>
            <p className="cg-land-sub">
              Combine 21 NASA KC1 structural metrics, XGBoost defect prediction, and AST-verified AI refactoring to cut high-risk complexity in minutes—not sprint cycles.
            </p>
            <div className="cg-land-hero-ctas">
              <button
                type="button"
                className="cg-land-btn-primary"
                onClick={handleLaunch}
              >
                Start Free Code Audit
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M5 12h14" />
                  <path d="m12 5 7 7-7 7" />
                </svg>
              </button>
              <button
                type="button"
                className="cg-land-btn-secondary"
                onClick={() => scrollToSection("pipeline")}
              >
                Inspect 3-Step Pipeline
              </button>
            </div>
            <div className="cg-land-proof-strip">
              <span>7 Languages</span>
              <span className="cg-land-sep">•</span>
              <span>21 KC1 Metrics</span>
              <span className="cg-land-sep">•</span>
              <span>7-Page PDF Reports</span>
            </div>
          </div>

          {/* INTERACTIVE TELEMETRY PREVIEW */}
          <div className="cg-land-preview-card">
            <div className="cg-land-preview-header">
              <div className="cg-land-preview-file">
                <span className="cg-land-dot green" />
                <code>payment_processor.py</code>
              </div>
              <div className="cg-land-preview-toggle" role="tablist" aria-label="Code preview state">
                <button
                  type="button"
                  role="tab"
                  aria-selected={previewMode === "before"}
                  className={previewMode === "before" ? "active" : ""}
                  onClick={() => setPreviewMode("before")}
                >
                  Before
                </button>
                <button
                  type="button"
                  role="tab"
                  aria-selected={previewMode === "after"}
                  className={previewMode === "after" ? "active" : ""}
                  onClick={() => setPreviewMode("after")}
                >
                  After AI Refactor
                </button>
              </div>
            </div>

            <div className="cg-land-metrics-row">
              <div className="cg-land-metric">
                <span className="cg-land-metric-label">Cyclomatic v(g)</span>
                <span className={`cg-land-metric-val ${previewMode === "before" ? "warn" : "good"}`}>
                  {previewMode === "before" ? "18" : "4"}
                </span>
              </div>
              <div className="cg-land-metric">
                <span className="cg-land-metric-label">AI Defect Prob</span>
                <span className={`cg-land-metric-val ${previewMode === "before" ? "warn" : "good"}`}>
                  {previewMode === "before" ? "74.2%" : "8.6%"}
                </span>
              </div>
              <div className="cg-land-metric">
                <span className="cg-land-metric-label">Risk Verdict</span>
                <span className={`cg-land-risk-pill ${previewMode === "before" ? "high" : "low"}`}>
                  {previewMode === "before" ? "HIGH RISK" : "LOW RISK"}
                </span>
              </div>
            </div>

            <pre className="cg-land-code-box">
              <code>
                {previewMode === "before"
                  ? `def process_tx(tx, user, rules):
  if tx and tx.active:
    if user.tier == "PRO":
      if tx.amount > 1000:
        if rules.check(tx):
          return settle(tx)
  return reject(tx)`
                  : `def process_tx(tx, user, rules):
  if not (tx and tx.active):
    return reject(tx)
  if user.tier != "PRO" or tx.amount <= 1000:
    return reject(tx)
  return settle(tx) if rules.check(tx) else reject(tx)`}
              </code>
            </pre>
          </div>
        </div>
      </section>

      {/* PROBLEM VS SOLUTION */}
      <section className="cg-land-section cg-land-contrast">
        <div className="cg-land-container">
          <div className="cg-land-contrast-grid">
            <div className="cg-land-contrast-box problem">
              <span className="cg-land-kicker">THE GAP</span>
              <h2>Syntax linters miss defect-prone complexity.</h2>
              <p>
                Traditional style checkers flag formatting, not whether deeply nested branches and Halstead volume spikes correlate with production defects.
              </p>
            </div>
            <div className="cg-land-contrast-box solution">
              <span className="cg-land-kicker accent">THE CODEGUARD MODEL</span>
              <h2>Statistical ML meets AST-verified refactoring.</h2>
              <p>
                CodeGuard AI scores defect probability with XGBoost, explains the exact structural drivers, and verifies refactored output before you merge.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* 3-STEP PIPELINE */}
      <section id="pipeline" className="cg-land-section">
        <div className="cg-land-container">
          <div className="cg-land-section-head">
            <span className="cg-land-kicker accent">3-STEP MECHANISM</span>
            <h2 className="cg-land-h2">From raw source file to verified audit report.</h2>
          </div>

          <div className="cg-land-steps-grid">
            {PIPELINE_STEPS.map((step) => (
              <article key={step.num} className="cg-land-step-card">
                <span className="cg-land-step-num">{step.num}</span>
                <h3>{step.title}</h3>
                <p>{step.desc}</p>
              </article>
            ))}
          </div>
        </div>
      </section>

      {/* BENTO CAPABILITIES */}
      <section id="capabilities" className="cg-land-section">
        <div className="cg-land-container">
          <div className="cg-land-section-head">
            <span className="cg-land-kicker accent">CAPABILITIES</span>
            <h2 className="cg-land-h2">Engineered for security and quality teams.</h2>
          </div>

          <div className="cg-land-bento">
            {CAPABILITIES.map((item) => (
              <article key={item.title} className={`cg-land-bento-card ${item.span}`}>
                <span className="cg-land-bento-tag">{item.tag}</span>
                <h3>{item.title}</h3>
                <p>{item.desc}</p>
              </article>
            ))}
          </div>
        </div>
      </section>

      {/* FAQ */}
      <section id="faq" className="cg-land-section">
        <div className="cg-land-container cg-land-faq-wrap">
          <div className="cg-land-section-head">
            <span className="cg-land-kicker accent">FAQ</span>
            <h2 className="cg-land-h2">Common engineering questions.</h2>
          </div>

          <div className="cg-land-faq-list">
            {FAQS.map((item, idx) => {
              const isOpen = openFaq === idx;
              return (
                <div key={item.q} className={`cg-land-faq-item ${isOpen ? "open" : ""}`}>
                  <button
                    type="button"
                    className="cg-land-faq-q"
                    aria-expanded={isOpen}
                    onClick={() => setOpenFaq(isOpen ? -1 : idx)}
                  >
                    <span>{item.q}</span>
                    <span className="cg-land-faq-icon" aria-hidden="true">
                      {isOpen ? "−" : "+"}
                    </span>
                  </button>
                  {isOpen && <p className="cg-land-faq-a">{item.a}</p>}
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* BOTTOM WORKSPACE CTA */}
      <section className="cg-land-section cg-land-auth-section">
        <div className="cg-land-container" style={{ textAlign: "center", maxWidth: "720px" }}>
          <span className="cg-land-kicker accent">READY TO ANALYZE</span>
          <h2 className="cg-land-h2" style={{ marginBottom: "14px" }}>
            Audit your first source file in under 60 seconds.
          </h2>
          <p className="cg-land-sub" style={{ margin: "0 auto 28px" }}>
            Jump straight into the CodeGuard AI workspace to extract 21 NASA KC1 metrics, run XGBoost defect prediction, and verify AI-refactored code.
          </p>
          <button
            type="button"
            className="cg-land-btn-primary"
            onClick={handleLaunch}
          >
            Launch CodeGuard Workspace
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M5 12h14" />
              <path d="m12 5 7 7-7 7" />
            </svg>
          </button>
        </div>
      </section>

      <footer className="cg-land-footer">
        <div className="cg-land-container cg-land-footer-inner">
          <span>CodeGuard AI • Software Quality Assurance &amp; Defect Intelligence</span>
          <span>OWASP-Hardened Multi-Tenant Platform</span>
        </div>
      </footer>
    </div>
  );
}
