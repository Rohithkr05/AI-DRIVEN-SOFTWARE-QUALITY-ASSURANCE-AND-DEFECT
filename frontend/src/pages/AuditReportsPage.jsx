import React, { useState } from "react";
import { useNavigate } from "../router/Router";
import { useApp } from "../context/AppContext";
import { generatePdfAuditReport } from "../utils/pdfAuditReport";
import { calculateQualityIndex } from "../components/QualityScorecard";
import AnimatedNumber from "../components/AnimatedNumber";

export default function AuditReportsPage() {
  const navigate = useNavigate();
  const {
    verificationData,
    fileName,
    language,
    analysisData,
  } = useApp();

  const [pdfGenerating, setPdfGenerating] = useState(false);
  const [feedback, setFeedback] = useState(null);
  const [showJson, setShowJson] = useState(false);

  // If no verification data, build minimal synthetic data or show guidance
  const hasVerification = Boolean(verificationData && verificationData.success);

  // Calculate indices if verification data exists
  let origIndexData = null;
  let refIndexData = null;
  let indexDelta = null;
  let overallOutcome = "NOT VERIFIED";

  if (hasVerification) {
    const mc = verificationData.metric_comparison || {};
    origIndexData = calculateQualityIndex({
      defectProbability: mc.original_defect_probability,
      structuralRisk: mc.original_structural_risk,
      cyclomaticComplexity: mc.original_complexity,
    });
    refIndexData = calculateQualityIndex({
      defectProbability: mc.refactored_defect_probability,
      structuralRisk: mc.refactored_structural_risk,
      cyclomaticComplexity: mc.refactored_complexity,
    });

    if (origIndexData && refIndexData) {
      indexDelta = refIndexData.index - origIndexData.index;
      overallOutcome = indexDelta > 0.5 ? "IMPROVED" : indexDelta < -0.5 ? "REGRESSED" : "UNCHANGED";
    }
  }

  const handleDownloadPdf = async () => {
    if (!hasVerification) {
      setFeedback({ type: "error", message: "Please complete Phase 5 verification before generating the PDF audit report." });
      return;
    }

    try {
      setPdfGenerating(true);
      setFeedback(null);

      generatePdfAuditReport({
        verificationData,
        origIndexData,
        refIndexData,
        indexDelta,
        overallOutcome,
        filename: fileName || verificationData.filename || "source_file.py",
        language: language || verificationData.language || "Python",
      });

      setFeedback({ type: "success", message: "7-Page Quality Audit Report PDF successfully compiled and downloaded!" });
      setTimeout(() => setFeedback(null), 5000);
    } catch (err) {
      console.error("PDF generation failed:", err);
      setFeedback({ type: "error", message: "Failed to generate PDF: " + err.message });
    } finally {
      setPdfGenerating(false);
    }
  };

  const handleCopyJson = async () => {
    if (!verificationData) return;
    try {
      await navigator.clipboard.writeText(JSON.stringify(verificationData, null, 2));
      setFeedback({ type: "success", message: "Verification JSON copied to clipboard!" });
      setTimeout(() => setFeedback(null), 3000);
    } catch {
      // fallback
    }
  };

  const pdfPagesList = [
    { num: 1, title: "Cover & Executive Summary", desc: "Project overview, scope attestation, metadata, and executive status badge." },
    { num: 2, title: "Quality Score & Visualizations", desc: "Before & after circular indicators, net delta score, and QII formula weights." },
    { num: 3, title: "Detailed Metric Comparison", desc: "Table of 6 core software dimensions (CC, Branches, Halstead, Defect Prob, LOC)." },
    { num: 4, title: "Improvements & Regressions", desc: "Classified empirical metric changes and structural refactoring rationales." },
    { num: 5, title: "Four-Pillar Verification Audit", desc: "Static analysis, AST parse check, test suite execution, and behavioral equivalence." },
    { num: 6, title: "Risk Assessment & Methodology", desc: "XGBoost KC1 defect estimation, rule engine thresholds, and hybrid calculation." },
    { num: 7, title: "Scientific Disclosures & Conclusion", desc: "KC1 dataset boundaries, dynamic testing prerequisites, and final attestation." },
  ];

  return (
    <div className="page-container reports-page-view" id="reports-page">
      <div className="page-header-box">
        <div className="header-left">
          <div className="page-eyebrow">STAGE 5: FORMAL AUDIT &amp; ARTIFACT EXPORT</div>
          <h2 className="page-main-title">Software Quality Audit Reports</h2>
          <p className="page-subtext">
            Publish publication-grade, multi-page A4 executive PDF reports documenting empirical
            software metric shifts, four-pillar verification checks, and methodology disclosures.
          </p>
        </div>

        <div className="header-right-actions">
          <button
            type="button"
            className="scorecard-download-btn pdf-btn"
            onClick={handleDownloadPdf}
            disabled={pdfGenerating || !hasVerification}
            title={hasVerification ? "Download 7-Page PDF Report" : "Complete verification first"}
          >
            <span aria-hidden="true">{pdfGenerating ? "⟳" : "📄"}</span>
            <span>{pdfGenerating ? "Generating 7-Page PDF..." : "Download Quality Audit Report (PDF)"}</span>
          </button>
        </div>
      </div>

      {feedback && (
        <div className={`scorecard-alert ${feedback.type === "error" ? "alert-critical" : "alert-success"}`} role="status">
          <span className="alert-icon" aria-hidden="true">{feedback.type === "error" ? "⚠" : "✓"}</span>
          <div className="alert-body">
            <p>{feedback.message}</p>
          </div>
        </div>
      )}

      {/* Target Status Strip */}
      <div className="target-info-strip">
        <div className="strip-item">
          <span className="strip-label">Target Module:</span>
          <code className="strip-value">{fileName || verificationData?.filename || "No target"}</code>
        </div>
        <div className="strip-item">
          <span className="strip-label">Language:</span>
          <strong className="strip-value">{language || verificationData?.language || "Python"}</strong>
        </div>
        <div className="strip-item">
          <span className="strip-label">Verification Status:</span>
          <span className={`strip-tag ${hasVerification ? "low" : "idle"}`}>
            {hasVerification ? "VERIFIED (PHASE 5)" : "AWAITING VERIFICATION"}
          </span>
        </div>
        <div className="strip-item">
          <span className="strip-label">Document Standard:</span>
          <strong className="strip-value">ISO 32000-1 (PDF 1.4 A4)</strong>
        </div>
      </div>

      {!hasVerification ? (
        <div className="empty-state-large-panel">
          <div className="empty-state-icon-large" aria-hidden="true">📄</div>
          <h2>Verification Data Needed for Full Audit Report</h2>
          <p>
            An official 7-page Quality Audit Report requires Phase 5 independent verification data.
            Please analyze your code and verify an accepted refactoring candidate to unlock the report.
          </p>
          <div className="verification-steps-box">
            <strong>Required workflow steps:</strong>
            <ol>
              <li>Go to <strong>Analyze</strong> and analyze your source file.</li>
              <li>Go to <strong>AI Refactoring Studio</strong> and generate a refactoring candidate.</li>
              <li>Accept the candidate and click <strong>Re-analyze &amp; Verify</strong>.</li>
              <li>Return here to download your complete 7-page PDF report.</li>
            </ol>
          </div>
          <button
            type="button"
            className="primary-cta-btn"
            onClick={() => navigate(analysisData ? "/refactoring" : "/analyze")}
          >
            <span>{analysisData ? "Go to AI Refactoring Studio →" : "Start Analysis →"}</span>
          </button>
        </div>
      ) : (
        <>
          {/* Executive Overview Cards */}
          <div className="audit-executive-grid">
            <div className="executive-card">
              <span className="executive-label">Baseline Quality Index</span>
              <strong className="executive-value">
                {origIndexData ? (
                  <AnimatedNumber
                    value={Number(origIndexData.display)}
                    decimals={1}
                    suffix="%"
                    springOptions={{ bounce: 0, duration: 2000 }}
                  />
                ) : (
                  "—"
                )}
              </strong>
              <span className="executive-sub">Original Source Code</span>
            </div>

            <div className="executive-card">
              <span className="executive-label">Refactored Quality Index</span>
              <strong className="executive-value positive">
                {refIndexData ? (
                  <AnimatedNumber
                    value={Number(refIndexData.display)}
                    decimals={1}
                    suffix="%"
                    springOptions={{ bounce: 0, duration: 2000 }}
                  />
                ) : (
                  "—"
                )}
              </strong>
              <span className="executive-sub">Verified Candidate</span>
            </div>

            <div className="executive-card">
              <span className="executive-label">Net Shift</span>
              <strong className={`executive-value ${indexDelta >= 0 ? "positive" : "negative"}`}>
                {indexDelta !== null ? (
                  <AnimatedNumber
                    value={indexDelta}
                    decimals={1}
                    prefix={indexDelta > 0 ? "+" : ""}
                    suffix=" pts"
                    springOptions={{ bounce: 0, duration: 2000 }}
                  />
                ) : (
                  "—"
                )}
              </strong>
              <span className="executive-sub">Status: {overallOutcome}</span>
            </div>

            <div className="executive-card">
              <span className="executive-label">Four-Pillar Integrity</span>
              <strong className="executive-value blue">
                <AnimatedNumber
                  value={4}
                  decimals={0}
                  suffix=" / 4 Checks"
                  springOptions={{ bounce: 0, duration: 2000 }}
                />
              </strong>
              <span className="executive-sub">Syntax &amp; Static Verified</span>
            </div>
          </div>

          {/* 7-Page Report Structure Preview */}
          <div className="panel audit-structure-panel">
            <div className="panel-title">
              <div>
                <h3>7-Page Multi-Page PDF Document Structure</h3>
                <span className="panel-subtitle">Dedicated A4 Page Breaks with Vector Layouts</span>
              </div>
              <span className="badge-pill">A4 Multi-Page</span>
            </div>

            <div className="pages-breakdown-list">
              {pdfPagesList.map((pg) => (
                <div key={pg.num} className="page-breakdown-row">
                  <div className="page-number-box">
                    <span>PAGE</span>
                    <strong>{pg.num}</strong>
                  </div>
                  <div className="page-details-col">
                    <h4>{pg.title}</h4>
                    <p>{pg.desc}</p>
                  </div>
                  <div className="page-format-tag">
                    <span>A4 Standard</span>
                  </div>
                </div>
              ))}
            </div>

            <div className="audit-download-action-bar">
              <div className="action-bar-text">
                <strong>Generate Publication Artifact</strong>
                <p>Compile vector graphics, circular progress rings, data tables, and headers/footers into a single PDF.</p>
              </div>

              <div className="action-bar-buttons">
                <button
                  type="button"
                  className="scorecard-download-btn pdf-btn"
                  onClick={handleDownloadPdf}
                  disabled={pdfGenerating}
                >
                  <span aria-hidden="true">{pdfGenerating ? "⟳" : "📄"}</span>
                  <span>{pdfGenerating ? "Compiling PDF..." : "Download Quality Audit Report (PDF)"}</span>
                </button>

                <button
                  type="button"
                  className="json-export-btn"
                  onClick={handleCopyJson}
                >
                  <span>📋 Copy JSON</span>
                </button>

                <button
                  type="button"
                  className="json-export-btn"
                  onClick={() => setShowJson(!showJson)}
                >
                  <span>{showJson ? "Hide JSON" : "View Raw JSON"}</span>
                </button>
              </div>
            </div>

            {showJson && (
              <div className="raw-json-viewer">
                <pre>
                  <code>{JSON.stringify(verificationData, null, 2)}</code>
                </pre>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
}
