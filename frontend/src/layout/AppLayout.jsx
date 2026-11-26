import React, { useState } from "react";
import { Link, useLocation, useNavigate } from "../router/Router";
import { useApp } from "../context/AppContext";
import { useAuth } from "../context/AuthContext";
import { ScrollProgress } from "../components/ScrollProgress";
import { InView } from "../components/InView";
import { Dock, DockIcon, DockItem, DockLabel } from "../components/Dock";
import LandingPage from "../pages/LandingPage";

export default function AppLayout({ children }) {
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const { user, isAuthenticated, logout } = useAuth();
  const {
    theme,
    toggleTheme,
    fileName,
    language,
    analysisData,
    verificationData,
  } = useApp();

  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [enteredWorkspace, setEnteredWorkspace] = useState(() => pathname !== "/");

  const navItems = [
    {
      to: "/",
      label: "Dashboard",
      icon: (
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <rect width="7" height="9" x="3" y="3" rx="1" />
          <rect width="7" height="5" x="14" y="3" rx="1" />
          <rect width="7" height="9" x="14" y="12" rx="1" />
          <rect width="7" height="5" x="3" y="16" rx="1" />
        </svg>
      ),
      badge: null,
      desc: "Overview & quick metrics",
    },
    {
      to: "/analyze",
      label: "Analyze Source Code",
      icon: (
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
          <polyline points="17 8 12 3 7 8" />
          <line x1="12" y1="3" x2="12" y2="15" />
        </svg>
      ),
      badge: fileName ? "READY" : null,
      desc: "Upload & trigger analysis",
    },
    {
      to: "/analysis",
      label: "AI Quality Analysis",
      icon: (
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
          <path d="m9 12 2 2 4-4" />
        </svg>
      ),
      badge: analysisData ? `${analysisData.detected_risks?.length || 0} risks` : null,
      badgeType: analysisData?.detected_risks?.length > 0 ? "warning" : "neutral",
      desc: "KC1 metrics & risk scores",
    },
    {
      to: "/refactoring",
      label: "AI Refactoring Studio",
      icon: (
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <path d="m18 15-6-6-6 6" />
          <path d="M4 4v5h5" />
          <path d="M20 20v-5h-5" />
          <path d="m4 9 5-5" />
          <path d="m20 15-5 5" />
        </svg>
      ),
      badge: analysisData ? "ACTIVE" : null,
      desc: "Groq AI code optimizer",
    },
    {
      to: "/scorecard",
      label: "Quality Scorecard",
      icon: (
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <circle cx="12" cy="8" r="6" />
          <path d="M15.477 12.89 17 22l-5-3-5 3 1.523-9.11" />
        </svg>
      ),
      badge: verificationData ? "VERIFIED" : null,
      badgeType: "success",
      desc: "Multi-page improvement metrics",
    },
    {
      to: "/reports",
      label: "Audit Reports",
      icon: (
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
          <polyline points="14 2 14 8 20 8" />
          <line x1="16" y1="13" x2="8" y2="13" />
          <line x1="16" y1="17" x2="8" y2="17" />
          <polyline points="10 9 9 9 8 9" />
        </svg>
      ),
      badge: "7-PAGE PDF",
      desc: "Download executive report",
    },
    // ── Phase 7: Historical Analysis ─────────────────────
    {
      to: "/projects",
      label: "Project Management",
      icon: (
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <path d="M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z" />
        </svg>
      ),
      badge: null,
      desc: "Create & manage projects",
      section: "Phase 7: History",
    },
    {
      to: "/history",
      label: "Analysis History",
      icon: (
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <circle cx="12" cy="12" r="10" />
          <polyline points="12 6 12 12 16 14" />
        </svg>
      ),
      badge: null,
      desc: "Browse & compare analyses",
    },
    {
      to: "/intelligence",
      label: "Project Intelligence",
      icon: (
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <polyline points="22 7 13.5 15.5 8.5 10.5 2 17" />
          <polyline points="16 7 22 7 22 13" />
        </svg>
      ),
      badge: null,
      desc: "Quality trends & insights",
    },
    {
      to: "/refactor-history",
      label: "Refactoring History",
      icon: (
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8" />
          <path d="M21 3v5h-5" />
          <path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16" />
          <path d="M8 16H3v5" />
        </svg>
      ),
      badge: null,
      desc: "Refactoring events log",
    },
    // ── Phase 8: Quality Recommendations ──────────────────
    {
      to: "/recommendations",
      label: "Intelligent Recommendations",
      icon: (
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <path d="M9 18h6" />
          <path d="M10 22h4" />
          <path d="M15.09 14c.18-.98.65-1.74 1.41-2.5A4.65 4.65 0 0 0 18 8 6 6 0 0 0 6 8c0 1 .23 2.23 1.5 3.5A4.61 4.61 0 0 1 8.91 14" />
        </svg>
      ),
      badge: "OPTIMIZE",
      badgeType: "accent",
      desc: "Actionable remediation & plan",
      section: "Phase 8: Intelligence",
    },
  ];

  const overallRisk = analysisData?.hybrid_analysis?.final_risk_level || null;

  if (!enteredWorkspace && pathname === "/") {
    return <LandingPage onEnterWorkspace={() => setEnteredWorkspace(true)} />;
  }

  const appDockItems = [
    {
      title: "Landing",
      onClick: () => {
        navigate("/");
        setEnteredWorkspace(false);
        window.scrollTo({ top: 0, behavior: "smooth" });
      },
      icon: (
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round">
          <path d="M15 21v-8a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1v8" />
          <path d="M3 10a2 2 0 0 1 .709-1.528l7-5.999a2 2 0 0 1 2.582 0l7 5.999A2 2 0 0 1 21 10v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z" />
        </svg>
      ),
    },
    {
      title: "Dashboard",
      onClick: () => navigate("/"),
      icon: (
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round">
          <rect width="7" height="9" x="3" y="3" rx="1" />
          <rect width="7" height="5" x="14" y="3" rx="1" />
          <rect width="7" height="9" x="14" y="12" rx="1" />
          <rect width="7" height="5" x="3" y="16" rx="1" />
        </svg>
      ),
    },
    {
      title: "Analyze",
      onClick: () => navigate("/analyze"),
      icon: (
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round">
          <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
          <polyline points="17 8 12 3 7 8" />
          <line x1="12" y1="3" x2="12" y2="15" />
        </svg>
      ),
    },
    {
      title: "Quality",
      onClick: () => navigate("/analysis"),
      icon: (
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round">
          <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
          <path d="m9 12 2 2 4-4" />
        </svg>
      ),
    },
    {
      title: "Refactor",
      onClick: () => navigate("/refactoring"),
      icon: (
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round">
          <polyline points="16 18 22 12 16 6" />
          <polyline points="8 6 2 12 8 18" />
        </svg>
      ),
    },
    {
      title: "Scorecard",
      onClick: () => navigate("/scorecard"),
      icon: (
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round">
          <circle cx="12" cy="8" r="6" />
          <path d="M15.477 12.89 17 22l-5-3-5 3 1.523-9.11" />
        </svg>
      ),
    },
    {
      title: "Reports",
      onClick: () => navigate("/reports"),
      icon: (
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round">
          <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
          <polyline points="14 2 14 8 20 8" />
          <line x1="16" y1="13" x2="8" y2="13" />
          <line x1="16" y1="17" x2="8" y2="17" />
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

  return (
    <div className={`app app-multi-page ${theme}-theme`} data-theme={theme}>
      {/* ================= TOP PERSISTENT NAVBAR ================= */}
      <header className="navbar app-top-navbar" role="banner">
        <div className="cg-scroll-progress-track">
          <ScrollProgress
            springOptions={{
              stiffness: 280,
              damping: 18,
              mass: 0.3,
            }}
          />
        </div>
        <div className="navbar-left">
          <button
            type="button"
            className="sidebar-toggle-btn"
            onClick={() => setSidebarCollapsed(!sidebarCollapsed)}
            aria-label="Toggle navigation sidebar"
            title="Toggle sidebar"
          >
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <line x1="4" x2="20" y1="6" y2="6" />
              <line x1="4" x2="20" y1="12" y2="12" />
              <line x1="4" x2="20" y1="18" y2="18" />
            </svg>
          </button>

          <Link to="/" className="brand">
            <div className="brand-icon" aria-hidden="true">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="m12 2 8 4.5v7c0 5-3.5 9-8 10.5-4.5-1.5-8-5.5-8-10.5v-7Z" />
                <path d="m9 12 2 2 4-4" />
              </svg>
            </div>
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
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="M13 2 3 14h9l-1 8 10-12h-9l1-8z" />
            </svg>
            <span>Analyze Code</span>
          </Link>

          {isAuthenticated && user && (
            <div className="header-user-profile" title={`Signed in as ${user.email} (${user.role})`}>
              <div className="user-avatar-circle">
                {(user.full_name || user.email || "U").charAt(0).toUpperCase()}
              </div>
              <div className="user-details-column">
                <span className="user-email-text">{user.full_name || user.email}</span>
                <span className="user-role-pill">{user.role}</span>
              </div>
              <button
                type="button"
                className="user-logout-btn"
                onClick={logout}
                title="Log Out"
                aria-label="Log Out"
              >
                <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" />
                  <polyline points="16 17 21 12 16 7" />
                  <line x1="21" y1="12" x2="9" y2="12" />
                </svg>
              </button>
            </div>
          )}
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
          <InView
            key={pathname}
            variants={{
              hidden: { opacity: 0, y: 24, filter: "blur(4px)" },
              visible: { opacity: 1, y: 0, filter: "blur(0px)" },
            }}
            viewOptions={{ margin: "0px 0px 0px 0px", amount: 0 }}
            transition={{ duration: 0.3, ease: "easeInOut" }}
          >
            {children}
          </InView>
        </main>
      </div>

      {/* FLOATING INTERACTIVE DOCK ACROSS ALL WORKSPACE PAGES */}
      <div className="cg-dock-wrapper">
        <Dock>
          {appDockItems.map((item) => (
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
