import React from "react";
import { useNavigate } from "../router/Router";
import { useApp } from "../context/AppContext";
import RefactoringStudio from "../components/RefactoringStudio";

export default function RefactoringPage() {
  const navigate = useNavigate();
  const {
    sourceCode,
    fileName,
    language,
    analysisData,
    acceptedRefactoredCode,
    handleAcceptRefactoring,
    handleRejectRefactoring,
    handleUpdateVerificationStatus,
    verificationData,
    setVerificationData,
  } = useApp();

  if (!analysisData || !analysisData.metrics) {
    return (
      <div className="page-container empty-page-view" id="refactoring-page">
        <div className="empty-state-large-panel">
          <div className="empty-state-icon-large" aria-hidden="true">🪄</div>
          <h2>No Active Code Analysis for Refactoring</h2>
          <p>
            The AI Refactoring Studio requires an analyzed source code module.
            Please upload a Python, Java, C, or C++ file on the Analyze page first.
          </p>
          <button
            type="button"
            className="primary-cta-btn"
            onClick={() => navigate("/analyze")}
          >
            <span>Go to Analyze Source Code →</span>
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="page-container refactoring-page-view" id="refactoring-page">
      <div className="page-header-box">
        <div className="header-left">
          <div className="page-eyebrow">STAGE 3: AUTOMATED CODE RESTRUCTURING &amp; VERIFICATION</div>
          <h2 className="page-main-title">AI Refactoring Studio</h2>
          <p className="page-subtext">
            Transform high-risk, deeply nested functions into clean, maintainable logic using
            Groq AI (Llama 3.3 70B) or local static fallbacks with side-by-side AST verification.
          </p>
        </div>

        {verificationData && (
          <div className="header-right-actions">
            <button
              type="button"
              className="header-action-btn highlight"
              onClick={() => navigate("/scorecard")}
            >
              <span>★ Open Quality Scorecard →</span>
            </button>
          </div>
        )}
      </div>

      <RefactoringStudio
        originalCode={sourceCode}
        filename={fileName || analysisData.file?.name || "source_file.py"}
        language={language || analysisData.file?.language || "Python"}
        detectedRisks={analysisData.detected_risks || []}
        recommendedActions={analysisData.recommended_actions || []}
        analysisData={analysisData}
        onAccept={handleAcceptRefactoring}
        onReject={handleRejectRefactoring}
        acceptedCode={acceptedRefactoredCode}
        externalVerificationData={verificationData}
        onVerificationComplete={(data) => {
          setVerificationData(data);
          if (data?.overall_verification_status && typeof handleUpdateVerificationStatus === "function") {
            handleUpdateVerificationStatus(data.overall_verification_status);
          }
        }}
        onNavigateScorecard={() => {
          navigate("/scorecard");
        }}
        showScorecardInline={false}
      />
    </div>
  );
}
