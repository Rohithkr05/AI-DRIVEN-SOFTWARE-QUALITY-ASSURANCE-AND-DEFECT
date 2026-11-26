import React, { useState } from "react";
import { generatePdfAuditReport } from "../utils/pdfAuditReport";

import OverviewPage from "./scorecard/OverviewPage";
import QualityComparisonPage from "./scorecard/QualityComparisonPage";
import ImprovementsPage from "./scorecard/ImprovementsPage";
import VerificationPage from "./scorecard/VerificationPage";
import RiskAssessmentPage from "./scorecard/RiskAssessmentPage";
import AuditReportPage from "./scorecard/AuditReportPage";

/**
 * CodeGuard AI - Multi-Page Quality Improvement Scorecard (Phase 6)
 *
 * Professional multi-page analytics dashboard with persistent sidebar navigation:
 * - PAGE 1: Overview (selectedPage === "overview")
 * - PAGE 2: Quality Comparison (selectedPage === "comparison")
 * - PAGE 3: Improvements & Regressions (selectedPage === "improvements")
 * - PAGE 4: Verification Report (selectedPage === "verification")
 * - PAGE 5: Risk Assessment (selectedPage === "risk")
 * - PAGE 6: Audit Report & PDF (selectedPage === "audit")
 *
 * ONLY the currently selected page component is mounted and rendered.
 * No CSS display:none tricks. No stacked pages.
 */

/**
 * Calculate the project-specific Quality Improvement Index (QII).
 */
export function calculateQualityIndex({
  defectProbability,
  structuralRisk,
  cyclomaticComplexity,
}) {
  const components = [];

  // Component 1: Defect Freedom (Weight: 40%)
  if (typeof defectProbability === "number" && !isNaN(defectProbability) && defectProbability >= 0) {
    const clampedProb = Math.max(0, Math.min(1, defectProbability));
    const score = (1 - clampedProb) * 100;
    components.push({
      key: "defect_safety",
      name: "Defect Safety",
      score,
      baseWeight: 0.40,
      description: "Inverse defect probability derived from KC1 XGBoost model.",
    });
  }

  // Component 2: Structural Soundness (Weight: 35%)
  if (typeof structuralRisk === "number" && !isNaN(structuralRisk) && structuralRisk >= 0) {
    const clampedRisk = Math.max(0, Math.min(1, structuralRisk));
    const score = (1 - clampedRisk) * 100;
    components.push({
      key: "structural_soundness",
      name: "Structural Soundness",
      score,
      baseWeight: 0.35,
      description: "Inverse structural risk score from static rule engine.",
    });
  }

  // Component 3: Complexity Control (Weight: 25%)
  if (typeof cyclomaticComplexity === "number" && !isNaN(cyclomaticComplexity) && cyclomaticComplexity >= 1) {
    const normalized = Math.max(0, Math.min(1, (Math.min(cyclomaticComplexity, 25) - 1) / 24));
    const score = (1 - normalized) * 100;
    components.push({
      key: "complexity_control",
      name: "Complexity Control",
      score,
      baseWeight: 0.25,
      description: "Bounded cyclomatic complexity normalized against 25-path scale.",
    });
  }

  if (components.length < 2) {
    return null;
  }

  const totalAvailableWeight = components.reduce((acc, c) => acc + c.baseWeight, 0);
  const weightedSum = components.reduce((acc, c) => acc + c.score * c.baseWeight, 0);
  const finalIndex = weightedSum / totalAvailableWeight;

  return {
    index: finalIndex,
    display: finalIndex.toFixed(1),
    components: components.map((c) => ({
      key: c.key,
      name: c.name,
      score: c.score,
      displayScore: c.score.toFixed(1),
      effectiveWeight: `${((c.baseWeight / totalAvailableWeight) * 100).toFixed(0)}%`,
      description: c.description,
    })),
  };
}

