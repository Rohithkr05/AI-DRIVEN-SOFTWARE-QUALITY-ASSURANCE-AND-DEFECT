import React, { useState } from "react";
import { Link, useLocation } from "../router/Router";
import { useApp } from "../context/AppContext";

export default function AppLayout({ children }) {
  const { pathname } = useLocation();
  const {
    theme,
    toggleTheme,
    fileName,
    language,
    analysisData,
    verificationData,
  } = useApp();

  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);

  const navItems = [
    {
      to: "/",
      label: "Dashboard",
      icon: "⊞",
      badge: null,
      desc: "Overview & quick metrics",
    },
    {
      to: "/analyze",
      label: "Analyze Source Code",
      icon: "⤒",
      badge: fileName ? "READY" : null,
      desc: "Upload & trigger analysis",
    },
    {
      to: "/analysis",
      label: "AI Quality Analysis",
      icon: "✦",
      badge: analysisData ? `${analysisData.detected_risks?.length || 0} risks` : null,
      badgeType: analysisData?.detected_risks?.length > 0 ? "warning" : "neutral",
      desc: "KC1 metrics & risk scores",
    },
    {
      to: "/refactoring",
      label: "AI Refactoring Studio",
      icon: "🪄",
      badge: analysisData ? "ACTIVE" : null,
      desc: "Groq AI code optimizer",
    },
    {
      to: "/scorecard",
      label: "Quality Scorecard",
      icon: "★",
      badge: verificationData ? "VERIFIED" : null,
      badgeType: "success",
      desc: "Multi-page improvement metrics",
    },
    {
      to: "/reports",
      label: "Audit Reports",
      icon: "📄",
      badge: "7-PAGE PDF",
      desc: "Download executive report",
    },
    // ── Phase 7: Historical Analysis ─────────────────────
    {
      to: "/projects",
      label: "Project Management",
      icon: "📁",
      badge: null,
      desc: "Create & manage projects",
      section: "Phase 7: History",
    },
    {
      to: "/history",
      label: "Analysis History",
      icon: "📋",
      badge: null,
      desc: "Browse & compare analyses",
    },
    {
      to: "/intelligence",
      label: "Project Intelligence",
      icon: "📈",
      badge: null,
      desc: "Quality trends & insights",
    },
    {
      to: "/refactor-history",
      label: "Refactoring History",
      icon: "🔁",
      badge: null,
      desc: "Refactoring events log",
    },
    // ── Phase 8: Quality Recommendations ──────────────────
    {
      to: "/recommendations",
      label: "Intelligent Recommendations",
      icon: "💡",
      badge: "OPTIMIZE",
      badgeType: "accent",
      desc: "Actionable remediation & plan",
      section: "Phase 8: Intelligence",
    },
  ];

  const overallRisk = analysisData?.hybrid_analysis?.final_risk_level || null;

  return (
    <div className={`app app-multi-page ${theme}-theme`} data-theme={theme}>
      {/* ================= TOP PERSISTENT NAVBAR ================= */}
      <header className="navbar app-top-navbar" role="banner">
        <div className="navbar-left">
          <button
            type="button"
            className="sidebar-toggle-btn"
            onClick={() => setSidebarCollapsed(!sidebarCollapsed)}
            aria-label="Toggle navigation sidebar"
            title="Toggle sidebar"
          >
            ☰
          </button>

          <Link to="/" className="brand">
            <div className="brand-icon" aria-hidden="true">◆</div>
            <div>
              <h1 className="brand-title">CodeGuard AI</h1>
              <span className="brand-subtitle">Software Quality Assurance &amp; Defect Intelligence</span>
            </div>
          </Link>
        </div>

        {/* Center Target Status */}
        <div className="navbar-center-status">
          {fileName ? (
            <div className="navbar-target-pill">
              <span className="target-dot green" aria-hidden="true"></span>
              <span className="target-label">Target:</span>
              <code className="target-file">{fileName}</code>
              <span className="target-lang">({language})</span>
              {overallRisk && (
                <span className={`target-risk-tag ${overallRisk.toLowerCase()}`}>
                  {overallRisk} RISK
                </span>
              )}
            </div>
          ) : (
            <div className="navbar-target-pill idle">
              <span className="target-dot gray" aria-hidden="true"></span>
              <span className="target-label">Session:</span>
              <span className="target-idle-text">Ready for source code upload</span>
            </div>
          )}
        </div>

        {/* Right Actions */}
        <div className="nav-actions">
          <button
            type="button"
            className="theme-toggle-btn"
            onClick={toggleTheme}
            aria-label={`Switch to ${theme === "dark" ? "Light" : "Dark"} mode`}
            title={`Switch to ${theme === "dark" ? "Light" : "Dark"} mode`}
          >
            {theme === "dark" ? (
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                <circle cx="12" cy="12" r="5" />
                <line x1="12" y1="1" x2="12" y2="3" />
                <line x1="12" y1="21" x2="12" y2="23" />
                <line x1="4.22" y1="4.22" x2="5.64" y2="5.64" />
                <line x1="18.36" y1="18.36" x2="19.78" y2="19.78" />
                <line x1="1" y1="12" x2="3" y2="12" />
                <line x1="21" y1="12" x2="23" y2="12" />
                <line x1="4.22" y1="19.78" x2="5.64" y2="18.36" />
                <line x1="18.36" y1="5.64" x2="19.78" y2="4.22" />
              </svg>
            ) : (
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z" />
              </svg>
            )}
          </button>

          <Link to="/analyze" className="nav-button header-cta-btn">
            <span>⚡ Analyze Code</span>
          </Link>
        </div>
      </header>

      {/* ================= MAIN APPLICATION BODY ================= */}
      <div className={`app-body-container ${sidebarCollapsed ? "sidebar-collapsed" : ""}`}>
        {/* PERSISTENT APPLICATION SIDEBAR */}
        <aside className="app-main-sidebar" aria-label="Main Application Navigation">
          <div className="sidebar-nav-header">
            <span className="sidebar-heading">MAIN MENU</span>
          </div>

          <nav className="app-sidebar-nav">
            {navItems.map((item) => {
              const isActive = pathname === item.to;
              return (
                <React.Fragment key={item.to}>
                  {item.section && (
                    <div className="sidebar-section-divider">
                      <span>{item.section}</span>
                    </div>
                  )}
                  <Link
                    to={item.to}
                    className={`app-sidebar-link ${isActive ? "active" : ""}`}
                  >
                    <span className="app-sidebar-icon" aria-hidden="true">
                      {item.icon}
                    </span>
                    <div className="app-sidebar-text">
                      <span className="app-sidebar-label">{item.label}</span>
                      <span className="app-sidebar-desc">{item.desc}</span>
                    </div>
                    {item.badge && (
                      <span className={`app-sidebar-badge ${item.badgeType || "neutral"}`}>
                        {item.badge}
                      </span>
                    )}
                    {isActive && <span className="active-rail-indicator" aria-hidden="true" />}
                  </Link>
                </React.Fragment>
              );
            })}
          </nav>

          {/* SIDEBAR FOOTER: SYSTEM STATUS & QUICK INFO */}
          <div className="app-sidebar-footer">
            <div className="system-status-box">
              <div className="status-row">
                <span className="status-bullet online" />
                <span className="status-title">XGBoost KC1 Model: Active</span>
              </div>
              <div className="status-row">
                <span className="status-bullet online" />
                <span className="status-title">Groq LLM Service: Online</span>
              </div>
              <div className="status-row">
                <span className={`status-bullet ${verificationData ? "online" : "idle"}`} />
                <span className="status-title">
                  Verification: {verificationData ? "Verified" : "Standby"}
                </span>
              </div>
            </div>

            <div className="sidebar-version-tag">
              CodeGuard AI v2.6 • Research Edition
            </div>
          </div>
        </aside>

        {/* ROUTE PAGE VIEWPORT (ONLY active page is mounted and rendered here) */}
        <main className="app-route-viewport" id="main-content" role="main">
          {children}
        </main>
      </div>
    </div>
  );
}
