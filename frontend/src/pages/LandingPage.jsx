import React, { useState } from "react";
import { useApp } from "../context/AppContext";
import { useNavigate } from "../router/Router";
import { Dock, DockIcon, DockItem, DockLabel } from "../components/Dock";
import { ScrollProgress } from "../components/ScrollProgress";
import { AnimatedBackground } from "../components/AnimatedBackground";
import { InView } from "../components/InView";
import { TextEffect } from "../components/TextEffect";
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
  const navigate = useNavigate();
  const [previewMode, setPreviewMode] = useState("before");
  const [openFaq, setOpenFaq] = useState(0);

  const handleLaunch = () => {
    if (onEnterWorkspace) {
      onEnterWorkspace();
    }
  };

  const handleOpenAnalyze = () => {
    if (onEnterWorkspace) {
      onEnterWorkspace();
    }
    navigate("/analyze");
  };

  const dockItems = [
    {
      title: "Home",
      onClick: () => window.scrollTo({ top: 0, behavior: "smooth" }),
      icon: (
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round">
          <path d="M15 21v-8a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1v8" />
          <path d="M3 10a2 2 0 0 1 .709-1.528l7-5.999a2 2 0 0 1 2.582 0l7 5.999A2 2 0 0 1 21 10v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z" />
        </svg>
      ),
    },
    {
      title: "Pipeline",
      onClick: () => scrollToSection("pipeline"),
      icon: (
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round">
          <path d="M12 2v6" />
          <path d="m16.24 7.76-4.24 4.24-4.24-4.24" />
          <rect x="4" y="14" width="16" height="6" rx="2" />
        </svg>
      ),
    },
    {
      title: "Capabilities",
      onClick: () => scrollToSection("capabilities"),
      icon: (
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round">
          <rect width="7" height="7" x="3" y="3" rx="1" />
          <rect width="7" height="7" x="14" y="3" rx="1" />
          <rect width="7" height="7" x="14" y="14" rx="1" />
          <rect width="7" height="7" x="3" y="14" rx="1" />
        </svg>
      ),
    },
    {
      title: "Analyze Code",
      onClick: handleOpenAnalyze,
      icon: (
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round">
          <polyline points="16 18 22 12 16 6" />
          <polyline points="8 6 2 12 8 18" />
        </svg>
      ),
    },
    {
      title: "Workspace",
      onClick: handleLaunch,
      icon: (
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round">
          <path d="M22 12h-2.48a2 2 0 0 0-1.93 1.46l-2.35 8.36a.25.25 0 0 1-.48 0L9.24 2.18a.25.25 0 0 0-.48 0l-2.35 8.36A2 2 0 0 1 4.49 12H2" />
        </svg>
      ),
    },
    {
      title: "FAQ",
      onClick: () => scrollToSection("faq"),
      icon: (
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round">
          <path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z" />
          <path d="M14 2v4a2 2 0 0 0 2 2h4" />
          <path d="M10 9H8" />
          <path d="M16 13H8" />
          <path d="M16 17H8" />
        </svg>
      ),
    },
    {
      title: "Theme",
      onClick: toggleTheme,
      icon: (
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round">
          <circle cx="12" cy="12" r="4" />
          <path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41" />
        </svg>
      ),
    },
  ];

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
        <div className="cg-scroll-progress-track">
          <ScrollProgress
            springOptions={{
              stiffness: 280,
              damping: 18,
              mass: 0.3,
            }}
          />
        </div>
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
              <TextEffect
                as="span"
                preset="fade-in-blur"
                speedReveal={0.45}
                speedSegment={0.14}
              >
                Ship Zero-Defect Code
              </TextEffect>{" "}
              <TextEffect
                as="span"
                preset="fade-in-blur"
                delay={0.55}
                speedReveal={0.45}
                speedSegment={0.14}
                segmentWrapperClassName="cg-land-h1-gradient"
              >
                Before It Hits Production.
              </TextEffect>
            </h1>
            <TextEffect
              as="p"
              preset="fade-in-blur"
              delay={1.1}
              speedReveal={0.5}
              speedSegment={0.16}
              className="cg-land-sub"
            >
              Combine 21 NASA KC1 structural metrics, XGBoost defect prediction, and AST-verified AI refactoring to cut high-risk complexity in minutes—not sprint cycles.
            </TextEffect>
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
          <InView
            variants={{
              hidden: { opacity: 0, y: 48, filter: "blur(4px)" },
              visible: { opacity: 1, y: 0, filter: "blur(0px)" },
            }}
            viewOptions={{ margin: "0px 0px -80px 0px" }}
            transition={{ duration: 0.4, ease: "easeInOut" }}
          >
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
          </InView>
        </div>
      </section>

      {/* 3-STEP PIPELINE */}
      <section id="pipeline" className="cg-land-section">
        <div className="cg-land-container">
          <InView
            variants={{
              hidden: { opacity: 0, y: 48, filter: "blur(4px)" },
              visible: { opacity: 1, y: 0, filter: "blur(0px)" },
            }}
            viewOptions={{ margin: "0px 0px -80px 0px" }}
            transition={{ duration: 0.4, ease: "easeInOut" }}
          >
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
          </InView>
        </div>
      </section>

      {/* BENTO CAPABILITIES */}
      <section id="capabilities" className="cg-land-section">
        <div className="cg-land-container">
          <InView
            variants={{
              hidden: { opacity: 0, y: 48, filter: "blur(4px)" },
              visible: { opacity: 1, y: 0, filter: "blur(0px)" },
            }}
            viewOptions={{ margin: "0px 0px -80px 0px" }}
            transition={{ duration: 0.4, ease: "easeInOut" }}
          >
            <div className="cg-land-section-head">
              <span className="cg-land-kicker accent">CAPABILITIES</span>
              <h2 className="cg-land-h2">Engineered for security and quality teams.</h2>
            </div>

            <AnimatedBackground
              className="cg-land-bento-glow"
              enableHover
            >
              {CAPABILITIES.map((item, idx) => (
                <article
                  key={item.title}
                  data-id={`cap-${idx}`}
                  className={`cg-land-bento-card ${item.span}`}
                >
                  <span className="cg-land-bento-tag">{item.tag}</span>
                  <h3>{item.title}</h3>
                  <p>{item.desc}</p>
                </article>
              ))}
            </AnimatedBackground>
          </InView>
        </div>
      </section>

      {/* FAQ */}
      <section id="faq" className="cg-land-section">
        <div className="cg-land-container cg-land-faq-wrap">
          <InView
            variants={{
              hidden: { opacity: 0, y: 48, filter: "blur(4px)" },
              visible: { opacity: 1, y: 0, filter: "blur(0px)" },
            }}
            viewOptions={{ margin: "0px 0px -80px 0px" }}
            transition={{ duration: 0.4, ease: "easeInOut" }}
          >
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
          </InView>
        </div>
      </section>

      {/* BOTTOM WORKSPACE CTA */}
      <section className="cg-land-section cg-land-auth-section">
        <div className="cg-land-container" style={{ textAlign: "center", maxWidth: "720px" }}>
          <InView
            variants={{
              hidden: { opacity: 0, y: 48, filter: "blur(4px)" },
              visible: { opacity: 1, y: 0, filter: "blur(0px)" },
            }}
            viewOptions={{ margin: "0px 0px -80px 0px" }}
            transition={{ duration: 0.4, ease: "easeInOut" }}
          >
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
          </InView>
        </div>
      </section>

      <footer className="cg-land-footer">
        <div className="cg-land-container cg-land-footer-inner">
          <span>CodeGuard AI • Software Quality Assurance &amp; Defect Intelligence</span>
          <span>OWASP-Hardened Multi-Tenant Platform</span>
        </div>
      </footer>

      {/* APPLE-STYLE INTERACTIVE DOCK */}
      <div className="cg-dock-wrapper">
        <Dock>
          {dockItems.map((item) => (
            <DockItem key={item.title} onClick={item.onClick} ariaLabel={item.title}>
              <DockLabel>{item.title}</DockLabel>
              <DockIcon>{item.icon}</DockIcon>
            </DockItem>
          ))}
        </Dock>
      </div>
    </div>
  );
}