export default function QualityScorecard({
  verificationData,
  originalCode = "",
  refactoredCode = "",
  filename = "source_file.py",
  language = "Python",
  detectedRisks = [],
  recommendedActions = [],
}) {
  // Navigation state: "overview" | "comparison" | "improvements" | "verification" | "risk" | "audit"
  const [selectedPage, setSelectedPage] = useState("overview");
  const [pdfGenerating, setPdfGenerating] = useState(false);
  const [pdfFeedback, setPdfFeedback] = useState(null);

  if (!verificationData || !verificationData.success) {
    return null;
  }

  const {
    overall_verification_status = "NOT RUN",
    metric_comparison = {},
    verification_checks = {},
    improvements = [],
    regressions = [],
    unchanged_metrics = [],
  } = verificationData;

  // 1. Calculate Quality Indices
  const origIndexData = calculateQualityIndex({
    defectProbability: metric_comparison.original_defect_probability,
    structuralRisk: metric_comparison.original_structural_risk,
    cyclomaticComplexity: metric_comparison.original_complexity,
  });

  const refIndexData = calculateQualityIndex({
    defectProbability: metric_comparison.refactored_defect_probability,
    structuralRisk: metric_comparison.refactored_structural_risk,
    cyclomaticComplexity: metric_comparison.refactored_complexity,
  });

  const hasIndices = origIndexData !== null && refIndexData !== null;
  const indexDelta = hasIndices ? refIndexData.index - origIndexData.index : null;

  // Determine overall status
  let overallOutcome = "UNCHANGED";
  if (hasIndices) {
    if (indexDelta > 0.5) {
      overallOutcome = "IMPROVED";
    } else if (indexDelta < -0.5) {
      overallOutcome = "REGRESSED";
    } else {
      overallOutcome = "UNCHANGED";
    }
  } else {
    overallOutcome = "DATA INSUFFICIENT";
  }

  // 2. Structural Quality (Inverse structural risk, 0-100)
  const origStructQuality = metric_comparison.original_structural_risk !== undefined
    ? (1 - metric_comparison.original_structural_risk) * 100
    : 50;
  const refStructQuality = metric_comparison.refactored_structural_risk !== undefined
    ? (1 - metric_comparison.refactored_structural_risk) * 100
    : 50;
  const structQualityDelta = refStructQuality - origStructQuality;

  // 3. Maintainability Health Indicator
  const calcMaintHealth = (cc, structRisk) => {
    if (cc === undefined && structRisk === undefined) return 50;
    const ccNorm = cc !== undefined ? Math.max(0, 1 - (Math.min(cc, 25) - 1) / 24) * 100 : 50;
    const structNorm = structRisk !== undefined ? Math.max(0, (1 - structRisk) * 100) : 50;
    return (ccNorm + structNorm) / 2;
  };
  const origMaint = calcMaintHealth(metric_comparison.original_complexity, metric_comparison.original_structural_risk);
  const refMaint = calcMaintHealth(metric_comparison.refactored_complexity, metric_comparison.refactored_structural_risk);
  const maintDelta = refMaint - origMaint;

  // Safeguards
  const syntaxCheck = verification_checks?.syntax_compilation;
  const syntaxFailed = syntaxCheck?.status === "FAILED";
  const finalRiskIsHigh = metric_comparison?.refactored_final_risk_level === "HIGH";
  const hasRegressions = regressions && regressions.length > 0;

  // PDF Audit Report Generation Handler
  const handleDownloadPdfReport = async () => {
    try {
      setPdfGenerating(true);
      setPdfFeedback(null);

      generatePdfAuditReport({
        verificationData,
        origIndexData,
        refIndexData,
        indexDelta,
        overallOutcome,
        filename: filename || verificationData.filename,
        language: language || verificationData.language,
      });

      setPdfFeedback("7-Page PDF Quality Audit Report generated and downloaded successfully!");
      setTimeout(() => setPdfFeedback(null), 4000);
    } catch (err) {
      console.error("Failed to generate PDF audit report:", err);
      setPdfFeedback("Error creating PDF audit report: " + err.message);
    } finally {
      setPdfGenerating(false);
    }
  };

  // Navigation Items
  const navItems = [
    { id: "overview", label: "Overview", pageNum: "1", icon: "📊" },
    { id: "comparison", label: "Quality Comparison", pageNum: "2", icon: "⚖" },
    { id: "improvements", label: "Improvements & Regressions", pageNum: "3", icon: "📈", badge: improvements.length },
    { id: "verification", label: "Verification Report", pageNum: "4", icon: "🛡" },
    { id: "risk", label: "Risk Assessment", pageNum: "5", icon: "⚡" },
    { id: "audit", label: "Audit Report (PDF)", pageNum: "6", icon: "📄" },
  ];

  return (
    <section className="panel quality-scorecard-panel multi-page-dashboard" id="quality-scorecard" aria-label="Quality Improvement Scorecard Dashboard">
      {/* ================= SCORECARD TOP BAR ================= */}
      <div className="scorecard-top-bar">
        <div className="top-bar-left">
          <div className="scorecard-badge-icon" aria-hidden="true">★</div>
          <div>
            <div className="scorecard-eyebrow">PHASE 6 MULTI-PAGE SCORECARD</div>
            <h3 className="scorecard-main-title">Quality Improvement Scorecard</h3>
            <span className="scorecard-active-file">
              Target: <code>{filename}</code> ({language})
            </span>
          </div>
        </div>

        <div className="top-bar-actions">
          <button
            type="button"
            className="scorecard-download-btn pdf-btn"
            onClick={handleDownloadPdfReport}
            disabled={pdfGenerating}
            aria-label="Download Quality Audit Report in PDF format"
          >
            <span aria-hidden="true">{pdfGenerating ? "⟳" : "📄"}</span>
            <span>{pdfGenerating ? "Generating 7-Page PDF..." : "Download Quality Audit Report (PDF)"}</span>
          </button>
        </div>
      </div>

      {pdfFeedback && (
        <div className={`scorecard-alert ${pdfFeedback.includes("Error") ? "alert-critical" : "alert-success"}`} role="status">
          <span className="alert-icon" aria-hidden="true">{pdfFeedback.includes("Error") ? "⚠" : "✓"}</span>
          <div className="alert-body">
            <p>{pdfFeedback}</p>
          </div>
        </div>
      )}

      {/* ================= DASHBOARD LAYOUT: PERSISTENT SIDEBAR + REAL PAGE SWITCHING ================= */}
      <div className="scorecard-dashboard-layout">
        {/* PERSISTENT SIDEBAR */}
        <aside className="scorecard-sidebar" aria-label="Scorecard Navigation">
          <div className="sidebar-section-header">
            <span>DASHBOARD NAVIGATION</span>
          </div>

          <nav className="scorecard-nav-list" role="tablist">
            {navItems.map((item) => {
              const isActive = selectedPage === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  role="tab"
                  id={`tab-${item.id}`}
                  aria-selected={isActive}
                  aria-controls={`scorecard-page-${item.id}`}
                  className={`scorecard-nav-item ${isActive ? "active" : ""}`}
                  onClick={() => setSelectedPage(item.id)}
                >
                  <span className="nav-item-icon" aria-hidden="true">{item.icon}</span>
                  <div className="nav-item-text">
                    <span className="nav-item-num">Page {item.pageNum}</span>
                    <span className="nav-item-label">{item.label}</span>
                  </div>
                  {item.badge !== undefined && item.badge > 0 && (
                    <span className="nav-item-badge">{item.badge}</span>
                  )}
                  {isActive && <span className="nav-item-indicator" aria-hidden="true" />}
                </button>
              );
            })}
          </nav>

          {/* Sidebar Footer Info */}
          <div className="sidebar-footer-card">
            <div className="sidebar-status-line">
              <span className="status-dot green" />
              <span>Engine Status: Verified</span>
            </div>
            <div className="sidebar-score-preview">
              <span className="preview-label">Net Shift:</span>
              <span className={`preview-val ${indexDelta >= 0 ? "positive" : "negative"}`}>
                {indexDelta !== null ? (indexDelta > 0 ? `+${indexDelta.toFixed(1)} pts` : `${indexDelta.toFixed(1)} pts`) : "—"}
              </span>
            </div>
          </div>
        </aside>

        {/* MAIN PAGE VIEWPORT (Renders ONLY the currently selected page component) */}
        <main className="scorecard-page-viewport" role="tabpanel" id={`scorecard-page-${selectedPage}`}>
          {selectedPage === "overview" && (
            <OverviewPage
              origIndexData={origIndexData}
              refIndexData={refIndexData}
              indexDelta={indexDelta}
              overallOutcome={overallOutcome}
              metric_comparison={metric_comparison}
              syntaxFailed={syntaxFailed}
              hasRegressions={hasRegressions}
              regressions={regressions}
              finalRiskIsHigh={finalRiskIsHigh}
              onNavigate={setSelectedPage}
            />
          )}

          {selectedPage === "comparison" && (
            <QualityComparisonPage
              origIndexData={origIndexData}
              refIndexData={refIndexData}
              indexDelta={indexDelta}
              origStructQuality={origStructQuality}
              refStructQuality={refStructQuality}
              structQualityDelta={structQualityDelta}
              origMaint={origMaint}
              refMaint={refMaint}
              maintDelta={maintDelta}
              metric_comparison={metric_comparison}
              onNavigate={setSelectedPage}
            />
          )}

          {selectedPage === "improvements" && (
            <ImprovementsPage
              improvements={improvements}
              regressions={regressions}
              unchanged_metrics={unchanged_metrics}
              metric_comparison={metric_comparison}
              onNavigate={setSelectedPage}
            />
          )}

          {selectedPage === "verification" && (
            <VerificationPage
              verification_checks={verification_checks}
              overall_verification_status={overall_verification_status}
              onNavigate={setSelectedPage}
            />
          )}

          {selectedPage === "risk" && (
            <RiskAssessmentPage
              metric_comparison={metric_comparison}
              detectedRisks={detectedRisks}
              recommendedActions={recommendedActions}
              verificationData={verificationData}
              onNavigate={setSelectedPage}
            />
          )}

          {selectedPage === "audit" && (
            <AuditReportPage
              verificationData={verificationData}
              origIndexData={origIndexData}
              refIndexData={refIndexData}
              indexDelta={indexDelta}
              overallOutcome={overallOutcome}
              filename={filename}
              language={language}
              onDownloadPdf={handleDownloadPdfReport}
              pdfGenerating={pdfGenerating}
              onNavigate={setSelectedPage}
            />
          )}
        </main>
      </div>
    </section>
  );
}
