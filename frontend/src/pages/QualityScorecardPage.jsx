import React from "react";
import { useNavigate } from "../router/Router";
import { useApp } from "../context/AppContext";
import QualityScorecard from "../components/QualityScorecard";

export default function QualityScorecardPage() {
  const navigate = useNavigate();
  const {
    verificationData,
    sourceCode,
    acceptedRefactoredCode,
    refactorData,
    fileName,
    language,
    analysisData,
  } = useApp();

  if (!verificationData || !verificationData.success) {
    return (
      <div className="page-container empty-page-view" id="scorecard-page">
        <div className="empty-state-large-panel">
          <div className="empty-state-icon-large" aria-hidden="true">★</div>
          <h2>Phase 5 Verification Data Required</h2>
          <p>
            The Quality Improvement Scorecard visualizes before-and-after metrics derived from
            Phase 5 independent AST re-analysis of accepted AI refactored code.
          </p>
          <div className="verification-steps-box">
            <strong>How to generate scorecard metrics:</strong>
            <ol>
              <li>Upload and analyze source code on the <strong>Analyze</strong> page.</li>
              <li>Generate and <strong>Accept</strong> refactored code in the <strong>AI Refactoring Studio</strong>.</li>
              <li>Click <strong>Re-analyze &amp; Verify</strong> to run the 4-pillar verification suite.</li>
            </ol>
          </div>
          <button
            type="button"
            className="primary-cta-btn"
            onClick={() => navigate(analysisData ? "/refactoring" : "/analyze")}
          >
            <span>{analysisData ? "Open AI Refactoring Studio →" : "Start Analysis →"}</span>
          </button>
        </div>
      </div>
    );
  }

  const activeRefactored = refactorData?.refactored_code || acceptedRefactoredCode;

  return (
    <div className="page-container scorecard-page-view" id="scorecard-page">
      <div className="page-header-box">
        <div className="header-left">
          <div className="page-eyebrow">STAGE 4: EMPIRICAL QUALITY EVALUATION</div>
          <h2 className="page-main-title">Quality Improvement Scorecard</h2>
          <p className="page-subtext">
            Objective before-and-after assessment comparing original source metrics with
            the verified refactoring candidate using the Quality Improvement Index (QII).
          </p>
        </div>

        <div className="header-right-actions">
          <button
            type="button"
            className="header-action-btn primary"
            onClick={() => navigate("/reports")}
          >
            <span>📄 View Audit Reports (PDF) →</span>
          </button>
        </div>
      </div>

      <QualityScorecard
        verificationData={verificationData}
        originalCode={sourceCode}
        refactoredCode={activeRefactored}
        filename={fileName || verificationData.filename || "source_file.py"}
        language={language || verificationData.language || "Python"}
        detectedRisks={analysisData?.detected_risks || []}
        recommendedActions={analysisData?.recommended_actions || []}
      />
    </div>
  );
}
