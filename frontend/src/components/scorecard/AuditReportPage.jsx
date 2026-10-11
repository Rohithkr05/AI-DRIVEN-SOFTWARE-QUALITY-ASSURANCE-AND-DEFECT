import React, { useState } from "react";

/**
 * PAGE 6 – AUDIT REPORT
 *
 * Displays:
 * - Audit report summary.
 * - PDF report preview & page breakdown (7-page document).
 * - Prominent "Download Quality Audit Report (PDF)" button.
 * - Secondary "Download Raw Data (JSON)" button.
 * - Expandable Quality Index Formula and Weights explanation section.
 * - Academic research disclosures.
 */
export default function AuditReportPage({
  verificationData = {},
  origIndexData = null,
  refIndexData = null,
  indexDelta = 0,
  overallOutcome = "UNCHANGED",
  filename = "source_file.py",
  language = "Python",
  onDownloadPdf = null,
  pdfGenerating = false,
  onNavigate = null,
}) {
  const [formulaExpanded, setFormulaExpanded] = useState(false);

  // Raw JSON Download Handler
  const handleDownloadJson = () => {
    try {
      const payload = {
        metadata: {
          platform: "CodeGuard AI — AI-Driven Software Quality Assurance and Defect Intelligence Platform",
          phase: "Phase 6 Multi-Page Quality Improvement Scorecard",
          timestamp: new Date().toISOString(),
          filename: filename || verificationData.filename,
          language: language || verificationData.language,
          overall_verification_status: verificationData.overall_verification_status,
        },
        quality_index: origIndexData && refIndexData
          ? {
              original_index: origIndexData.display,
              refactored_index: refIndexData.display,
              net_delta: indexDelta !== null ? indexDelta.toFixed(1) : "—",
              classification: overallOutcome,
              components: refIndexData.components,
            }
          : { status: "Insufficient metric data" },
        metric_comparison: verificationData.metric_comparison,
        verification_checks: verificationData.verification_checks,
        improvements: verificationData.improvements,
        regressions: verificationData.regressions,
        unchanged_metrics: verificationData.unchanged_metrics,
        academic_disclosures: (
          "QII is an experimental project metric. " +
          "Defect probability reduction is not proof of zero defects. " +
          "Syntax validation alone does not prove behavioral equivalence."
        ),
      };

      const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      const safeFilename = (filename || "source").replace(/[^a-zA-Z0-9._-]/g, "_");
      link.href = url;
      link.download = `codeguard_scorecard_${safeFilename}_${Date.now()}.json`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      URL.revokeObjectURL(url);
    } catch (err) {
      console.error("Failed to download JSON:", err);
    }
  };

  return (
    <div className="scorecard-page page-report animation-fade-in" id="scorecard-page-audit">
      <div className="page-header-block">
        <span className="page-step-tag">PAGE 6 OF 6</span>
        <h4 className="page-heading">Quality Audit Report &amp; PDF Export</h4>
        <p className="page-subheading">
          Executive software audit artifact, mathematical disclosures, and multi-page PDF generation.
        </p>
      </div>

      {/* PDF Preview Card */}
      <div className="audit-preview-card">
        <div className="preview-card-header">
          <div className="preview-badge">7-PAGE FORMAL AUDIT ARTIFACT</div>
          <h5>Professional Software Quality Assurance &amp; Defect Intelligence Audit Report</h5>
          <p>
            Generates a formal, multi-page vector PDF with standard A4 page breaks, circular vector rings,
            and technical methodology disclosures.
          </p>
        </div>

        <div className="pdf-page-index-grid">
          <div className="pdf-page-item">
            <span className="page-num-tag">Page 1</span>
            <span className="page-title">Cover &amp; Executive Summary</span>
          </div>
          <div className="pdf-page-item">
            <span className="page-num-tag">Page 2</span>
            <span className="page-title">Overall Quality &amp; Circular Rings</span>
          </div>
          <div className="pdf-page-item">
            <span className="page-num-tag">Page 3</span>
            <span className="page-title">Detailed Metric Comparison</span>
          </div>
          <div className="pdf-page-item">
            <span className="page-num-tag">Page 4</span>
            <span className="page-title">Improvements &amp; Regressions</span>
          </div>
          <div className="pdf-page-item">
            <span className="page-num-tag">Page 5</span>
            <span className="page-title">Verification Results (4 Pillars)</span>
          </div>
          <div className="pdf-page-item">
            <span className="page-num-tag">Page 6</span>
            <span className="page-title">Risk Assessment &amp; Methodology</span>
          </div>
          <div className="pdf-page-item">
            <span className="page-num-tag">Page 7</span>
            <span className="page-title">Limitations &amp; Formal Sign-off</span>
          </div>
        </div>

        {/* Primary Action Buttons */}
        <div className="audit-download-actions">
          <button
            type="button"
            className="scorecard-download-btn pdf-btn large"
            onClick={onDownloadPdf}
            disabled={pdfGenerating}
          >
            <span aria-hidden="true">{pdfGenerating ? "⟳" : "📄"}</span>
            <span>{pdfGenerating ? "Compiling 7-Page PDF..." : "Download Quality Audit Report (PDF)"}</span>
          </button>

          <button
            type="button"
            className="scorecard-download-btn json-btn"
            onClick={handleDownloadJson}
          >
            <span>Download Raw Data (JSON)</span>
          </button>
        </div>
      </div>

      {/* Expandable Formula Accordion */}
      <div className="scorecard-formula-accordion">
        <button
          type="button"
          className="formula-toggle-btn"
          onClick={() => setFormulaExpanded(!formulaExpanded)}
          aria-expanded={formulaExpanded}
        >
          <span className="formula-icon" aria-hidden="true">∑</span>
          <span className="formula-btn-text">
            {formulaExpanded ? "Hide Quality Index Mathematical Formula & Methodology" : "View Quality Index Mathematical Formula & Weight Breakdown"}
          </span>
          <span className="formula-chevron" aria-hidden="true">{formulaExpanded ? "▲" : "▼"}</span>
        </button>

        {formulaExpanded && (
          <div className="formula-content-box">
            <div className="formula-notice">
              <strong>Academic &amp; Methodological Disclosure:</strong>
              <p>
                The Quality Improvement Index (QII) is an experimental project metric specifically formulated for comparative before-and-after assessment within CodeGuard AI.
                It is <strong>NOT an industry-standard software quality measurement</strong> (such as ISO/IEC 25010 or CISQ).
              </p>
            </div>

            <div className="formula-math-display">
              <code>
                QII = (0.40 × S_defect + 0.35 × S_struct + 0.25 × S_complexity) / Σ(Available Weights)
              </code>
            </div>

            <div className="formula-table-container">
              <table className="formula-table">
                <thead>
                  <tr>
                    <th>Component Name</th>
                    <th>Base Weight</th>
                    <th>Mathematical Normalization</th>
                    <th>Rationale &amp; Independence</th>
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <td><strong>Defect Safety (S_defect)</strong></td>
                    <td>40% (0.40)</td>
                    <td><code>(1 - P_defect) × 100</code></td>
                    <td>Measures statistical absence of defect patterns learned from NASA KC1 training corpus.</td>
                  </tr>
                  <tr>
                    <td><strong>Structural Soundness (S_struct)</strong></td>
                    <td>35% (0.35)</td>
                    <td><code>(1 - R_struct) × 100</code></td>
                    <td>Measures rule-engine health across structural risk rules and code smells.</td>
                  </tr>
                  <tr>
                    <td><strong>Complexity Control (S_complexity)</strong></td>
                    <td>25% (0.25)</td>
                    <td><code>100 × (1 - (min(v(g), 25) - 1) / 24)</code></td>
                    <td>Measures mental execution pathway simplicity bounded between 1 and 25 branches.</td>
                  </tr>
                </tbody>
              </table>
            </div>

            <div className="formula-notes-list">
              <h6>Design &amp; Precision Safeguards:</h6>
              <ul>
                <li><strong>Anti-Double Counting:</strong> Branch Count and LOC correlate heavily with Cyclomatic Complexity; to prevent distorted double-weighting, they are isolated in the detailed matrix and not double-counted in QII.</li>
                <li><strong>Missing Data Integrity:</strong> If any component is unavailable in the API response, its weight is omitted and remaining weights are re-normalized proportionally. Missing data is never treated as zero.</li>
                <li><strong>Full Precision Storage:</strong> All arithmetic uses standard 64-bit IEEE floating-point precision internally and is rounded to 1 decimal place only for visual presentation.</li>
              </ul>
            </div>
          </div>
        )}
      </div>

      {/* Research Integrity Footer */}
      <div className="scorecard-integrity-footer" role="note">
        <div className="integrity-icon" aria-hidden="true">⚖</div>
        <p>
          <strong>Research Rigor Disclaimer:</strong> A higher Quality Improvement Index indicates measured reduction in structural complexity and defect risk signatures.
          It does <strong>not</strong> constitute formal mathematical proof of zero runtime defects.
          Syntax validation confirms code parseability without runtime compilation errors, but does not guarantee functional correctness.
        </p>
      </div>

      {/* Page Navigation Bar */}
      {onNavigate && (
        <div className="page-next-bar">
          <button type="button" className="btn-page-link secondary" onClick={() => onNavigate("risk")}>
            ← Back to Page 5 – Risk Assessment
          </button>
          <button type="button" className="btn-page-link" onClick={() => onNavigate("overview")}>
            Return to Overview (Page 1) ↺
          </button>
        </div>
      )}
    </div>
  );
}
